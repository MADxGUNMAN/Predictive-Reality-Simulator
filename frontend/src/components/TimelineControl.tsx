import React from 'react';
import { Box, Slider, Typography, IconButton, Paper } from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import PauseIcon from '@mui/icons-material/Pause';
import RestartAltIcon from '@mui/icons-material/RestartAlt';

interface TimelineControlProps {
  timeOffset: number;
  onTimeChange: (offset: number) => void;
  maxOffset: number;
}

const TimelineControl: React.FC<TimelineControlProps> = ({
  timeOffset,
  onTimeChange,
  maxOffset,
}) => {
  const [isPlaying, setIsPlaying] = React.useState(false);

  React.useEffect(() => {
    if (!isPlaying) return;

    const interval = setInterval(() => {
      onTimeChange(Math.min(timeOffset + 1, maxOffset));
      if (timeOffset >= maxOffset) {
        setIsPlaying(false);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [isPlaying, timeOffset, maxOffset, onTimeChange]);

  const handlePlayPause = () => {
    setIsPlaying(!isPlaying);
  };

  const handleReset = () => {
    setIsPlaying(false);
    onTimeChange(0);
  };

  const marks = [
    { value: 0, label: 'Now' },
    { value: 5, label: '+5 min' },
    { value: 10, label: '+10 min' },
  ];

  return (
    <Paper
      elevation={3}
      sx={{
        p: 2,
        backgroundColor: 'background.paper',
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <IconButton onClick={handlePlayPause} color="primary">
          {isPlaying ? <PauseIcon /> : <PlayArrowIcon />}
        </IconButton>

        <IconButton onClick={handleReset} color="secondary" size="small">
          <RestartAltIcon />
        </IconButton>

        <Box sx={{ flexGrow: 1, mx: 3 }}>
          <Typography variant="caption" gutterBottom>
            Prediction Timeline (minutes into future)
          </Typography>
          <Slider
            value={timeOffset}
            onChange={(_, value) => onTimeChange(value as number)}
            min={0}
            max={maxOffset}
            marks={marks}
            valueLabelDisplay="on"
            valueLabelFormat={(value) => `+${value}min`}
          />
        </Box>

        <Typography variant="body2" color="text.secondary" sx={{ minWidth: 80 }}>
          T+{timeOffset} minutes
        </Typography>
      </Box>
    </Paper>
  );
};

export default TimelineControl;
