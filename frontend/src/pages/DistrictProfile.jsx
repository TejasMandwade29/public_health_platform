import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import RadarChart from '../components/RadarChart';
import { ArrowLeft, ShieldAlert, Users, Layers, TrendingUp } from 'lucide-react';
import { getDistrictProfile } from '../api/districts';

export default function DistrictProfile() {
  const { id } = useParams();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDistrictProfile(id)
      .then(data => {
        setProfile(data);
        setLoading(false);
      })
      .catch(err => {
        console.error('Error fetching district profile:', err);
        setLoading(false);
      });
  }, [id]);

  if (loading) {
    return (
      <div style={{ padding: '2rem 0' }}>
        <div className="back-link skeleton skeleton-text" style={{ width: '150px' }}></div>
        <div className="skeleton-title skeleton"></div>
        <div className="card skeleton" style={{ height: '200px', marginBottom: '2rem' }}></div>
        <div className="grid grid-cols-2">
          <div className="card skeleton" style={{ height: '350px' }}></div>
          <div className="card skeleton" style={{ height: '350px' }}></div>
        </div>
      </div>
    );
  }

  if (!profile) {
    return (
      <div style={{ padding: '2rem 0', textAlign: 'center' }}>
        <Link to="/" className="back-link">
          <ArrowLeft size={16} /> Back to observatory
        </Link>
        <div className="card" style={{ padding: '3rem', border: '1px solid var(--border-color)' }}>
          <h2 style={{ color: 'var(--color-low)' }}>District Briefing Not Found</h2>
          <p style={{ color: 'var(--text-secondary)' }}>The requested district profile does not exist or has no computed scores.</p>
        </div>
      </div>
    );
  }

  // Baseline medians for explainability drivers
  const baselines = {
    delivery_anc_4_or_more_visits_pct: 70.0,
    delivery_institutional_deliveries_pct: 80.0,
    delivery_full_immunization_pct: 75.0,
    scaled_infra_sub_center_count: 50.0,
    scaled_infra_phc_count: 50.0,
    scaled_infra_chc_count: 50.0,
    scaled_infra_public_bed_count: 50.0,
    scaled_infra_doctor_phc_count: 50.0,
    scaled_infra_specialist_chc_count: 50.0
  };

  const metricLabels = {
    delivery_anc_4_or_more_visits_pct: 'ANC 4+ Visits Coverage',
    delivery_institutional_deliveries_pct: 'Institutional Deliveries Rate',
    delivery_full_immunization_pct: 'Full Immunization Coverage',
    scaled_infra_sub_center_count: 'Sub-center Density',
    scaled_infra_phc_count: 'PHC Density',
    scaled_infra_chc_count: 'CHC Density',
    scaled_infra_public_bed_count: 'Public Bed Capacity',
    scaled_infra_doctor_phc_count: 'PHC Doctor Staffing',
    scaled_infra_specialist_chc_count: 'CHC Specialist Staffing'
  };

  const syntheticMetrics = [
    'scaled_infra_sub_center_count',
    'scaled_infra_phc_count',
    'scaled_infra_chc_count',
    'scaled_infra_public_bed_count',
    'scaled_infra_doctor_phc_count',
    'scaled_infra_specialist_chc_count'
  ];

  // Dynamic Driver Extraction Logic
  const getDrivers = () => {
    const positives = [];
    const negatives = [];
    const comps = profile.component_scores || {};

    Object.keys(baselines).forEach(key => {
      const val = comps[key];
      if (val !== undefined && val !== null) {
        const diff = val - baselines[key];
        const label = metricLabels[key];
        const displayVal = key.includes('pct') ? `${val.toFixed(1)}%` : `${val.toFixed(1)}/100`;

        if (diff > 5) {
          positives.push({ label, val: displayVal, diff });
        } else if (diff < -5) {
          negatives.push({ label, val: displayVal, diff });
        }
      }
    });

    positives.sort((a, b) => b.diff - a.diff);
    negatives.sort((a, b) => a.diff - b.diff);

    return { positives, negatives };
  };

  const { positives, negatives } = getDrivers();

  const getConfBadge = (val) => {
    if (val >= 90) return 'badge-conf-high';
    if (val >= 75) return 'badge-conf-med';
    return 'badge-conf-low';
  };

  return (
    <div>
      {/* Target Persona and Primary Question Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <div>
          <span className="persona-badge district-badge">
            Audience Focus: District Health Officers & Local Administrators
          </span>
        </div>
        <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
          Primary Question: Why is this district performing this way?
        </div>
      </div>

      <Link to="/" className="back-link" style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.5rem', fontWeight: 600 }}>
        <ArrowLeft size={16} /> Back to observatory home
      </Link>

      {/* District Header Executive Overview */}
      <div className="card" style={{ marginBottom: '2rem', borderLeft: '6px solid var(--primary)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1.5rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
              <span>{profile.state_name} State</span>
              <span>•</span>
              <Users size={14} /> <span>Population: {profile.population?.toLocaleString() || 'N/A'}</span>
              <span>•</span>
              <Layers size={14} /> <span>Area: {profile.area_sq_km?.toLocaleString()} sq. km</span>
            </div>
            <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: '2.5rem', fontWeight: 800, margin: '0.5rem 0', letterSpacing: '-0.03em' }}>
              {profile.district_name} District Report
            </h1>
            <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.5rem' }}>
              <span className={`badge ${getConfBadge(profile.confidence_score)}`}>
                {profile.confidence_score}% Data Reliability
              </span>
              <span className="badge" style={{ backgroundColor: 'var(--bg-primary)', border: '1px solid var(--border-color)', color: 'var(--text-secondary)' }}>
                ETL Model: V{profile.methodology_version}
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '1.5rem', padding: '1rem', backgroundColor: 'var(--bg-primary)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em' }}>Overall Rank</div>
              <div style={{ fontSize: '2.25rem', fontWeight: 800, color: 'var(--primary)' }}>#{profile.composite_rank}</div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Score: {profile.composite_score?.toFixed(1)}</div>
            </div>
            <div style={{ width: '1px', backgroundColor: 'var(--border-color)' }}></div>
            <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
              <div style={{ fontSize: '0.8rem', display: 'flex', justifyContent: 'space-between', gap: '1.5rem', marginBottom: '0.5rem' }}>
                <span style={{ color: 'var(--text-secondary)' }}>Service Quality Score:</span>
                <span style={{ fontWeight: 700 }}>{profile.service_delivery_index?.toFixed(1)} (Rank #{profile.service_delivery_rank})</span>
              </div>
              <div style={{ fontSize: '0.8rem', display: 'flex', justifyContent: 'space-between', gap: '1.5rem' }}>
                <span style={{ color: 'var(--text-secondary)' }}>Resource Capacity Score:</span>
                <span style={{ fontWeight: 700 }}>{profile.infrastructure_index?.toFixed(1)} (Rank #{profile.infrastructure_rank})</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Dynamic Drivers (Insights First) */}
      <div className="grid grid-cols-2" style={{ marginBottom: '2rem' }}>
        {/* Key Strengths */}
        <div className="card" style={{ borderTop: '4px solid var(--color-high)' }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--color-high)', fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1.15rem' }}>
            <TrendingUp size={20} />
            Primary Strengths
          </h3>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '0.25rem', marginBottom: '1rem' }}>
            Health indicators where this district outperforms the state baseline.
          </p>
          <div className="driver-list" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {positives.length > 0 ? (
              positives.map((p, idx) => (
                <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.75rem', backgroundColor: 'var(--bg-primary)', borderRadius: '6px' }}>
                  <span style={{ fontSize: '0.9rem', fontWeight: 600 }}>{p.label}</span>
                  <span className="badge badge-high" style={{ fontSize: '0.75rem' }}>{p.val}</span>
                </div>
              ))
            ) : (
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', fontStyle: 'italic' }}>No indicators significantly above baseline.</p>
            )}
          </div>
        </div>

        {/* Areas Needing Improvement */}
        <div className="card" style={{ borderTop: '4px solid var(--color-low)' }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--color-low)', fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1.15rem' }}>
            <ShieldAlert size={20} />
            Key Improvement Areas
          </h3>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '0.25rem', marginBottom: '1rem' }}>
            Capacity gaps or service deficits below the state baseline.
          </p>
          <div className="driver-list" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {negatives.length > 0 ? (
              negatives.map((n, idx) => (
                <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.75rem', backgroundColor: 'var(--bg-primary)', borderRadius: '6px' }}>
                  <span style={{ fontSize: '0.9rem', fontWeight: 600 }}>{n.label}</span>
                  <span className="badge badge-low" style={{ fontSize: '0.75rem' }}>{n.val}</span>
                </div>
              ))
            ) : (
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', fontStyle: 'italic' }}>No indicators significantly below baseline.</p>
            )}
          </div>
        </div>
      </div>

      {/* Visual Analytics */}
      <div className="grid grid-cols-2" style={{ marginBottom: '2rem' }}>
        {/* Radar Chart Visual */}
        <div className="card">
          <div className="card-title">
            <span>District Performance Profile</span>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Comparing indicators vs. State Medians (50.0 Base)</span>
          </div>
          <div className="viz-container">
            <RadarChart componentScores={profile.component_scores} />
          </div>
        </div>

        {/* Specific Active Alerts */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column' }}>
          <div className="card-title">
            <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <ShieldAlert style={{ color: profile.outlier_flags.length > 0 ? 'var(--color-low)' : 'var(--color-high)' }} />
              Active Capacity Alerts & Operational Anomalies ({profile.outlier_flags.length})
            </span>
          </div>
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
            {profile.outlier_flags.length > 0 ? (
              <div className="outliers-container" style={{ width: '100%' }}>
                {profile.outlier_flags.map((o, idx) => (
                  <div key={idx} className="outlier-card" style={{ borderLeft: '4px solid var(--color-low)', background: 'var(--bg-primary)', padding: '1rem', borderRadius: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <div className="outlier-title" style={{ color: 'var(--color-low)', textTransform: 'uppercase', fontSize: '0.8rem', fontWeight: 700 }}>
                        {o.outlier_type.replace(/_/g, ' ')}
                      </div>
                      <div className="outlier-desc" style={{ marginTop: '0.25rem', fontSize: '0.85rem' }}>{o.explanation}</div>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '0.25rem' }}>
                      <span className="badge badge-low">{o.severity}</span>
                      <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Score: {o.index_value?.toFixed(1)}</span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ textAlign: 'center', color: 'var(--color-high)', fontWeight: 600 }}>
                No capacity deficits or operational anomalies flagged for this district.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Raw Indicator Reference Table (Pushed to bottom) */}
      <div className="card">
        <div className="card-title">
          <span>Detailed Indicator Audit Logs</span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Reference metrics and data source verification status</span>
        </div>
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Focus Area</th>
                <th>Indicator Metric</th>
                <th>Computed Value</th>
                <th>State Benchmark</th>
                <th>Source Type</th>
              </tr>
            </thead>
            <tbody>
              {Object.keys(baselines).map((key) => {
                const val = profile.component_scores?.[key];
                const baseline = baselines[key];
                const isSynthetic = syntheticMetrics.includes(key);
                const isSdi = key.startsWith('delivery');

                return (
                  <tr key={key}>
                    <td style={{ fontWeight: 600 }}>
                      {isSdi ? 'Service Quality' : 'Resource Capacity'}
                    </td>
                    <td>{metricLabels[key]}</td>
                    <td style={{ fontWeight: 700 }}>
                      {val !== undefined && val !== null 
                        ? (key.includes('pct') ? `${val.toFixed(1)}%` : val.toFixed(1))
                        : 'N/A'}
                    </td>
                    <td>
                      {key.includes('pct') ? `${baseline.toFixed(1)}%` : `${baseline.toFixed(1)}/100`}
                    </td>
                    <td>
                      {isSynthetic ? (
                        <span className="badge" style={{ backgroundColor: 'var(--slate-200)', color: 'var(--slate-600)', border: '1px solid var(--slate-300)', fontSize: '0.7rem' }}>
                          Synthetic Check
                        </span>
                      ) : (
                        <span className="badge badge-high" style={{ fontSize: '0.7rem' }}>
                          Verified Stream
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
