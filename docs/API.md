# TimeFlow API Documentation

## Overview
TimeFlow provides a REST API and WebSocket interface for accessing predictive intelligence.

**Base URL**: `https://api.timeflow.com/v1`

## Authentication
Include your API key in the Authorization header:
```
Authorization: Bearer YOUR_API_KEY
```

## Endpoints

### Get Prediction
Get a prediction for a specific location and type.

```
GET /api/v1/predict
```

**Parameters:**
- `prediction_type` (required): `traffic`, `crowd`, or `weather`
- `lat` (required): Latitude coordinate
- `lon` (required): Longitude coordinate
- `time_horizon` (optional): Prediction window in seconds (default: 300)
- `confidence_threshold` (optional): Minimum confidence (default: 0.7)

**Example Request:**
```bash
curl "https://api.timeflow.com/v1/predict?prediction_type=traffic&lat=37.7749&lon=-122.4194&time_horizon=600"
  -H "Authorization: Bearer YOUR_API_KEY"
```

**Example Response:**
```json
{
  "prediction_type": "traffic",
  "location": {
    "lat": 37.7749,
    "lon": -122.4194
  },
  "timestamp": "2024-01-15T10:30:00Z",
  "predictions": [
    {
      "timestamp": "2024-01-15T10:31:00Z",
      "speed": 42.5,
      "congestion_level": "medium",
      "bottleneck_probability": 0.65
    },
    {
      "timestamp": "2024-01-15T10:32:00Z",
      "speed": 38.2,
      "congestion_level": "high",
      "bottleneck_probability": 0.78
    }
  ],
  "confidence": 0.87,
  "time_horizon": 600
}
```

### Get Active Alerts
Retrieve currently active alerts.

```
GET /alerts
```

**Parameters:**
- `alert_type` (optional): Filter by type
- `severity` (optional): Filter by severity level

**Example Response:**
```json
[
  {
    "alert_id": "alert-123456",
    "alert_type": "traffic_congestion",
    "severity": "high",
    "location": {
      "lat": 37.7749,
      "lon": -122.4194
    },
    "timestamp": "2024-01-15T10:30:00Z",
    "message": "Traffic congestion detected. Expected speed: 15 km/h",
    "confidence": 0.92,
    "predicted_duration": 1800,
    "recommendations": [
      "Consider alternative routes",
      "Allow extra travel time"
    ]
  }
]
```

## WebSocket API

### Connect to Real-time Stream
Connect to receive live prediction updates.

```
ws://api.timeflow.com/ws/{client_id}
```

**Subscribe Message:**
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

**Update Message:**
```json
{
  "type": "prediction_update",
  "data": {
    "prediction_type": "traffic",
    "location": {
      "lat": 37.7749,
      "lon": -122.4194
    },
    "predictions": [...]
  }
}
```

## Rate Limits
- Free tier: 100 requests/hour
- Pro tier: 10,000 requests/hour
- Enterprise: Custom limits

## Error Codes
- `400`: Bad Request
- `401`: Unauthorized
- `429`: Rate Limit Exceeded
- `500`: Internal Server Error
- `503`: Service Unavailable

## SDKs
Official SDKs available for:
- Python
- JavaScript/Node.js
- iOS (Swift)
- Android (Kotlin)

See SDK documentation for usage examples.
