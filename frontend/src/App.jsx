import React from 'react';
import { Routes, Route, NavLink } from 'react-router-dom';
import { Activity } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import DistrictProfile from './pages/DistrictProfile';
import Architecture from './pages/Architecture';
import Methodology from './pages/Methodology';
import './App.css';

function App() {
  return (
    <div className="app-container">
      {/* Global Header */}
      <header className="header">
        <div className="header-brand">
          <div className="header-logo">
            <Activity size={18} />
          </div>
          <span className="header-title">
            Maharashtra Public Health Observatory <span className="header-tag">MPHO</span>
          </span>
        </div>
        <nav>
          <ul className="nav-links">
            <li>
              <NavLink 
                to="/" 
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                end
              >
                Dashboard
              </NavLink>
            </li>
            <li>
              <NavLink 
                to="/architecture" 
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              >
                Architecture
              </NavLink>
            </li>
            <li>
              <NavLink 
                to="/methodology" 
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              >
                Methodology
              </NavLink>
            </li>
          </ul>
        </nav>
      </header>

      {/* Main Content Area */}
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/districts/:id" element={<DistrictProfile />} />
          <Route path="/architecture" element={<Architecture />} />
          <Route path="/methodology" element={<Methodology />} />
        </Routes>
      </main>

      {/* Global Footer */}
      <footer className="footer">
        <p>© 2026 Maharashtra Public Health Observatory (MPHO). Built for research, educational, and portfolio purposes.</p>
        <p style={{ fontSize: '0.75rem', marginTop: '0.25rem', opacity: 0.7 }}>
          Vite + React + FastAPI + PostGIS Analytics Engine.
        </p>
      </footer>
    </div>
  );
}

export default App;
