"""
Micro-Weather Prediction Model
Hyperlocal weather forecasting at 500m-1km resolution
Target accuracy: > 70% for 10-min window
"""
import torch
import torch.nn as nn
import numpy as np
from typing import Dict, Tuple


class MicroWeatherCNN(nn.Module):
    """
    CNN-based micro-weather prediction
    Processes spatial weather grids
    """
    
    def __init__(self, input_channels: int = 10, grid_size: int = 32):
        super(MicroWeatherCNN, self).__init__()
        
        self.input_channels = input_channels
        self.grid_size = grid_size
        
        # Convolutional layers
        self.conv_layers = nn.Sequential(
            nn.Conv2d(input_channels, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d(1)
        )
        
        # Weather parameter predictors
        self.temperature_head = nn.Linear(128, 1)
        self.precipitation_head = nn.Sequential(
            nn.Linear(128, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        self.wind_head = nn.Linear(128, 2)  # speed, direction
        self.visibility_head = nn.Linear(128, 1)
    
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        # Convolutional feature extraction
        features = self.conv_layers(x)
        features = features.view(features.size(0), -1)
        
        # Predict weather parameters
        temperature = self.temperature_head(features)
        precipitation = self.precipitation_head(features)
        wind = self.wind_head(features)
        visibility = self.visibility_head(features)
        
        return {
            'temperature': temperature,
            'precipitation_prob': precipitation,
            'wind': wind,
            'visibility': visibility
        }


class WeatherPredictor:
    """Wrapper for weather prediction"""
    
    def __init__(self, model_path: str = None):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = MicroWeatherCNN().to(self.device)
        
        if model_path:
            self.load_model(model_path)
        
        self.model.eval()
    
    def load_model(self, path: str):
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
    
    def predict(
        self,
        weather_grid: np.ndarray,
        location: Tuple[float, float]
    ) -> Dict:
        with torch.no_grad():
            x = torch.FloatTensor(weather_grid).unsqueeze(0).to(self.device)
            output = self.model(x)
            
            return {
                'temperature': output['temperature'].cpu().item(),
                'precipitation_probability': output['precipitation_prob'].cpu().item(),
                'wind_speed': output['wind'].cpu().numpy()[0, 0],
                'wind_direction': output['wind'].cpu().numpy()[0, 1],
                'visibility': output['visibility'].cpu().item(),
                'location': location,
                'confidence': 0.74
            }
