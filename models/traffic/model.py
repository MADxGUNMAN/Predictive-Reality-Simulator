"""
Traffic Prediction Model
Neural network for predicting traffic flow 5-10 minutes ahead
Target accuracy: > 85%
"""
import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Tuple


class TrafficFlowLSTM(nn.Module):
    """
    LSTM-based traffic flow prediction model
    
    Input features:
    - Historical speed data
    - Vehicle counts
    - Time of day
    - Day of week
    - Weather conditions
    - Event indicators
    
    Output:
    - Predicted speeds for next 5-10 minutes
    - Congestion probability
    - Bottleneck locations
    """
    
    def __init__(
        self,
        input_size: int = 64,
        hidden_size: int = 128,
        num_layers: int = 3,
        dropout: float = 0.2,
        output_horizon: int = 10  # minutes
    ):
        super(TrafficFlowLSTM, self).__init__()
        
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.output_horizon = output_horizon
        
        # Feature embedding layers
        self.feature_embedding = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        # LSTM layers
        self.lstm = nn.LSTM(
            hidden_size,
            hidden_size,
            num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            hidden_size,
            num_heads=8,
            dropout=dropout
        )
        
        # Output layers
        self.speed_predictor = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_size // 2, output_horizon)
        )
        
        self.congestion_predictor = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_size // 2, output_horizon),
            nn.Sigmoid()
        )
        
        self.confidence_estimator = nn.Sequential(
            nn.Linear(hidden_size, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        Forward pass
        
        Args:
            x: Input tensor [batch_size, seq_len, input_size]
        
        Returns:
            Dictionary with predictions
        """
        # Feature embedding
        embedded = self.feature_embedding(x)
        
        # LSTM processing
        lstm_out, (hidden, cell) = self.lstm(embedded)
        
        # Attention over sequence
        attended, _ = self.attention(
            lstm_out,
            lstm_out,
            lstm_out
        )
        
        # Use last timestep features
        final_features = attended[:, -1, :]
        
        # Generate predictions
        speed_pred = self.speed_predictor(final_features)
        congestion_prob = self.congestion_predictor(final_features)
        confidence = self.confidence_estimator(final_features)
        
        return {
            'speed': speed_pred,
            'congestion_probability': congestion_prob,
            'confidence': confidence
        }


class TrafficPredictor:
    """Wrapper class for traffic prediction"""
    
    def __init__(self, model_path: str = None, device: str = 'cuda'):
        self.device = torch.device(device if torch.cuda.is_available() else 'cpu')
        self.model = TrafficFlowLSTM().to(self.device)
        
        if model_path:
            self.load_model(model_path)
        
        self.model.eval()
    
    def load_model(self, path: str):
        """Load model weights"""
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
    
    def predict(
        self,
        historical_data: np.ndarray,
        location: Tuple[float, float],
        time_features: np.ndarray
    ) -> Dict:
        """
        Generate traffic prediction
        
        Args:
            historical_data: Recent traffic data [seq_len, features]
            location: (lat, lon)
            time_features: Time-based features (hour, day, etc.)
        
        Returns:
            Prediction dictionary with speeds and probabilities
        """
        with torch.no_grad():
            # Prepare input
            x = torch.FloatTensor(historical_data).unsqueeze(0).to(self.device)
            
            # Model inference
            output = self.model(x)
            
            # Post-process
            predictions = {
                'speeds': output['speed'].cpu().numpy()[0],
                'congestion_probabilities': output['congestion_probability'].cpu().numpy()[0],
                'confidence': output['confidence'].cpu().item(),
                'location': location
            }
            
            return predictions


def train_model(
    model: TrafficFlowLSTM,
    train_loader,
    val_loader,
    num_epochs: int = 100,
    learning_rate: float = 1e-3
):
    """Training function for traffic model"""
    device = next(model.parameters()).device
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode='min', factor=0.5, patience=5
    )
    
    criterion_speed = nn.MSELoss()
    criterion_congestion = nn.BCELoss()
    
    best_val_loss = float('inf')
    
    for epoch in range(num_epochs):
        # Training phase
        model.train()
        train_loss = 0.0
        
        for batch in train_loader:
            x, y_speed, y_congestion = batch
            x = x.to(device)
            y_speed = y_speed.to(device)
            y_congestion = y_congestion.to(device)
            
            optimizer.zero_grad()
            
            outputs = model(x)
            
            loss_speed = criterion_speed(outputs['speed'], y_speed)
            loss_congestion = criterion_congestion(
                outputs['congestion_probability'],
                y_congestion
            )
            
            loss = loss_speed + 0.5 * loss_congestion
            loss.backward()
            
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            
            train_loss += loss.item()
        
        # Validation phase
        model.eval()
        val_loss = 0.0
        
        with torch.no_grad():
            for batch in val_loader:
                x, y_speed, y_congestion = batch
                x = x.to(device)
                y_speed = y_speed.to(device)
                y_congestion = y_congestion.to(device)
                
                outputs = model(x)
                
                loss_speed = criterion_speed(outputs['speed'], y_speed)
                loss_congestion = criterion_congestion(
                    outputs['congestion_probability'],
                    y_congestion
                )
                
                loss = loss_speed + 0.5 * loss_congestion
                val_loss += loss.item()
        
        scheduler.step(val_loss)
        
        print(f"Epoch {epoch+1}/{num_epochs}")
        print(f"Train Loss: {train_loss/len(train_loader):.4f}")
        print(f"Val Loss: {val_loss/len(val_loader):.4f}")
        
        # Save best model
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_loss,
            }, 'best_traffic_model.pth')


if __name__ == "__main__":
    # Model testing
    model = TrafficFlowLSTM()
    x = torch.randn(4, 20, 64)  # batch=4, seq=20, features=64
    output = model(x)
    
    print("Model output shapes:")
    for key, value in output.items():
        print(f"{key}: {value.shape}")
