import React, { useState, useEffect } from 'react';
import { Box, CssBaseline, ThemeProvider, createTheme } from '@mui/material';
import MapView from './components/MapView';
import TimelineControl from './components/TimelineControl';
import AlertCenter from './components/AlertCenter';
import Sidebar from './components/Sidebar';
import './App.css';

const darkTheme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#00b4d8',
    },
    secondary: {
      main: '#ff006e',
    },
    background: {
      default: '#0a0e1a',
      paper: '#1a1f35',
    },
  },
});

interface PredictionData {
  type: string;
  location: { lat: number; lon: number };
  predictions: any[];
  confidence: number;
}

function App() {
  const [selectedLayer, setSelectedLayer] = useState<string>('traffic');
  const [timeOffset, setTimeOffset] = useState<number>(0); // minutes into future
  const [predictionData, setPredictionData] = useState<PredictionData | null>(null);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  // WebSocket connection for real-time updates
  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/dashboard-${Date.now()}`);

    ws.onopen = () => {
      console.log('WebSocket connected');
    };

    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      
      if (message.type === 'prediction_update') {
        setPredictionData(message.data);
      } else if (message.type === 'alert') {
        setAlerts((prev) => [message.data, ...prev].slice(0, 10));
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    return () => {
      ws.close();
    };
  }, []);

  const handleLayerChange = (layer: string) => {
    setSelectedLayer(layer);
  };

  const handleTimeChange = (offset: number) => {
    setTimeOffset(offset);
  };

  const fetchPrediction = async (lat: number, lon: number) => {
    setIsLoading(true);
    try {
      const response = await fetch(
        `/api/v1/predict?prediction_type=${selectedLayer}&lat=${lat}&lon=${lon}&time_horizon=${(timeOffset + 1) * 60}`
      );
      const data = await response.json();
      setPredictionData(data);
    } catch (error) {
      console.error('Error fetching prediction:', error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <ThemeProvider theme={darkTheme}>
      <CssBaseline />
      <Box sx={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
        {/* Sidebar */}
        <Sidebar
          selectedLayer={selectedLayer}
          onLayerChange={handleLayerChange}
          predictionData={predictionData}
          isLoading={isLoading}
        />

        {/* Main Content */}
        <Box sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column' }}>
          {/* Map View */}
          <Box sx={{ flexGrow: 1, position: 'relative' }}>
            <MapView
              selectedLayer={selectedLayer}
              timeOffset={timeOffset}
              predictionData={predictionData}
              onLocationClick={fetchPrediction}
            />
            
            {/* Alert Center Overlay */}
            <Box
              sx={{
                position: 'absolute',
                top: 16,
                right: 16,
                maxWidth: 400,
              }}
            >
              <AlertCenter alerts={alerts} />
            </Box>
          </Box>

          {/* Timeline Control */}
          <Box sx={{ borderTop: 1, borderColor: 'divider' }}>
            <TimelineControl
              timeOffset={timeOffset}
              onTimeChange={handleTimeChange}
              maxOffset={10}
            />
          </Box>
        </Box>
      </Box>
    </ThemeProvider>
  );
}

export default App;
