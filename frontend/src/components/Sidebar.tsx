import React from 'react';
import {
  Box,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Typography,
  Divider,
  CircularProgress,
  Card,
  CardContent,
} from '@mui/material';
import TrafficIcon from '@mui/icons-material/Traffic';
import GroupsIcon from '@mui/icons-material/Groups';
import WbCloudyIcon from '@mui/icons-material/WbCloudy';
import SpeedIcon from '@mui/icons-material/Speed';

interface SidebarProps {
  selectedLayer: string;
  onLayerChange: (layer: string) => void;
  predictionData: any;
  isLoading: boolean;
}

const DRAWER_WIDTH = 300;

const Sidebar: React.FC<SidebarProps> = ({
  selectedLayer,
  onLayerChange,
  predictionData,
  isLoading,
}) => {
  const layers = [
    { id: 'traffic', label: 'Traffic Flow', icon: <TrafficIcon /> },
    { id: 'crowd', label: 'Crowd Dynamics', icon: <GroupsIcon /> },
    { id: 'weather', label: 'Micro-Weather', icon: <WbCloudyIcon /> },
  ];

  return (
    <Drawer
      variant="permanent"
      sx={{
        width: DRAWER_WIDTH,
        flexShrink: 0,
        '& .MuiDrawer-paper': {
          width: DRAWER_WIDTH,
          boxSizing: 'border-box',
          backgroundColor: 'background.paper',
        },
      }}
    >
      <Box sx={{ p: 2 }}>
        <Typography variant="h5" fontWeight="bold" color="primary">
          TimeFlow
        </Typography>
        <Typography variant="caption" color="text.secondary">
          Predictive Reality Simulator
        </Typography>
      </Box>

      <Divider />

      <List>
        {layers.map((layer) => (
          <ListItem key={layer.id} disablePadding>
            <ListItemButton
              selected={selectedLayer === layer.id}
              onClick={() => onLayerChange(layer.id)}
            >
              <ListItemIcon>{layer.icon}</ListItemIcon>
              <ListItemText primary={layer.label} />
            </ListItemButton>
          </ListItem>
        ))}
      </List>

      <Divider />

      <Box sx={{ p: 2 }}>
        <Typography variant="subtitle2" gutterBottom>
          Prediction Details
        </Typography>

        {isLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', my: 3 }}>
            <CircularProgress />
          </Box>
        ) : predictionData ? (
          <Card variant="outlined" sx={{ mt: 1 }}>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                <SpeedIcon fontSize="small" color="primary" />
                <Typography variant="body2" fontWeight="bold">
                  Confidence: {(predictionData.confidence * 100).toFixed(0)}%
                </Typography>
              </Box>

              <Typography variant="caption" color="text.secondary">
                Location: {predictionData.location.lat.toFixed(4)}, {predictionData.location.lon.toFixed(4)}
              </Typography>

              {predictionData.predictions && (
                <Box sx={{ mt: 2 }}>
                  <Typography variant="caption" display="block" gutterBottom>
                    Next prediction:
                  </Typography>
                  <Typography variant="body2">
                    {JSON.stringify(predictionData.predictions[0], null, 2).substring(0, 150)}...
                  </Typography>
                </Box>
              )}
            </CardContent>
          </Card>
        ) : (
          <Typography variant="body2" color="text.secondary">
            Click on map to view predictions
          </Typography>
        )}
      </Box>
    </Drawer>
  );
};

export default Sidebar;
