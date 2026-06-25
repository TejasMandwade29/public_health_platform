import React from 'react';

export default function PlatformStats() {
  const stats = [
    { label: 'Districts', val: '36', detail: 'Maharashtra Districts' },
    { label: 'Health Metrics', val: '640', detail: 'HMIS, RHS, Demographics' },
    { label: 'District Scores', val: '36', detail: 'Computed Rank Vectors' },
    { label: 'Outlier Flags', val: '6', detail: 'Statistical Anomalies' },
    { label: 'Automated Tests', val: '45', detail: 'Pytest Suite passing' },
    { label: 'ETL Pipelines', val: '4', detail: 'LGD, GeoJSON, HMIS, RHS' },
    { label: 'Tech Stack', val: 'FastAPI', detail: 'PostgreSQL + PostGIS' },
    { label: 'Backend Status', val: '95%', detail: 'Backend Completion' }
  ];

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem', width: '100%' }}>
      {stats.map((stat, i) => (
        <div 
          key={i} 
          style={{ 
            textAlign: 'center', 
            padding: '1.25rem', 
            backgroundColor: 'var(--bg-primary)', 
            border: '1px solid var(--border-color)', 
            borderRadius: '8px',
            boxShadow: 'var(--shadow-sm)'
          }}
        >
          <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--text-secondary)', fontWeight: 600, letterSpacing: '0.05em' }}>
            {stat.label}
          </div>
          <div style={{ fontFamily: 'var(--font-heading)', fontSize: '1.75rem', fontWeight: 800, color: 'var(--primary)', margin: '0.25rem 0' }}>
            {stat.val}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
            {stat.detail}
          </div>
        </div>
      ))}
    </div>
  );
}
