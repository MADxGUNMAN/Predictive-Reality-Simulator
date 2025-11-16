"""
Pytest configuration and fixtures for TimeFlow tests
"""
import pytest
import asyncio
from typing import Generator


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_redis():
    """Mock Redis client"""
    class MockRedis:
        def __init__(self):
            self.data = {}
        
        async def get(self, key):
            return self.data.get(key)
        
        async def set(self, key, value):
            self.data[key] = value
        
        async def setex(self, key, ttl, value):
            self.data[key] = value
    
    return MockRedis()


@pytest.fixture
def mock_kafka_producer():
    """Mock Kafka producer"""
    class MockProducer:
        def __init__(self):
            self.messages = []
        
        def send(self, topic, message):
            self.messages.append({'topic': topic, 'message': message})
    
    return MockProducer()


@pytest.fixture
def sample_traffic_data():
    """Sample traffic data for testing"""
    return {
        "sensor_id": "test-sensor-001",
        "timestamp": "2024-01-01T12:00:00Z",
        "speed": 45.5,
        "vehicle_count": 120,
        "location": {"lat": 37.7749, "lon": -122.4194},
        "quality_score": 0.95
    }


@pytest.fixture
def sample_weather_data():
    """Sample weather data for testing"""
    return {
        "station_id": "test-station-001",
        "timestamp": "2024-01-01T12:00:00Z",
        "temperature": 22.5,
        "humidity": 65.0,
        "wind_speed": 5.2,
        "precipitation": 0.0,
        "location": {"lat": 37.7749, "lon": -122.4194},
        "quality_score": 0.98
    }


@pytest.fixture
def sample_prediction_response():
    """Sample prediction response"""
    return {
        "prediction_type": "traffic",
        "location": {"lat": 37.7749, "lon": -122.4194},
        "timestamp": "2024-01-01T12:00:00Z",
        "predictions": [
            {
                "timestamp": "2024-01-01T12:01:00Z",
                "speed": 40.2,
                "congestion_level": "medium",
                "bottleneck_probability": 0.65
            }
        ],
        "confidence": 0.87,
        "time_horizon": 300
    }
