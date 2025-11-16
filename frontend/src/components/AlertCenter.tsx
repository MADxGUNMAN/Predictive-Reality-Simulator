import React from 'react';
import {
  Paper,
  List,
  ListItem,
  ListItemText,
  Typography,
  Chip,
  Box,
  Collapse,
  IconButton,
} from '@mui/material';
import WarningIcon from '@mui/icons-material/Warning';
import ErrorIcon from '@mui/icons-material/Error';
import InfoIcon from '@mui/icons-material/Info';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import ExpandLessIcon from '@mui/icons-material/ExpandLess';

interface Alert {
  alert_id: string;
  alert_type: string;
  severity: string;
  message: string;
  confidence: number;
  timestamp: string;
}

interface AlertCenterProps {
  alerts: Alert[];
}

const AlertCenter: React.FC<AlertCenterProps> = ({ alerts }) => {
  const [expanded, setExpanded] = React.useState(true);

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical':
        return 'error';
      case 'high':
        return 'warning';
      case 'medium':
        return 'info';
      default:
        return 'default';
    }
  };

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case 'critical':
      case 'high':
        return <ErrorIcon />;
      case 'medium':
        return <WarningIcon />;
      default:
        return <InfoIcon />;
    }
  };

  if (alerts.length === 0) {
    return null;
  }

  return (
    <Paper
      elevation={4}
      sx={{
        backgroundColor: 'rgba(26, 31, 53, 0.95)',
        backdropFilter: 'blur(10px)',
      }}
    >
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          p: 2,
          borderBottom: 1,
          borderColor: 'divider',
        }}
      >
        <Typography variant="h6" component="div" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <WarningIcon color="warning" />
          Active Alerts ({alerts.length})
        </Typography>
        <IconButton size="small" onClick={() => setExpanded(!expanded)}>
          {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
        </IconButton>
      </Box>

      <Collapse in={expanded}>
        <List sx={{ maxHeight: 400, overflow: 'auto' }}>
          {alerts.map((alert) => (
            <ListItem
              key={alert.alert_id}
              sx={{
                borderLeft: 4,
                borderColor: `${getSeverityColor(alert.severity)}.main`,
                mb: 1,
              }}
            >
              <Box sx={{ mr: 2 }}>{getSeverityIcon(alert.severity)}</Box>
              <ListItemText
                primary={
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                    <Typography variant="body2" fontWeight="bold">
                      {alert.alert_type.replace('_', ' ').toUpperCase()}
                    </Typography>
                    <Chip
                      label={alert.severity}
                      size="small"
                      color={getSeverityColor(alert.severity) as any}
                    />
                  </Box>
                }
                secondary={
                  <>
                    <Typography variant="body2" color="text.primary">
                      {alert.message}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      Confidence: {(alert.confidence * 100).toFixed(0)}% •{' '}
                      {new Date(alert.timestamp).toLocaleTimeString()}
                    </Typography>
                  </>
                }
              />
            </ListItem>
          ))}
        </List>
      </Collapse>
    </Paper>
  );
};

export default AlertCenter;
