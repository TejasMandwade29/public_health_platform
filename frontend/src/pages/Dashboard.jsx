import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import MaharashtraMap from '../components/MaharashtraMap';
import QuadrantChart from '../components/QuadrantChart';
import { 
  ShieldAlert, 
  ArrowUpRight, 
  TrendingUp, 
  Activity, 
  CheckCircle, 
  AlertTriangle, 
  FileText, 
  BookOpen 
} from 'lucide-react';
import { getScores, getOutliers } from '../api/dashboard';

export default function Dashboard() {
  const navigate = useNavigate();
  const [scores, setScores] = useState([]);
  const [outliers, setOutliers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeMetric, setActiveMetric] = useState('composite_score');
  const [selectedDistrictId, setSelectedDistrictId] = useState(null);

  useEffect(() => {
    Promise.all([
      getScores(),
      getOutliers()
    ])
      .then(([scoresData, outliersData]) => {
        setScores(scoresData);
        setOutliers(outliersData);
        setLoading(false);
      })
      .catch(err => {
        console.error('Error fetching dashboard data:', err);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div style={{ padding: '2rem 0' }}>
        <div className="skeleton-title skeleton"></div>
        <div className="grid grid-cols-4" style={{ marginBottom: '2rem' }}>
          <div className="card skeleton" style={{ height: '100px' }}></div>
          <div className="card skeleton" style={{ height: '100px' }}></div>
          <div className="card skeleton" style={{ height: '100px' }}></div>
          <div className="card skeleton" style={{ height: '100px' }}></div>
        </div>
        <div className="hero-grid">
          <div className="card skeleton" style={{ height: '400px' }}></div>
          <div className="card skeleton" style={{ height: '400px' }}></div>
        </div>
      </div>
    );
  }

  // Calculate State KPIs
  const totalDistricts = scores.length;
  const avgComposite = scores.reduce((sum, s) => sum + s.composite_score, 0) / totalDistricts;
  const avgSdi = scores.reduce((sum, s) => sum + s.service_delivery_index, 0) / totalDistricts;
  const avgInfra = scores.reduce((sum, s) => sum + s.infrastructure_index, 0) / totalDistricts;
  const avgConfidence = scores.reduce((sum, s) => sum + s.confidence_score, 0) / totalDistricts;
  const activeOutliersCount = outliers.length;

  const selectedDistrict = scores.find(s => s.district_id === selectedDistrictId);

  // Deterministic Dynamic Recommendations Generator
  const generateRecommendations = () => {
    const list = [];
    
    // 1. High Priority: critical outliers
    outliers.forEach(o => {
      list.push({
        id: o.district_id,
        district: o.district_name,
        priority: o.severity === 'critical' ? 'High' : 'Medium',
        action: o.explanation,
        type: o.outlier_type.replace(/_/g, ' ').toUpperCase(),
      });
    });

    // 2. Medium Priority: service quality gaps (high infra, low service)
    scores.forEach(s => {
      const alreadyRecommended = list.some(item => item.id === s.district_id);
      if (!alreadyRecommended) {
        if (s.infrastructure_index > 60 && s.service_delivery_index < 45) {
          list.push({
            id: s.district_id,
            district: s.district_name,
            priority: 'Medium',
            action: `Establish utilization audit in local clinics to address healthcare quality gaps despite strong resource capacity (${s.infrastructure_index.toFixed(1)} infrastructure score).`,
            type: 'CAPACITY UNDERUTILIZATION'
          });
        }
      }
    });

    // 3. Monitoring: low reporting confidence score
    scores.forEach(s => {
      const alreadyRecommended = list.some(item => item.id === s.district_id);
      if (!alreadyRecommended && s.confidence_score < 75) {
        list.push({
          id: s.district_id,
          district: s.district_name,
          priority: 'Monitoring',
          action: `Initiate local reporting verification audit due to elevated data variance (${s.confidence_score}% reliability index).`,
          type: 'DATA RELIABILITY AUDIT'
        });
      }
    });

    // Sort: High first, then Medium, then Monitoring
    const priorityWeight = { 'High': 3, 'Medium': 2, 'Monitoring': 1 };
    return list.sort((a, b) => priorityWeight[b.priority] - priorityWeight[a.priority]);
  };

  const dynamicRecommendations = generateRecommendations();

  // Helper to format metric name for display
  const getMetricLabel = (m) => {
    if (m === 'composite_score') return 'Overall Health Score';
    if (m === 'service_delivery_index') return 'Healthcare Service Quality';
    return 'Healthcare Resource Capacity';
  };

  return (
    <div>
      {/* Target Persona and Primary Question Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <div>
          <span className="persona-badge executive-badge">
            Audience Focus: State Health Secretary & Policy Planners
          </span>
        </div>
        <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
          Primary Question: What is happening state-wide, and where is intervention needed?
        </div>
      </div>

      {/* Executive Summary Hero Briefing */}
      <div className="card executive-hero" style={{ marginBottom: '2rem', borderLeft: '6px solid var(--primary)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '1rem', marginBottom: '1.5rem' }}>
          <div>
            <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: '2rem', fontWeight: 800, letterSpacing: '-0.02em', margin: 0 }}>
              State Health System Executive Briefing
            </h1>
            <p style={{ color: 'var(--text-secondary)', marginTop: '0.25rem', fontSize: '0.95rem' }}>
              Real-time administrative summary of capacity anomalies and service delivery metrics.
            </p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span className={`badge ${activeOutliersCount > 0 ? 'badge-low' : 'badge-high'}`} style={{ padding: '0.5rem 1rem', fontSize: '0.85rem' }}>
              System Status: {activeOutliersCount > 0 ? 'Action Required' : 'Normal Operations'}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-4" style={{ gap: '1.5rem' }}>
          <div className="briefing-col">
            <h3 className="briefing-title">Attention Districts</h3>
            <p className="briefing-value" style={{ color: activeOutliersCount > 0 ? 'var(--color-low)' : 'var(--text-primary)' }}>
              {outliers.length > 0 ? outliers.slice(0, 3).map(o => o.district_name).join(', ') : 'None Flagged'}
            </p>
          </div>
          <div className="briefing-col">
            <h3 className="briefing-title">Highest Performing</h3>
            <p className="briefing-value">
              {scores.slice(0, 2).map(s => s.district_name).join(', ')}
            </p>
          </div>
          <div className="briefing-col">
            <h3 className="briefing-title">State Data Reliability</h3>
            <p className="briefing-value" style={{ color: 'var(--color-high)' }}>
              {avgConfidence.toFixed(1)}% Avg
            </p>
          </div>
          <div className="briefing-col">
            <h3 className="briefing-title">Pending Decisions</h3>
            <p className="briefing-value">
              {dynamicRecommendations.filter(r => r.priority === 'High').length} High Priority
            </p>
          </div>
        </div>
      </div>

      {/* Executive Recommendation Panel */}
      <div className="card" style={{ marginBottom: '2rem' }}>
        <div className="card-title">
          <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <TrendingUp size={20} className="primary-icon" />
            Executive Policy & Resource Allocation Recommendations
          </span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Dynamically computed planning decisions based on capacity thresholds</span>
        </div>
        {dynamicRecommendations.length > 0 ? (
          <div className="recommendations-container" style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {dynamicRecommendations.slice(0, 4).map((rec, idx) => (
              <div 
                key={idx} 
                className="recommendation-row" 
                onClick={() => navigate(`/districts/${rec.id}`)}
                style={{ 
                  cursor: 'pointer',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '1rem',
                  borderRadius: '8px',
                  backgroundColor: 'var(--bg-primary)',
                  borderLeft: rec.priority === 'High' ? '4px solid var(--color-low)' : rec.priority === 'Medium' ? '4px solid var(--color-mid)' : '4px solid var(--slate-400)',
                  transition: 'transform 0.15s ease'
                }}
              >
                <div>
                  <span className="badge" style={{ 
                    backgroundColor: rec.priority === 'High' ? 'var(--color-low-bg)' : rec.priority === 'Medium' ? 'var(--color-mid-bg)' : 'var(--slate-100)',
                    color: rec.priority === 'High' ? 'var(--color-low)' : rec.priority === 'Medium' ? 'var(--color-mid)' : 'var(--slate-600)',
                    marginRight: '1rem',
                    fontSize: '0.7rem'
                  }}>
                    {rec.priority} Priority
                  </span>
                  <strong style={{ marginRight: '0.5rem' }}>{rec.district}:</strong>
                  <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>{rec.action}</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <span className="badge" style={{ fontSize: '0.65rem', backgroundColor: 'var(--border-color)', color: 'var(--text-secondary)' }}>
                    {rec.type}
                  </span>
                  <ArrowUpRight size={14} style={{ color: 'var(--text-secondary)' }} />
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p style={{ textAlign: 'center', color: 'var(--color-high)', fontWeight: 600 }}>All reporting sectors operating within normal efficiency thresholds.</p>
        )}
      </div>

      {/* Primary Visualizations Panel */}
      <div className="hero-grid" style={{ marginBottom: '2rem' }}>
        {/* Left: Interactive Map */}
        <div className="card">
          <div className="card-title">
            <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Activity size={18} />
              Geospatial Resource & Quality Map
            </span>
            <select 
              value={activeMetric}
              onChange={(e) => setActiveMetric(e.target.value)}
              style={{
                fontSize: '0.8rem',
                padding: '0.25rem 0.5rem',
                borderRadius: '6px',
                border: '1px solid var(--border-color)',
                backgroundColor: 'var(--bg-secondary)',
                color: 'var(--text-primary)',
                fontWeight: 600
              }}
            >
              <option value="composite_score">Overall Health Score</option>
              <option value="service_delivery_index">Healthcare Service Quality</option>
              <option value="infrastructure_index">Healthcare Resource Capacity</option>
            </select>
          </div>
          <div className="viz-container map-viz-container">
            <MaharashtraMap 
              scores={scores}
              selectedDistrictId={selectedDistrictId}
              onSelectDistrict={setSelectedDistrictId}
              metric={activeMetric}
            />
          </div>
        </div>

        {/* Right: Performance Matrix Scatterplot */}
        <div className="card">
          <div className="card-title">
            <span>Resource Capacity vs. Service Quality Matrix</span>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Plots Infrastructure vs Quality of service</span>
          </div>
          <div className="viz-container">
            <QuadrantChart 
              scores={scores} 
              selectedDistrictId={selectedDistrictId}
              onSelectDistrict={setSelectedDistrictId}
            />
          </div>
        </div>
      </div>

      {/* Selected District Snapshot */}
      {selectedDistrict && (
        <div className="card" style={{ marginBottom: '2rem', border: '2px solid var(--primary)', backgroundColor: 'var(--primary-bg)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
            <div>
              <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--primary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                District Diagnostic Quick Summary
              </span>
              <h2 style={{ fontFamily: 'var(--font-heading)', fontSize: '1.5rem', fontWeight: 800, color: 'var(--slate-900)' }}>
                {selectedDistrict.district_name}
              </h2>
            </div>
            <div style={{ display: 'flex', gap: '2rem' }}>
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--slate-600)', fontWeight: 600 }}>Overall Rank</div>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--slate-900)' }}>#{selectedDistrict.composite_rank}</div>
              </div>
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--slate-600)', fontWeight: 600 }}>Overall Health Score</div>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--slate-900)' }}>{selectedDistrict.composite_score.toFixed(1)}</div>
              </div>
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--slate-600)', fontWeight: 600 }}>Data Reliability</div>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--slate-900)' }}>{selectedDistrict.confidence_score}%</div>
              </div>
            </div>
            <button 
              className="btn btn-primary"
              onClick={() => navigate(`/districts/${selectedDistrict.district_id}`)}
              style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}
            >
              Analyze Why <ArrowUpRight size={16} />
            </button>
          </div>
        </div>
      )}

      {/* Areas Requiring Attention Panel */}
      <div className="card" style={{ marginBottom: '2rem' }}>
        <div className="card-title">
          <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <ShieldAlert style={{ color: activeOutliersCount > 0 ? 'var(--color-low)' : 'var(--color-high)' }} />
            District Alerts & Anomalies ({activeOutliersCount})
          </span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Flags indicating significant capacity or quality deficits</span>
        </div>
        {activeOutliersCount > 0 ? (
          <div className="outliers-container">
            {outliers.map((o, idx) => (
              <div 
                key={idx} 
                className="outlier-card"
                onClick={() => navigate(`/districts/${o.district_id}`)}
                style={{ cursor: 'pointer' }}
              >
                <div>
                  <div className="outlier-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <AlertTriangle size={16} style={{ color: 'var(--color-low)' }} />
                    {o.district_name} — {o.outlier_type.replace(/_/g, ' ').toUpperCase()}
                  </div>
                  <div className="outlier-desc" style={{ marginTop: '0.25rem' }}>{o.explanation}</div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                  <span className={`badge ${o.severity === 'critical' ? 'badge-low' : 'badge-mid'}`}>
                    {o.severity}
                  </span>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
                    Value: {o.index_value?.toFixed(1)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div style={{ textAlign: 'center', padding: '1rem', color: 'var(--color-high)', fontWeight: 600 }}>
            No active alerts or data anomalies detected for this period.
          </div>
        )}
      </div>

      {/* Leaderboard Section */}
      <div className="card" style={{ marginBottom: '2rem' }}>
        <div className="card-title">
          <span>State Performance Rankings</span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Sorted by Overall Health Rank</span>
        </div>
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Overall Rank</th>
                <th>District Name</th>
                <th>Overall Health Score</th>
                <th>Service Quality Score</th>
                <th>Resource Capacity Score</th>
                <th>Data Reliability</th>
              </tr>
            </thead>
            <tbody>
              {scores.map((s) => {
                const isSelected = s.district_id === selectedDistrictId;

                const getConfBadge = (val) => {
                  if (val >= 90) return 'badge-conf-high';
                  if (val >= 75) return 'badge-conf-med';
                  return 'badge-conf-low';
                };

                return (
                  <tr 
                    key={s.district_id} 
                    style={{ 
                      cursor: 'pointer',
                      backgroundColor: isSelected ? 'var(--primary-bg)' : '',
                      borderLeft: isSelected ? '4px solid var(--primary)' : ''
                    }}
                    onClick={() => navigate(`/districts/${s.district_id}`)}
                  >
                    <td style={{ fontWeight: 700 }}>#{s.composite_rank}</td>
                    <td style={{ fontWeight: 600 }}>{s.district_name}</td>
                    <td style={{ fontWeight: 700 }}>{s.composite_score.toFixed(1)}</td>
                    <td>{s.service_delivery_index?.toFixed(1) || 'N/A'} <span style={{ color: 'var(--text-secondary)', fontSize: '0.75rem' }}>(#{s.service_delivery_rank})</span></td>
                    <td>{s.infrastructure_index?.toFixed(1) || 'N/A'} <span style={{ color: 'var(--text-secondary)', fontSize: '0.75rem' }}>(#{s.infrastructure_rank})</span></td>
                    <td>
                      <span className={`badge ${getConfBadge(s.confidence_score)}`}>
                        {s.confidence_score}%
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Methodology Preview & Synthetic Data Position */}
      <div className="card" style={{ border: '1px dashed var(--border-color)', backgroundColor: 'var(--bg-primary)', display: 'flex', gap: '1rem', alignItems: 'center' }}>
        <div style={{ color: 'var(--primary)', padding: '0.5rem', borderRadius: '50%', backgroundColor: 'var(--bg-secondary)' }}>
          <BookOpen size={24} />
        </div>
        <div style={{ flex: 1 }}>
          <h4 style={{ fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1rem' }}>Architectural Notice & Data Provenance</h4>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '0.25rem', lineHeight: '1.4' }}>
            This platform runs on a production-grade ETL and analytics engine. Certain capacity parameters are simulated due to external government portal access limits. The scoring matrix accepts real-world streams out of the box. 
            <span style={{ marginLeft: '0.5rem', fontWeight: 600, color: 'var(--primary)', cursor: 'pointer' }} onClick={() => navigate('/methodology')}>
              Read full methodology ➔
            </span>
          </p>
        </div>
      </div>
    </div>
  );
}
