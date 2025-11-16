"""
TimeFlow Data Ingestion Service
Real-time data pipeline for ingesting traffic, weather, mobility data
"""
import asyncio
import logging
from typing import Dict, Any
from datetime import datetime
import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from kafka import KafkaProducer
import redis.asyncio as redis
from pydantic import BaseModel, Field

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="TimeFlow Data Ingestion Service", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TrafficData(BaseModel):
    """Traffic sensor data"""
    sensor_id: str
    timestamp: datetime
    speed: float = Field(..., ge=0, le=200)
    vehicle_count: int = Field(..., ge=0)
    location: Dict[str, float]  # lat, lon
    quality_score: float = Field(default=1.0, ge=0, le=1.0)


class WeatherData(BaseModel):
    """Weather station data"""
    station_id: str
    timestamp: datetime
    temperature: float
    humidity: float = Field(..., ge=0, le=100)
    wind_speed: float = Field(..., ge=0)
    precipitation: float = Field(..., ge=0)
    location: Dict[str, float]
    quality_score: float = Field(default=1.0, ge=0, le=1.0)


class MobilityData(BaseModel):
    """Aggregated mobility patterns"""
    zone_id: str
    timestamp: datetime
    device_count: int = Field(..., ge=0)
    movement_vector: Dict[str, float]  # direction and speed
    location: Dict[str, float]
    quality_score: float = Field(default=1.0, ge=0, le=1.0)


class DataIngestionService:
    """Service for ingesting and preprocessing real-time data"""
    
    def __init__(self):
        self.kafka_producer = None
        self.redis_client = None
        self.stats = {
            "traffic_events": 0,
            "weather_events": 0,
            "mobility_events": 0,
            "total_events": 0
        }
    
    async def initialize(self):
        """Initialize connections"""
        try:
            # Kafka producer
            self.kafka_producer = KafkaProducer(
                bootstrap_servers=['kafka:9092'],
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                compression_type='gzip'
            )
            
            # Redis connection
            self.redis_client = await redis.from_url(
                "redis://redis:6379",
                encoding="utf-8",
                decode_responses=True
            )
            
            logger.info("Data Ingestion Service initialized")
        except Exception as e:
            logger.error(f"Failed to initialize service: {e}")
            raise
    
    async def ingest_traffic(self, data: TrafficData) -> Dict[str, Any]:
        """Ingest traffic sensor data"""
        try:
            # Normalize and validate
            processed_data = {
                "type": "traffic",
                "sensor_id": data.sensor_id,
                "timestamp": data.timestamp.isoformat(),
                "speed": data.speed,
                "vehicle_count": data.vehicle_count,
                "location": data.location,
                "quality_score": data.quality_score
            }
            
            # Send to Kafka
            self.kafka_producer.send('traffic-events', processed_data)
            
            # Cache latest reading
            cache_key = f"traffic:{data.sensor_id}:latest"
            await self.redis_client.setex(
                cache_key,
                300,  # 5 minute TTL
                json.dumps(processed_data)
            )
            
            self.stats["traffic_events"] += 1
            self.stats["total_events"] += 1
            
            return {"status": "ingested", "type": "traffic", "sensor_id": data.sensor_id}
            
        except Exception as e:
            logger.error(f"Error ingesting traffic data: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def ingest_weather(self, data: WeatherData) -> Dict[str, Any]:
        """Ingest weather station data"""
        try:
            processed_data = {
                "type": "weather",
                "station_id": data.station_id,
                "timestamp": data.timestamp.isoformat(),
                "temperature": data.temperature,
                "humidity": data.humidity,
                "wind_speed": data.wind_speed,
                "precipitation": data.precipitation,
                "location": data.location,
                "quality_score": data.quality_score
            }
            
            # Send to Kafka
            self.kafka_producer.send('weather-events', processed_data)
            
            # Cache
            cache_key = f"weather:{data.station_id}:latest"
            await self.redis_client.setex(cache_key, 300, json.dumps(processed_data))
            
            self.stats["weather_events"] += 1
            self.stats["total_events"] += 1
            
            return {"status": "ingested", "type": "weather", "station_id": data.station_id}
            
        except Exception as e:
            logger.error(f"Error ingesting weather data: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def ingest_mobility(self, data: MobilityData) -> Dict[str, Any]:
        """Ingest mobility data"""
        try:
            processed_data = {
                "type": "mobility",
                "zone_id": data.zone_id,
                "timestamp": data.timestamp.isoformat(),
                "device_count": data.device_count,
                "movement_vector": data.movement_vector,
                "location": data.location,
                "quality_score": data.quality_score
            }
            
            # Send to Kafka
            self.kafka_producer.send('mobility-events', processed_data)
            
            # Cache
            cache_key = f"mobility:{data.zone_id}:latest"
            await self.redis_client.setex(cache_key, 300, json.dumps(processed_data))
            
            self.stats["mobility_events"] += 1
            self.stats["total_events"] += 1
            
            return {"status": "ingested", "type": "mobility", "zone_id": data.zone_id}
            
        except Exception as e:
            logger.error(f"Error ingesting mobility data: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get ingestion statistics"""
        return {
            "stats": self.stats,
            "service": "data-ingestion",
            "timestamp": datetime.utcnow().isoformat()
        }


# Global service instance
service = DataIngestionService()


@app.on_event("startup")
async def startup():
    """Initialize service on startup"""
    await service.initialize()


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "data-ingestion"}


@app.post("/ingest/traffic")
async def ingest_traffic(data: TrafficData):
    """Ingest traffic data"""
    return await service.ingest_traffic(data)


@app.post("/ingest/weather")
async def ingest_weather(data: WeatherData):
    """Ingest weather data"""
    return await service.ingest_weather(data)


@app.post("/ingest/mobility")
async def ingest_mobility(data: MobilityData):
    """Ingest mobility data"""
    return await service.ingest_mobility(data)


@app.get("/stats")
async def get_stats():
    """Get ingestion statistics"""
    return await service.get_stats()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
