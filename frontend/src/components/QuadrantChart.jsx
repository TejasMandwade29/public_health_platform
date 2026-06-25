import React from 'react';
import { 
  ScatterChart, 
  Scatter, 
  XAxis, 
  YAxis, 
  ZAxis, 
  CartesianGrid, 
  Tooltip, 
  ReferenceLine, 
  ResponsiveContainer,
  Cell
} from 'recharts';

export default function QuadrantChart({ 
  scores = [], 
  selectedDistrictId = null, 
  onSelectDistrict = () => {} 
}) {
  
  // Format data for the scatter plot
  const data = scores.map(s => ({
    id: s.district_id,
    name: s.district_name,
    x: s.infrastructure_index, // X axis (Resource Capacity)
    y: s.service_delivery_index, // Y axis (Service Quality)
    composite: s.composite_score,
    rank: s.composite_rank
  }));

  // Median thresholds
  const xMedian = 50;
  const yMedian = 50;

  // Custom tooltips
  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      
      let quadrantName = '';
      if (data.x >= xMedian && data.y >= yMedian) quadrantName = 'Optimal Performance (High Resource / High Quality)';
      else if (data.x < xMedian && data.y >= yMedian) quadrantName = 'Resource Efficient (Low Resource / High Quality)';
      else if (data.x >= xMedian && data.y < yMedian) quadrantName = 'Quality Deficit (High Resource / Low Quality)';
      else quadrantName = 'Systemic Support Required (Low Resource / Low Quality)';

      return (
        <div className="map-tooltip" style={{ transform: 'none', position: 'static' }}>
          <div className="map-tooltip-title">{data.name}</div>
          <div>Overall Health Score: <span style={{ fontWeight: 700 }}>{data.composite.toFixed(1)}</span> (Rank #{data.rank})</div>
          <div style={{ fontSize: '0.75rem', marginTop: '4px' }}>
            <div>Service Quality: {data.y.toFixed(1)}</div>
            <div>Resource Capacity: {data.x.toFixed(1)}</div>
          </div>
          <div style={{ fontSize: '0.7rem', color: 'var(--color-mid)', marginTop: '6px', fontWeight: 600 }}>
            {quadrantName}
          </div>
        </div>
      );
    }
    return null;
  };

  const handleScatterClick = (e) => {
    if (e && e.id) {
      onSelectDistrict(e.id);
    }
  };

  const getPointColor = (point) => {
    if (point.id === selectedDistrictId) return 'var(--primary)'; // Selected highlights trust blue
    if (point.x >= xMedian && point.y >= yMedian) return 'var(--color-high)'; // Optimal: Teal
    if (point.x < xMedian && point.y >= yMedian) return '#3b82f6'; // Efficient: Blue
    if (point.x >= xMedian && point.y < yMedian) return 'var(--color-mid)'; // Quality Deficit: Amber
    return 'var(--color-low)'; // Systemic Support: Rose
  };

  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', position: 'relative' }}>
      
      {/* Absolute Overlays for visual quadrants guides */}
      <div style={{ position: 'absolute', top: '15%', left: '15%', fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-secondary)', opacity: 0.5, pointerEvents: 'none' }}>
        RESOURCE EFFICIENT
      </div>
      <div style={{ position: 'absolute', top: '15%', right: '8%', fontSize: '0.7rem', fontWeight: 700, color: 'var(--color-high)', opacity: 0.6, pointerEvents: 'none' }}>
        OPTIMAL PERFORMANCE
      </div>
      <div style={{ position: 'absolute', bottom: '22%', left: '15%', fontSize: '0.7rem', fontWeight: 700, color: 'var(--color-low)', opacity: 0.6, pointerEvents: 'none' }}>
        SYSTEMIC SUPPORT REQUIRED
      </div>
      <div style={{ position: 'absolute', bottom: '22%', right: '8%', fontSize: '0.7rem', fontWeight: 700, color: 'var(--color-mid)', opacity: 0.6, pointerEvents: 'none' }}>
        QUALITY DEFICIT
      </div>

      <div style={{ flex: 1, minHeight: '320px' }}>
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart
            margin={{ top: 20, right: 20, bottom: 25, left: 10 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
            <XAxis 
              type="number" 
              dataKey="x" 
              name="Resource Capacity" 
              domain={[0, 100]}
              stroke="var(--text-secondary)"
              label={{ value: 'Healthcare Facilities & Resource Capacity', position: 'bottom', offset: 5, fill: 'var(--text-secondary)', fontSize: 11, fontWeight: 600 }}
              tickLine={false}
            />
            <YAxis 
              type="number" 
              dataKey="y" 
              name="Service Quality" 
              domain={[0, 100]}
              stroke="var(--text-secondary)"
              label={{ value: 'Healthcare Quality & Service Quality', angle: -90, position: 'insideLeft', offset: 0, fill: 'var(--text-secondary)', fontSize: 11, fontWeight: 600 }}
              tickLine={false}
            />
            <ZAxis type="number" range={[100, 100]} />
            <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3' }} />
            
            {/* Reference Quadrant Lines */}
            <ReferenceLine x={xMedian} stroke="var(--slate-400)" strokeDasharray="5 5" />
            <ReferenceLine y={yMedian} stroke="var(--slate-400)" strokeDasharray="5 5" />
            
            <Scatter 
              name="Districts" 
              data={data} 
              onClick={handleScatterClick}
              style={{ cursor: 'pointer' }}
            >
              {data.map((entry, index) => (
                <Cell 
                  key={`cell-${index}`} 
                  fill={getPointColor(entry)}
                  stroke={entry.id === selectedDistrictId ? '#ffffff' : 'transparent'}
                  strokeWidth={2}
                  r={entry.id === selectedDistrictId ? 9 : 6}
                />
              ))}
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </div>

      <div className="quadrant-legend" style={{ borderTop: '1px solid var(--border-color)', paddingTop: '0.75rem', marginTop: '0.5rem' }}>
        <div className="quadrant-legend-item">
          <span className="quadrant-dot" style={{ backgroundColor: 'var(--color-high)' }}></span>
          <span>Optimal</span>
        </div>
        <div className="quadrant-legend-item">
          <span className="quadrant-dot" style={{ backgroundColor: '#3b82f6' }}></span>
          <span>Efficient</span>
        </div>
        <div className="quadrant-legend-item">
          <span className="quadrant-dot" style={{ backgroundColor: 'var(--color-mid)' }}></span>
          <span>Quality Deficit</span>
        </div>
        <div className="quadrant-legend-item">
          <span className="quadrant-dot" style={{ backgroundColor: 'var(--color-low)' }}></span>
          <span>Systemic Support</span>
        </div>
      </div>
    </div>
  );
}
