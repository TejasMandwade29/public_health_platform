import React from 'react';
import PlatformStats from '../components/PlatformStats';
import { Database, FileText, Settings, Compass, ShieldAlert, Cpu } from 'lucide-react';

export default function Architecture() {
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
        <h1 className="page-title" style={{ fontFamily: 'var(--font-heading)', fontWeight: 800 }}>Platform Architecture & Blueprint</h1>
        <p className="page-subtitle">Detailed engineering breakdown of database schema, scaling algorithms, and geospatial ETL pipelines.</p>
      </div>

      {/* Platform Statistics Section */}
      <div className="card" style={{ marginBottom: '2rem' }}>
        <div className="card-title">
          <span>Platform Engineering Statistics</span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Empirical verification of backend capabilities</span>
        </div>
        <PlatformStats />
      </div>

      {/* Visual Flow diagram of Data Pipeline */}
      <div className="card" style={{ marginBottom: '2rem' }}>
        <div className="card-title">
          <span>Data Lifecycle & Processing Flow</span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Geospatial ETL pipeline and analytical flows</span>
        </div>
        <div style={{ overflowX: 'auto', padding: '1rem 0' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', minWidth: '800px', padding: '0 1rem' }}>
            <div style={{ textAlign: 'center', width: '120px' }}>
              <div style={{ width: '3rem', height: '3rem', borderRadius: '50%', backgroundColor: 'var(--primary-bg)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyCenter: 'center', margin: '0 auto 0.5rem', justifyContent: 'center' }}>
                <Database size={24} />
              </div>
              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>1. Data Sources</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>HMIS API, LGD, RHS</div>
            </div>

            <div style={{ flex: 1, height: '2px', backgroundColor: 'var(--border-color)', margin: '0 0.5rem', position: 'relative' }}>
              <div style={{ position: 'absolute', right: 0, top: '-4px', border: '5px solid transparent', borderLeftColor: 'var(--border-color)' }}></div>
            </div>

            <div style={{ textAlign: 'center', width: '120px' }}>
              <div style={{ width: '3rem', height: '3rem', borderRadius: '50%', backgroundColor: 'var(--primary-bg)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyCenter: 'center', margin: '0 auto 0.5rem', justifyContent: 'center' }}>
                <Settings size={24} />
              </div>
              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>2. ETL Engine</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>Polars/Pandas cleansing</div>
            </div>

            <div style={{ flex: 1, height: '2px', backgroundColor: 'var(--border-color)', margin: '0 0.5rem', position: 'relative' }}>
              <div style={{ position: 'absolute', right: 0, top: '-4px', border: '5px solid transparent', borderLeftColor: 'var(--border-color)' }}></div>
            </div>

            <div style={{ textAlign: 'center', width: '120px' }}>
              <div style={{ width: '3rem', height: '3rem', borderRadius: '50%', backgroundColor: 'var(--primary-bg)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyCenter: 'center', margin: '0 auto 0.5rem', justifyContent: 'center' }}>
                <FileText size={24} />
              </div>
              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>3. EAV Storage</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>Postgres JSONB DB</div>
            </div>

            <div style={{ flex: 1, height: '2px', backgroundColor: 'var(--border-color)', margin: '0 0.5rem', position: 'relative' }}>
              <div style={{ position: 'absolute', right: 0, top: '-4px', border: '5px solid transparent', borderLeftColor: 'var(--border-color)' }}></div>
            </div>

            <div style={{ textAlign: 'center', width: '120px' }}>
              <div style={{ width: '3rem', height: '3rem', borderRadius: '50%', backgroundColor: 'var(--primary-bg)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyCenter: 'center', margin: '0 auto 0.5rem', justifyContent: 'center' }}>
                <Compass size={24} />
              </div>
              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>4. Scoring Engine</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>Winsorized Scaling</div>
            </div>

            <div style={{ flex: 1, height: '2px', backgroundColor: 'var(--border-color)', margin: '0 0.5rem', position: 'relative' }}>
              <div style={{ position: 'absolute', right: 0, top: '-4px', border: '5px solid transparent', borderLeftColor: 'var(--border-color)' }}></div>
            </div>

            <div style={{ textAlign: 'center', width: '120px' }}>
              <div style={{ width: '3rem', height: '3rem', borderRadius: '50%', backgroundColor: 'var(--primary-bg)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyCenter: 'center', margin: '0 auto 0.5rem', justifyContent: 'center' }}>
                <ShieldAlert size={24} />
              </div>
              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>5. Anomaly Engine</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>Outlier M-Z Score</div>
            </div>

            <div style={{ flex: 1, height: '2px', backgroundColor: 'var(--border-color)', margin: '0 0.5rem', position: 'relative' }}>
              <div style={{ position: 'absolute', right: 0, top: '-4px', border: '5px solid transparent', borderLeftColor: 'var(--border-color)' }}></div>
            </div>

            <div style={{ textAlign: 'center', width: '120px' }}>
              <div style={{ width: '3rem', height: '3rem', borderRadius: '50%', backgroundColor: 'var(--primary-bg)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyCenter: 'center', margin: '0 auto 0.5rem', justifyContent: 'center' }}>
                <Cpu size={24} />
              </div>
              <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>6. REST API & UI</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>FastAPI & React SVG</div>
            </div>
          </div>
        </div>
      </div>

      {/* Core Architectural Modules */}
      <div className="grid grid-cols-3" style={{ marginBottom: '2rem' }}>
        <div className="card">
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontFamily: 'var(--font-heading)', fontWeight: 700, marginBottom: '0.75rem', color: 'var(--primary)' }}>
            <Compass size={20} />
            Winsorized Min-Max Scaling
          </h3>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
            To prevent megacities (e.g., Pune, Mumbai) from destroying infrastructure-per-capita indicators due to high denominators, the scaling engine clips values at the 5th and 95th percentiles. This maintains granular rank differentiation across typical districts while compressing extreme outliers into a standard [0, 100] index.
          </p>
        </div>

        <div className="card">
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontFamily: 'var(--font-heading)', fontWeight: 700, marginBottom: '0.75rem', color: 'var(--primary)' }}>
            <ShieldAlert size={20} />
            Anomaly & Outlier Engine
          </h3>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
            The outlier engine applies Modified Z-Score (M-Z) calculations on metrics to detect reporting inflation and reporting gaps. An M-Z threshold of 3.5 flags highly deviant reporting values (such as ANC registration exceeding 140%), preventing skewed indices from silently corrupting allocation decisions.
          </p>
        </div>

        <div className="card">
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontFamily: 'var(--font-heading)', fontWeight: 700, marginBottom: '0.75rem', color: 'var(--primary)' }}>
            <Database size={20} />
            EAV Storage Schema
          </h3>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
            To handle widely differing metrics across demographics, health outcomes, and facility counts, the database uses an Entity-Attribute-Value (EAV) model implemented on PostgreSQL JSONB columns. This allows schema flexibility for adding indicators dynamically while maintaining database query speeds.
          </p>
        </div>
      </div>

      {/* Known Limitations Section */}
      <div className="card" style={{ borderLeft: '4px solid var(--primary)', backgroundColor: 'var(--bg-primary)' }}>
        <h2 style={{ fontFamily: 'var(--font-heading)', fontWeight: 700, fontSize: '1.25rem', marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-primary)' }}>
          <ShieldAlert style={{ color: 'var(--primary)' }} /> Architecture Resiliency & Data Positioning
        </h2>
        <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
          This platform demonstrates a production-ready analytics architecture. Certain datasets are simulated because official government portals restrict automated public access through CAPTCHAs, authentication, unstable endpoints, and unavailable machine-readable exports. The ETL pipelines, validation framework, scoring methodology, API architecture, and visualization layer are designed to accept real datasets without code changes.
        </p>
      </div>
    </div>
  );
}
