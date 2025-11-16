"""
TimeFlow Python SDK
Easy-to-use client for TimeFlow API
"""
import requests
import json
from typing import Dict, List, Optional
from datetime import datetime
import websocket


class TimeFlowClient:
    """
    Python client for TimeFlow Predictive Reality API
    
    Example:
        client = TimeFlowClient(api_key="your_api_key")
        prediction = client.get_traffic_prediction(lat=37.7749, lon=-122.4194)
    """
    
    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        timeout: int = 10
    ):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self.session = requests.Session()
        
        if api_key:
            self.session.headers.update({'Authorization': f'Bearer {api_key}'})
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict:
        """Make HTTP request to API"""
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = self.session.request(
                method,
                url,
                timeout=self.timeout,
                **kwargs
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise TimeFlowAPIError(f"API request failed: {e}")
    
    def get_prediction(
        self,
        prediction_type: str,
        lat: float,
        lon: float,
        time_horizon: int = 300,
        confidence_threshold: float = 0.7
    ) -> Dict:
        """
        Get prediction for a location
        
        Args:
            prediction_type: 'traffic', 'crowd', or 'weather'
            lat: Latitude coordinate
            lon: Longitude coordinate
            time_horizon: Prediction window in seconds (default 5 minutes)
            confidence_threshold: Minimum confidence (0-1)
        
        Returns:
            Prediction data dictionary
        """
        params = {
            'prediction_type': prediction_type,
            'lat': lat,
            'lon': lon,
            'time_horizon': time_horizon,
            'confidence_threshold': confidence_threshold
        }
        
        return self._make_request('GET', '/api/v1/predict', params=params)
    
    def get_traffic_prediction(
        self,
        lat: float,
        lon: float,
        time_horizon: int = 300
    ) -> Dict:
        """Get traffic prediction"""
        return self.get_prediction('traffic', lat, lon, time_horizon)
    
    def get_crowd_prediction(
        self,
        lat: float,
        lon: float,
        time_horizon: int = 300
    ) -> Dict:
        """Get crowd dynamics prediction"""
        return self.get_prediction('crowd', lat, lon, time_horizon)
    
    def get_weather_prediction(
        self,
        lat: float,
        lon: float,
        time_horizon: int = 600
    ) -> Dict:
        """Get micro-weather prediction"""
        return self.get_prediction('weather', lat, lon, time_horizon)
    
    def get_active_alerts(
        self,
        alert_type: Optional[str] = None,
        severity: Optional[str] = None
    ) -> List[Dict]:
        """
        Get active alerts
        
        Args:
            alert_type: Filter by type (optional)
            severity: Filter by severity (optional)
        
        Returns:
            List of active alerts
        """
        params = {}
        if alert_type:
            params['alert_type'] = alert_type
        if severity:
            params['severity'] = severity
        
        return self._make_request('GET', '/alerts', params=params)
    
    def stream_predictions(
        self,
        prediction_type: str,
        lat: float,
        lon: float,
        callback,
        time_horizon: int = 300
    ):
        """
        Stream real-time predictions via WebSocket
        
        Args:
            prediction_type: 'traffic', 'crowd', or 'weather'
            lat: Latitude
            lon: Longitude
            callback: Function to call with each update
            time_horizon: Prediction window in seconds
        """
        ws_url = self.base_url.replace('http', 'ws')
        client_id = f"client-{datetime.now().timestamp()}"
        
        ws = websocket.WebSocketApp(
            f"{ws_url}/ws/{client_id}",
            on_message=lambda ws, msg: callback(json.loads(msg)),
            on_error=lambda ws, err: print(f"WebSocket error: {err}"),
            on_close=lambda ws, *args: print("WebSocket closed")
        )
        
        # Subscribe to predictions
        def on_open(ws):
            subscribe_msg = {
                "action": "subscribe",
                "params": {
                    "prediction_type": prediction_type,
                    "lat": lat,
                    "lon": lon,
                    "time_horizon": time_horizon
                }
            }
            ws.send(json.dumps(subscribe_msg))
        
        ws.on_open = on_open
        ws.run_forever()


class TimeFlowAPIError(Exception):
    """Exception for TimeFlow API errors"""
    pass


# Example usage
if __name__ == "__main__":
    client = TimeFlowClient()
    
    # Get traffic prediction
    prediction = client.get_traffic_prediction(lat=37.7749, lon=-122.4194)
    print(f"Traffic prediction confidence: {prediction['confidence']}")
    
    # Get active alerts
    alerts = client.get_active_alerts(severity='high')
    print(f"Found {len(alerts)} high-severity alerts")
