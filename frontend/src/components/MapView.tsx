import React, { useState, useCallback } from 'react';
import Map, { Source, Layer, NavigationControl } from 'react-map-gl';
import type { MapLayerMouseEvent } from 'react-map-gl';
import 'mapbox-gl/dist/mapbox-gl.css';

interface MapViewProps {
  selectedLayer: string;
  timeOffset: number;
  predictionData: any;
  onLocationClick: (lat: number, lon: number) => void;
}

const MAPBOX_TOKEN = process.env.REACT_APP_MAPBOX_TOKEN || 'YOUR_MAPBOX_TOKEN';

const MapView: React.FC<MapViewProps> = ({
  selectedLayer,
  timeOffset,
  predictionData,
  onLocationClick,
}) => {
  const [viewState, setViewState] = useState({
    longitude: -122.4194,
    latitude: 37.7749,
    zoom: 12,
  });

  const handleMapClick = useCallback(
    (event: MapLayerMouseEvent) => {
      const { lngLat } = event;
      onLocationClick(lngLat.lat, lngLat.lng);
    },
    [onLocationClick]
  );

  // Generate heatmap data based on predictions
  const getHeatmapData = () => {
    if (!predictionData) return null;

    // Generate GeoJSON feature collection for predictions
    return {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          geometry: {
            type: 'Point',
            coordinates: [
              predictionData.location.lon,
              predictionData.location.lat,
            ],
          },
          properties: {
            confidence: predictionData.confidence,
            value: predictionData.predictions[timeOffset]?.speed || 50,
          },
        },
      ],
    };
  };

  // Layer style based on selected prediction type
  const getLayerStyle = () => {
    if (selectedLayer === 'traffic') {
      return {
        id: 'traffic-heatmap',
        type: 'heatmap' as const,
        paint: {
          'heatmap-weight': ['get', 'value'],
          'heatmap-intensity': 1,
          'heatmap-color': [
            'interpolate',
            ['linear'],
            ['heatmap-density'],
            0, 'rgba(33,102,172,0)',
            0.2, 'rgb(103,169,207)',
            0.4, 'rgb(209,229,240)',
            0.6, 'rgb(253,219,199)',
            0.8, 'rgb(239,138,98)',
            1, 'rgb(178,24,43)',
          ],
          'heatmap-radius': 30,
          'heatmap-opacity': 0.8,
        },
      };
    }
    
    return {
      id: `${selectedLayer}-layer`,
      type: 'circle' as const,
      paint: {
        'circle-radius': 10,
        'circle-color': '#00b4d8',
        'circle-opacity': 0.6,
      },
    };
  };

  const heatmapData = getHeatmapData();
  const layerStyle = getLayerStyle();

  return (
    <div style={{ width: '100%', height: '100%' }}>
      <Map
        {...viewState}
        onMove={(evt) => setViewState(evt.viewState)}
        onClick={handleMapClick}
        mapStyle="mapbox://styles/mapbox/dark-v11"
        mapboxAccessToken={MAPBOX_TOKEN}
      >
        <NavigationControl position="top-left" />

        {heatmapData && (
          <Source id="prediction-data" type="geojson" data={heatmapData}>
            <Layer {...layerStyle} />
          </Source>
        )}
      </Map>
    </div>
  );
};

export default MapView;
