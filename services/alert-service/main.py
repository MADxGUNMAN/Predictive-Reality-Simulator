"""
TimeFlow Alert Service
Real-time alerting for congestion, crowd surges, weather hazards
"""
import asyncio
import logging
from typing import Dict, Any, List
from datetime import datetime
import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from kafka import KafkaConsumer
import redis.asyncio as redis
from pydantic import BaseModel
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="TimeFlow Alert Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertType(str, Enum):
    TRAFFIC_CONGESTION = "traffic_congestion"
    CROWD_SURGE = "crowd_surge"
    WEATHER_HAZARD = "weather_hazard"
    ANOMALY = "anomaly"


class Alert(BaseModel):
    """Alert model"""
    alert_id: str
    alert_type: AlertType
    severity: AlertSeverity
    location: Dict[str, float]
    timestamp: datetime
    message: str
    confidence: float
    predicted_duration: int  # seconds
    recommendations: List[str]


class AlertService:
    """Service for generating and managing alerts"""
    
    def __init__(self):
        self.redis_client = None
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_rules = self._initialize_rules()
        self.stats = {
            "total_alerts": 0,
            "active_alerts": 0
        }
    
    def _initialize_rules(self) -> Dict[str, Any]:
        """Initialize alerting rules"""
        return {
            "traffic_congestion": {
                "threshold_speed": 20,  # km/h
                "min_confidence": 0.8,
                "severity_map": {
                    (0, 10): AlertSeverity.CRITICAL,
                    (10, 20): AlertSeverity.HIGH,
                    (20, 30): AlertSeverity.MEDIUM
                }
            },
            "crowd_surge": {
                "threshold_density": 4.0,  # people per sq meter
                "threshold_pressure": 0.7,
                "min_confidence": 0.75
            },
            "weather_hazard": {
                "precipitation_threshold": 0.7,
                "wind_speed_threshold": 15,  # m/s
                "visibility_threshold": 1.0,  # km
                "min_confidence": 0.7
            }
        }
    
    async def initialize(self):
        """Initialize connections"""
        try:
            self.redis_client = await redis.from_url(
                "redis://redis:6379",
                encoding="utf-8",
                decode_responses=True
            )
            logger.info("Alert Service initialized")
        except Exception as e:
            logger.error(f"Failed to initialize: {e}")
            raise
    
    async def evaluate_traffic_alert(self, prediction: Dict[str, Any]) -> Alert:
        """Evaluate if traffic prediction warrants an alert"""
        speed = prediction.get("speed", 100)
        confidence = prediction.get("confidence", 0)
        
        rules = self.alert_rules["traffic_congestion"]
        
        if speed < rules["threshold_speed"] and confidence >= rules["min_confidence"]:
            # Determine severity
            severity = AlertSeverity.LOW
            for (min_speed, max_speed), sev in rules["severity_map"].items():
                if min_speed <= speed < max_speed:
                    severity = sev
                    break
            
            alert = Alert(
                alert_id=f"traffic_{datetime.utcnow().timestamp()}",
                alert_type=AlertType.TRAFFIC_CONGESTION,
                severity=severity,
                location=prediction.get("location", {}),
                timestamp=datetime.utcnow(),
                message=f"Traffic congestion detected. Expected speed: {speed:.1f} km/h",
                confidence=confidence,
                predicted_duration=prediction.get("duration", 300),
                recommendations=[
                    "Consider alternative routes",
                    "Allow extra travel time",
                    "Use public transportation if available"
                ]
            )
            
            await self._store_alert(alert)
            return alert
        
        return None
    
    async def evaluate_crowd_alert(self, prediction: Dict[str, Any]) -> Alert:
        """Evaluate if crowd prediction warrants an alert"""
        density = prediction.get("density", 0)
        pressure = prediction.get("pressure_score", 0)
        confidence = prediction.get("confidence", 0)
        
        rules = self.alert_rules["crowd_surge"]
        
        if (density > rules["threshold_density"] or pressure > rules["threshold_pressure"]) \
           and confidence >= rules["min_confidence"]:
            
            severity = AlertSeverity.HIGH if density > 5.0 else AlertSeverity.MEDIUM
            
            alert = Alert(
                alert_id=f"crowd_{datetime.utcnow().timestamp()}",
                alert_type=AlertType.CROWD_SURGE,
                severity=severity,
                location=prediction.get("location", {}),
                timestamp=datetime.utcnow(),
                message=f"Crowd surge detected. Density: {density:.1f} people/m²",
                confidence=confidence,
                predicted_duration=prediction.get("duration", 600),
                recommendations=[
                    "Avoid area if possible",
                    "Monitor for updates",
                    "Follow crowd control measures"
                ]
            )
            
            await self._store_alert(alert)
            return alert
        
        return None
    
    async def evaluate_weather_alert(self, prediction: Dict[str, Any]) -> Alert:
        """Evaluate if weather prediction warrants an alert"""
        precip_prob = prediction.get("precipitation_probability", 0)
        wind_speed = prediction.get("wind_speed", 0)
        visibility = prediction.get("visibility", 10)
        confidence = prediction.get("confidence", 0)
        hazard_type = prediction.get("hazard_type")
        
        rules = self.alert_rules["weather_hazard"]
        
        if (precip_prob > rules["precipitation_threshold"] or 
            wind_speed > rules["wind_speed_threshold"] or
            visibility < rules["visibility_threshold"]) \
           and confidence >= rules["min_confidence"]:
            
            severity = AlertSeverity.HIGH if hazard_type in ["storm", "fog"] else AlertSeverity.MEDIUM
            
            alert = Alert(
                alert_id=f"weather_{datetime.utcnow().timestamp()}",
                alert_type=AlertType.WEATHER_HAZARD,
                severity=severity,
                location=prediction.get("location", {}),
                timestamp=datetime.utcnow(),
                message=f"Weather hazard: {hazard_type or 'adverse conditions'} expected",
                confidence=confidence,
                predicted_duration=prediction.get("duration", 1800),
                recommendations=[
                    "Monitor weather updates",
                    "Take appropriate precautions",
                    "Adjust travel plans if necessary"
                ]
            )
            
            await self._store_alert(alert)
            return alert
        
        return None
    
    async def _store_alert(self, alert: Alert):
        """Store alert in Redis and active alerts"""
        self.active_alerts[alert.alert_id] = alert
        
        # Store in Redis with TTL
        await self.redis_client.setex(
            f"alert:{alert.alert_id}",
            alert.predicted_duration,
            alert.model_dump_json()
        )
        
        # Add to active alerts list
        await self.redis_client.sadd("active_alerts", alert.alert_id)
        
        self.stats["total_alerts"] += 1
        self.stats["active_alerts"] = len(self.active_alerts)
        
        logger.info(f"Alert created: {alert.alert_type} - {alert.severity}")
    
    async def get_active_alerts(self, 
                                 alert_type: str = None,
                                 severity: str = None) -> List[Alert]:
        """Get active alerts with optional filters"""
        alerts = list(self.active_alerts.values())
        
        if alert_type:
            alerts = [a for a in alerts if a.alert_type == alert_type]
        
        if severity:
            alerts = [a for a in alerts if a.severity == severity]
        
        return alerts
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get alert service statistics"""
        return {
            "stats": self.stats,
            "service": "alert-service",
            "timestamp": datetime.utcnow().isoformat()
        }


# Global service instance
service = AlertService()


@app.on_event("startup")
async def startup():
    """Initialize service on startup"""
    await service.initialize()


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "alert-service"}


@app.get("/alerts", response_model=List[Alert])
async def get_alerts(
    alert_type: str = None,
    severity: str = None
):
    """
    Get active alerts
    
    - **alert_type**: Filter by alert type (optional)
    - **severity**: Filter by severity (optional)
    """
    return await service.get_active_alerts(alert_type, severity)


@app.get("/stats")
async def get_stats():
    """Get service statistics"""
    return await service.get_stats()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
