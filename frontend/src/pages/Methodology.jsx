import React from 'react';
import { Cpu, Info } from 'lucide-react';

export default function Methodology() {
  return (
    <div>
      {/* Target Persona and Primary Question Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1.5rem' }}>
        <div>
          <span className="persona-badge technical-badge">
            Audience Focus: Technical Reviewers & Recruiters
          </span>
        </div>
        <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
          Primary Question: How does the platform process data and generate these insights?
        </div>
      </div>

      <div style={{ marginBottom: '2rem' }}>
        <h1 className="page-title" style={{ fontFamily: 'var(--font-heading)', fontWeight: 800 }}>Analytical Methodology</h1>
        <p className="page-subtitle">Mathematical formulation of scaling thresholds, composite weights, and anomaly-detection criteria.</p>
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <h2 style={{ fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1.5rem', marginBottom: '1rem', color: 'var(--primary)' }}>
          Composite Score Formulation
        </h2>
        <p style={{ fontSize: '0.925rem', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '1rem' }}>
          The Observatory aggregates capacity inputs and operational outputs into a single composite benchmark.
          By combining these indices, we identify whether a district is limited by raw capacity (Infrastructure) or operational efficacy (Service Delivery).
        </p>
        <div style={{ padding: '1rem', backgroundColor: 'var(--bg-primary)', borderRadius: '8px', border: '1px solid var(--border-color)', fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1.1rem', textAlign: 'center', margin: '1rem 0' }}>
          Composite Score = (Healthcare Service Score * 0.60) + (Healthcare Infrastructure Score * 0.40)
        </div>
      </div>

      <div className="grid grid-cols-2" style={{ marginBottom: '2rem' }}>
        <div className="card">
          <h3 style={{ fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1.25rem', marginBottom: '0.75rem', color: 'var(--primary)' }}>
            Healthcare Service Score
          </h3>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '1rem' }}>
            The Healthcare Service Score measures primary care outputs using maternal and child health markers from the HMIS system.
          </p>
          <div style={{ padding: '0.75rem', backgroundColor: 'var(--bg-primary)', borderRadius: '6px', fontSize: '0.8rem', fontFamily: 'var(--mono)', marginBottom: '1rem' }}>
            Base Service Score = (ANC 4+ visits * 0.35) + (Inst. Deliveries * 0.35) + (Full Immunization * 0.30)
          </div>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
            To penalize reporting gaps, we apply a confidence adjustment based on data completeness:
          </p>
          <div style={{ padding: '0.75rem', backgroundColor: 'var(--bg-primary)', borderRadius: '6px', fontSize: '0.8rem', fontFamily: 'var(--mono)', marginTop: '0.5rem' }}>
            Final Service Score = Base Service Score * (0.85 + 0.15 * Completeness)
          </div>
        </div>

        <div className="card">
          <h3 style={{ fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1.25rem', marginBottom: '0.75rem', color: 'var(--primary)' }}>
            Healthcare Infrastructure Score
          </h3>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '1rem' }}>
            The Healthcare Infrastructure Score measures public facility capacities relative to the population size (per 1 Lakh).
          </p>
          <div style={{ padding: '0.75rem', backgroundColor: 'var(--bg-primary)', borderRadius: '6px', fontSize: '0.8rem', fontFamily: 'var(--mono)', marginBottom: '1rem' }}>
            Density = (Facility Count / Population) * 100,000
          </div>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
            To avoid outlier distortions from major cities or tiny regions, density values are Winsorized (5th/95th percentile) and Min-Max scaled:
          </p>
          <div style={{ padding: '0.75rem', backgroundColor: 'var(--bg-primary)', borderRadius: '6px', fontSize: '0.8rem', fontFamily: 'var(--mono)', marginTop: '0.5rem' }}>
            Scaled Score = ((Winsorized - Min) / (Max - Min)) * 100
          </div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <h3 style={{ fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1.25rem', marginBottom: '1rem', color: 'var(--primary)' }}>
          Monitored Health Indicators
        </h3>
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Domain</th>
                <th>Indicator Code</th>
                <th>Description</th>
                <th>Weight</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Service</td>
                <td>delivery_anc_4_or_more_visits_pct</td>
                <td>% of pregnant women registered receiving 4 or more antenatal care checkups.</td>
                <td>35%</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Service</td>
                <td>delivery_institutional_deliveries_pct</td>
                <td>% of total deliveries occurring inside institutional health facilities.</td>
                <td>35%</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Service</td>
                <td>delivery_full_immunization_pct</td>
                <td>% of infants completing full primary vaccination schedule.</td>
                <td>30%</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Infrastructure</td>
                <td>infra_sub_center_count</td>
                <td>Number of active sub-health centers per 1 Lakh population.</td>
                <td>16.67%</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Infrastructure</td>
                <td>infra_phc_count</td>
                <td>Number of active Primary Health Centers (PHC) per 1 Lakh population.</td>
                <td>16.67%</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Infrastructure</td>
                <td>infra_chc_count</td>
                <td>Number of active Community Health Centers (CHC) per 1 Lakh population.</td>
                <td>16.67%</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Infrastructure</td>
                <td>infra_public_bed_count</td>
                <td>Number of public health facility beds per 1 Lakh population.</td>
                <td>16.67%</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Infrastructure</td>
                <td>infra_doctor_phc_count</td>
                <td>Number of doctors active inside PHCs per 1 Lakh population.</td>
                <td>16.67%</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Healthcare Infrastructure</td>
                <td>infra_specialist_chc_count</td>
                <td>Number of specialist doctors active inside CHCs per 1 Lakh population.</td>
                <td>16.67%</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* Dataset Provenance Status Section */}
      <div className="card">
        <div className="card-title">
          <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Cpu size={18} />
            Data Source Provenance & Status
          </span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Status flags of ingested analytics repositories</span>
        </div>
        <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '1.5rem', lineHeight: 1.6 }}>
          The platform ingests administrative, geospatial, and service indicators from several repositories. The status flags below describe the current source classifications for the active reporting cycle:
        </p>
        <div className="grid grid-cols-5" style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
          <div style={{ padding: '1rem', borderRight: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>LGD</div>
            <span className="badge badge-high">REAL</span>
          </div>
          <div style={{ padding: '1rem', borderRight: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>GeoJSON</div>
            <span className="badge badge-mid">HYBRID</span>
          </div>
          <div style={{ padding: '1rem', borderRight: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>HMIS</div>
            <span className="badge badge-low" style={{ backgroundColor: 'var(--slate-200)', color: 'var(--slate-600)', border: '1px solid var(--slate-300)' }}>SYNTHETIC</span>
          </div>
          <div style={{ padding: '1rem', borderRight: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>RHS</div>
            <span className="badge badge-low" style={{ backgroundColor: 'var(--slate-200)', color: 'var(--slate-600)', border: '1px solid var(--slate-300)' }}>SYNTHETIC</span>
          </div>
          <div style={{ padding: '1rem' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>Demographics</div>
            <span className="badge badge-low" style={{ backgroundColor: 'var(--slate-200)', color: 'var(--slate-600)', border: '1px solid var(--slate-300)' }}>SYNTHETIC</span>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
          <Info size={14} style={{ flexShrink: 0, color: 'var(--primary)' }} />
          <span>This platform demonstrates a production-ready analytics architecture. Certain datasets are simulated because official government portals restrict automated public access through CAPTCHAs, authentication, unstable endpoints, and unavailable machine-readable exports. The ETL pipelines, validation framework, scoring methodology, API architecture, and visualization layer are designed to accept real datasets without code changes.</span>
        </div>
      </div>
    </div>
  );
}
