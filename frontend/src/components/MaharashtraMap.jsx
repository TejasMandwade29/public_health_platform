import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { getBoundingBox, createProjector, geometryToPath } from '../utils/geo';
import { getGeoJSON } from '../api/geojson';

export default function MaharashtraMap({ 
  scores = [], 
  selectedDistrictId = null, 
  onSelectDistrict = () => {}, 
  metric = 'composite_score' 
}) {
  const navigate = useNavigate();
  const [geojson, setGeojson] = useState(null);
  const [loading, setLoading] = useState(true);
  const [hoveredFeature, setHoveredFeature] = useState(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });
  const [disambiguationData, setDisambiguationData] = useState(null);
  const mapRef = useRef(null);

  useEffect(() => {
    getGeoJSON()
      .then(data => {
        setGeojson(data);
        setLoading(false);
      })
      .catch(err => {
        console.error('Error fetching GeoJSON:', err);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="viz-container skeleton">
        <div style={{ color: 'var(--text-secondary)' }}>Loading geospatial layer...</div>
      </div>
    );
  }

  if (!geojson) {
    return (
      <div className="viz-container" style={{ border: '1px solid var(--border-color)' }}>
        <div style={{ color: 'var(--color-low)' }}>Failed to load map layer.</div>
      </div>
    );
  }

  // Dimensions for SVG mapping
  const width = 500;
  const height = 400;
  const bbox = getBoundingBox(geojson);
  const project = createProjector(bbox, width, height);

  // Map scores by district name for choropleth lookup
  const scoresMap = {};
  scores.forEach(s => {
    scoresMap[s.district_name.toLowerCase()] = s;
  });

  // Sophisticated gradient scale
  const getColor = (val) => {
    if (val === undefined || val === null) return 'var(--slate-200)';
    // Diverging colors: Teal (high), Slate (mid), Coral/Rose (low)
    if (val >= 70) return 'rgba(13, 148, 136, 0.85)'; // Teal (High)
    if (val >= 40) return 'rgba(100, 116, 139, 0.75)'; // Slate/Gray (Stable)
    return 'rgba(244, 63, 94, 0.85)'; // Coral/Rose (Attention)
  };

  const handleMouseMove = (e) => {
    if (!mapRef.current) return;
    const rect = mapRef.current.getBoundingClientRect();
    setTooltipPos({
      x: e.clientX - rect.left,
      y: e.clientY - rect.top
    });
  };

  const handleFeatureHover = (feature) => {
    setHoveredFeature(feature);
  };

  // Helper to resolve matched district names for a feature
  const getMatchedNames = (props) => {
    const name = props.NAME_2 || '';
    if (name === 'Thane') return ['Thane', 'Palghar'];
    if (name === 'Greater Bombay') return ['Mumbai City', 'Mumbai Suburban'];
    return [name];
  };

  const getRegionName = (props) => {
    const name = props.NAME_2 || '';
    if (name === 'Greater Bombay') return 'Mumbai Region';
    return name;
  };

  const handleFeatureClick = (feature) => {
    const props = feature.properties;
    const matchedNames = getMatchedNames(props);

    if (matchedNames.length > 1) {
      // Merged polygon requires selection modal
      const districtsData = matchedNames.map(name => {
        return scores.find(s => s.district_name.toLowerCase() === name.toLowerCase()) || {
          district_name: name,
          composite_score: 0,
          composite_rank: 'N/A'
        };
      });
      setDisambiguationData({
        regionName: getRegionName(props),
        districts: districtsData
      });
    } else {
      // Find district ID for selection
      const districtName = matchedNames[0];
      const matchedScore = scores.find(s => s.district_name.toLowerCase() === districtName.toLowerCase());
      if (matchedScore) {
        onSelectDistrict(matchedScore.district_id);
        navigate(`/districts/${matchedScore.district_id}`);
      }
    }
  };

  // Format label for metric names in tooltip
  const formatMetricLabel = (m) => {
    if (m === 'composite_score') return 'Overall Score';
    if (m === 'service_delivery_index') return 'Healthcare Quality';
    return 'Healthcare Facilities';
  };

  // Tooltip policy brief generator
  const getMicroStory = (name, scoreObj) => {
    if (!scoreObj) return 'No active metrics for this period.';
    const infra = scoreObj.infrastructure_index;
    const service = scoreObj.service_delivery_index;
    
    if (infra > 60 && service > 60) {
      return `${name}: Strong resource capacity and healthcare quality.`;
    } else if (infra > 60 && service < 45) {
      return `${name}: High capacity but operational quality deficits detected.`;
    } else if (infra < 40 && service > 65) {
      return `${name}: Strong service quality despite capacity shortages.`;
    } else if (infra < 40 && service < 40) {
      return `${name}: Requires immediate facility and quality intervention.`;
    }
    return `${name}: Stable resource and service delivery performance.`;
  };

  return (
    <div style={{ position: 'relative', width: '100%', height: '100%' }}>
      <svg
        ref={mapRef}
        viewBox={`0 0 ${width} ${height}`}
        className="maharashtra-map"
        onMouseMove={handleMouseMove}
      >
        <g>
          {geojson.features.map((feature, idx) => {
            const props = feature.properties;
            
            // Check if selected district matches this feature
            let isSelected = false;
            let fillVal = null;

            const matchedNames = getMatchedNames(props);

            // If selectedDistrictId is active, highlight the feature
            const activeDistrict = scores.find(s => s.district_id === selectedDistrictId);
            if (activeDistrict) {
              isSelected = matchedNames.some(name => name.toLowerCase() === activeDistrict.district_name.toLowerCase());
            }

            // Calculate fill color value
            if (matchedNames.length === 1) {
              const scoreObj = scoresMap[matchedNames[0].toLowerCase()];
              if (scoreObj) fillVal = scoreObj[metric];
            } else {
              // Merged feature: use average of matching scores
              let sum = 0;
              let count = 0;
              matchedNames.forEach(name => {
                const s = scoresMap[name.toLowerCase()];
                if (s) {
                  sum += s[metric];
                  count++;
                }
              });
              if (count > 0) fillVal = sum / count;
            }

            const pathData = geometryToPath(feature.geometry, project);

            return (
              <path
                key={idx}
                d={pathData}
                fill={getColor(fillVal)}
                className={`map-district ${isSelected ? 'map-district-selected' : ''}`}
                onMouseEnter={() => handleFeatureHover(feature)}
                onMouseLeave={() => handleFeatureHover(null)}
                onClick={() => handleFeatureClick(feature)}
                tabIndex="0"
                role="button"
                aria-label={`${getRegionName(props)}. ${formatMetricLabel(metric)}: ${fillVal ? fillVal.toFixed(1) : 'N/A'}`}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    handleFeatureClick(feature);
                  }
                }}
              />
            );
          })}
        </g>
      </svg>

      {/* Floating Animated Legend */}
      <div className="map-legend" style={{
        position: 'absolute',
        bottom: '10px',
        right: '10px',
        backgroundColor: 'var(--bg-secondary)',
        border: '1px solid var(--border-color)',
        borderRadius: '8px',
        padding: '0.75rem',
        boxShadow: 'var(--shadow-sm)',
        fontSize: '0.75rem',
        display: 'flex',
        flexDirection: 'column',
        gap: '0.5rem',
        zIndex: 10
      }}>
        <div style={{ fontWeight: 700, borderBottom: '1px solid var(--border-color)', paddingBottom: '0.25rem', marginBottom: '0.25rem' }}>Performance Scale</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <div style={{ width: '12px', height: '12px', borderRadius: '3px', backgroundColor: 'rgba(13, 148, 136, 0.85)' }}></div>
          <span>High Performance (&gt;= 70)</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <div style={{ width: '12px', height: '12px', borderRadius: '3px', backgroundColor: 'rgba(100, 116, 139, 0.75)' }}></div>
          <span>Stable / Average (40 - 69)</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <div style={{ width: '12px', height: '12px', borderRadius: '3px', backgroundColor: 'rgba(244, 63, 94, 0.85)' }}></div>
          <span>Attention Required (&lt; 40)</span>
        </div>
      </div>

      {/* Disambiguation Modal */}
      {disambiguationData && (
        <div className="modal-overlay" onClick={() => setDisambiguationData(null)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              Select District in {disambiguationData.regionName}
            </div>
            <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '1.5rem', lineHeight: '1.4' }}>
              This geographical boundary contains multiple districts. Please select a specific district to load:
            </p>
            <div className="modal-buttons">
              {disambiguationData.districts.map((d, index) => (
                <button
                  key={index}
                  className="btn btn-primary"
                  onClick={() => {
                    onSelectDistrict(d.district_id);
                    setDisambiguationData(null);
                    if (d.district_id) {
                      navigate(`/districts/${d.district_id}`);
                    }
                  }}
                >
                  <span>{d.district_name}</span>
                  <span style={{ fontSize: '0.8rem', opacity: 0.9 }}>
                    Rank #{d.composite_rank} (Score: {d.composite_score?.toFixed(1)})
                  </span>
                </button>
              ))}
              <button className="btn-close" onClick={() => setDisambiguationData(null)}>
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Map Tooltip */}
      {hoveredFeature && (
        <div 
          className="map-tooltip"
          style={{ 
            left: `${tooltipPos.x}px`, 
            top: `${tooltipPos.y}px`,
            opacity: 1
          }}
        >
          <div className="map-tooltip-title">
            {getRegionName(hoveredFeature.properties)}
          </div>
          {(() => {
            const props = hoveredFeature.properties;
            const matchedNames = getMatchedNames(props);

            if (matchedNames.length > 1) {
              return (
                <>
                  <div style={{ color: 'var(--slate-400)', fontWeight: 500, fontSize: '0.75rem', marginBottom: '0.25rem' }}>Merged Boundaries</div>
                  {matchedNames.map(name => {
                    const scoreObj = scoresMap[name.toLowerCase()];
                    return (
                      <div key={name} style={{ display: 'flex', justifyContent: 'space-between', gap: '1.5rem', fontSize: '0.75rem' }}>
                        <span>{name}:</span>
                        <span style={{ fontWeight: 600 }}>
                          {scoreObj ? scoreObj[metric]?.toFixed(1) : 'N/A'} (Rank #{scoreObj?.composite_rank})
                        </span>
                      </div>
                    );
                  })}
                </>
              );
            } else {
              const scoreObj = scoresMap[matchedNames[0].toLowerCase()];
              return (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <div style={{ fontWeight: 600, fontSize: '0.8rem', color: 'rgba(255,255,255,0.9)', marginBottom: '0.25rem', borderBottom: '1px dashed var(--slate-700)', paddingBottom: '0.25rem', lineHeight: '1.3' }}>
                    {getMicroStory(matchedNames[0], scoreObj)}
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem' }}>
                    <span>{formatMetricLabel(metric)}:</span>
                    <span style={{ fontWeight: 700 }}>
                      {scoreObj ? scoreObj[metric]?.toFixed(1) : 'N/A'}
                    </span>
                  </div>
                  {scoreObj && (
                    <>
                      <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', fontSize: '0.75rem', color: 'var(--slate-400)' }}>
                        <span>Overall Rank:</span>
                        <span>#{scoreObj.composite_rank}</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', fontSize: '0.75rem', color: 'var(--slate-400)' }}>
                        <span>Data Reliability:</span>
                        <span>{scoreObj.confidence_score}%</span>
                      </div>
                    </>
                  )}
                </div>
              );
            }
          })()}
        </div>
      )}
    </div>
  );
}
