"""
TimeFlow API Gateway
REST + WebSocket API for prediction access
"""
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import json

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import redis.asyncio as redis
import httpx
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="TimeFlow API Gateway",
    version="1.0.0",
    description="Real-time predictive intelligence API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PredictionQuery(BaseModel):
    """Prediction query parameters"""
    prediction_type: str
    lat: float
    lon: float
    time_horizon: int = 300
    confidence_threshold: float = 0.7


class WebSocketManager:
    """Manage WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, client_id: str, websocket: WebSocket):
        """Connect a new client"""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client {client_id} connected. Total: {len(self.active_connections)}")
    
    def disconnect(self, client_id: str):
        """Disconnect a client"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"Client {client_id} disconnected. Total: {len(self.active_connections)}")
    
    async def send_to_client(self, client_id: str, message: Dict[str, Any]):
        """Send message to specific client"""
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_json(message)
            except Exception as e:
                logger.error(f"Error sending to {client_id}: {e}")
                self.disconnect(client_id)
    
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        for client_id in list(self.active_connections.keys()):
            await self.send_to_client(client_id, message)


class APIGateway:
    """Main API Gateway service"""
    
    def __init__(self):
        self.redis_client = None
        self.prediction_engine_url = "http://prediction-engine:8002"
        self.ws_manager = WebSocketManager()
        self.http_client = None
        self.stats = {
            "total_requests": 0,
            "websocket_connections": 0
        }
    
    async def initialize(self):
        """Initialize connections"""
        try:
            self.redis_client = await redis.from_url(
                "redis://redis:6379",
                encoding="utf-8",
                decode_responses=True
            )
            self.http_client = httpx.AsyncClient(timeout=5.0)
            logger.info("API Gateway initialized")
        except Exception as e:
            logger.error(f"Failed to initialize: {e}")
            raise
    
    async def get_prediction(self, query: PredictionQuery) -> Dict[str, Any]:
        """Get prediction from engine"""
        try:
            # Check cache first
            cache_key = f"prediction:{query.prediction_type}:{query.lat}:{query.lon}"
            cached = await self.redis_client.get(cache_key)
            
            if cached:
                logger.info("Returning cached prediction")
                return json.loads(cached)
            
            # Request from prediction engine
            payload = {
                "prediction_type": query.prediction_type,
                "location": {"lat": query.lat, "lon": query.lon},
                "time_horizon": query.time_horizon,
                "confidence_threshold": query.confidence_threshold
            }
            
            response = await self.http_client.post(
                f"{self.prediction_engine_url}/predict",
                json=payload
            )
            
            if response.status_code == 200:
                self.stats["total_requests"] += 1
                return response.json()
            else:
                raise HTTPException(status_code=response.status_code, detail="Prediction failed")
                
        except Exception as e:
            logger.error(f"Error getting prediction: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    async def stream_predictions(self, websocket: WebSocket, client_id: str):
        """Stream real-time predictions via WebSocket"""
        await self.ws_manager.connect(client_id, websocket)
        self.stats["websocket_connections"] = len(self.ws_manager.active_connections)
        
        try:
            while True:
                # Receive subscription parameters from client
                data = await websocket.receive_json()
                
                if data.get("action") == "subscribe":
                    query = PredictionQuery(**data.get("params", {}))
                    
                    # Send initial prediction
                    prediction = await self.get_prediction(query)
                    await self.ws_manager.send_to_client(client_id, {
                        "type": "prediction_update",
                        "data": prediction
                    })
                    
                elif data.get("action") == "ping":
                    await self.ws_manager.send_to_client(client_id, {"type": "pong"})
                
        except WebSocketDisconnect:
            self.ws_manager.disconnect(client_id)
            self.stats["websocket_connections"] = len(self.ws_manager.active_connections)
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            self.ws_manager.disconnect(client_id)
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get gateway statistics"""
        return {
            "stats": self.stats,
            "service": "api-gateway",
            "timestamp": datetime.utcnow().isoformat()
        }


# Global gateway instance
gateway = APIGateway()


@app.on_event("startup")
async def startup():
    """Initialize gateway on startup"""
    await gateway.initialize()


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    if gateway.http_client:
        await gateway.http_client.aclose()


@app.get("/")
async def root():
    """API root"""
    return {
        "service": "TimeFlow API Gateway",
        "version": "1.0.0",
        "endpoints": {
            "predict": "/api/v1/predict",
            "websocket": "/ws/{client_id}",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "api-gateway"}


@app.get("/api/v1/predict")
async def get_prediction(
    prediction_type: str = Query(..., description="Type: traffic, crowd, weather"),
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    time_horizon: int = Query(300, description="Prediction horizon in seconds"),
    confidence_threshold: float = Query(0.7, description="Minimum confidence")
):
    """
    Get prediction for specified location and type
    
    - **prediction_type**: traffic, crowd, or weather
    - **lat**: Latitude coordinate
    - **lon**: Longitude coordinate
    - **time_horizon**: Prediction window in seconds (default 300 = 5 minutes)
    - **confidence_threshold**: Minimum confidence level (0-1)
    """
    query = PredictionQuery(
        prediction_type=prediction_type,
        lat=lat,
        lon=lon,
        time_horizon=time_horizon,
        confidence_threshold=confidence_threshold
    )
    return await gateway.get_prediction(query)


@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """
    WebSocket endpoint for real-time prediction streams
    
    Client should send subscription messages:
    ```json
    {
        "action": "subscribe",
        "params": {
            "prediction_type": "traffic",
            "lat": 37.7749,
            "lon": -122.4194,
            "time_horizon": 300
        }
    }
    ```
    """
    await gateway.stream_predictions(websocket, client_id)


@app.get("/stats")
async def get_stats():
    """Get gateway statistics"""
    return await gateway.get_stats()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
