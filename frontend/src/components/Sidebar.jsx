// Navigation items shown in the left sidebar.
const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'review', label: 'Code Review' },
  { id: 'standards', label: 'Team Standards' },
  { id: 'memories', label: 'Memory Explorer' },
  { id: 'history', label: 'Review History' },
];

// Simple inline SVG icons so we don't need an external icon library.
function NavIcon({ id }) {
  if (id === 'dashboard') {
    return (
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <rect x="3" y="3" width="7" height="9" rx="1" />
        <rect x="14" y="3" width="7" height="5" rx="1" />
        <rect x="14" y="12" width="7" height="9" rx="1" />
        <rect x="3" y="16" width="7" height="5" rx="1" />
      </svg>
    );
  }
  if (id === 'review') {
    return (
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <polyline points="16 18 22 12 16 6" />
        <polyline points="8 6 2 12 8 18" />
      </svg>
    );
  }
  if (id === 'standards') {
    return (
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M9 11l3 3L22 4" />
        <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
      </svg>
    );
  }
  if (id === 'memories') {
    return (
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <ellipse cx="12" cy="5" rx="9" ry="3" />
        <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" />
        <path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3" />
      </svg>
    );
  }
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="12" cy="12" r="10" />
      <polyline points="12 6 12 12 16 14" />
    </svg>
  );
}

// Left navigation sidebar with live Groq and Hindsight connection indicators.
export default function Sidebar({ activePage, onNavigate, isOpen, onClose, health }) {
  const groqOk = Boolean(health && health.groq_configured);
  const hindsightOk = Boolean(health && health.hindsight_connected);
  const hindsightConfigured = Boolean(health && health.hindsight_configured);

  return (
    <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
      <div className="brand">
        <div className="brand-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
            <path d="M12 2L2 7l10 5 10-5-10-5z" />
            <path d="M2 17l10 5 10-5" />
            <path d="M2 12l10 5 10-5" />
          </svg>
        </div>
        <div>
          <div className="brand-name">CodeMind AI</div>
          <div className="brand-tagline">Hindsight Learning Reviewer</div>
        </div>
      </div>

      <nav className="nav-list">
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`nav-item ${activePage === item.id ? 'active' : ''}`}
            onClick={() => {
              onNavigate(item.id);
              onClose();
            }}
          >
            <NavIcon id={item.id} />
            <span>{item.label}</span>
          </button>
        ))}
      </nav>

      {/* Live backend status summary from /api/health */}
      <div className="sidebar-status">
        <div className="status-row">
          <span>Groq AI</span>
          <span className="status-dot">
            <span className={`dot ${groqOk ? 'dot-green' : 'dot-red'}`} />
            {groqOk ? 'Ready' : 'No Key'}
          </span>
        </div>
        <div className="status-row">
          <span>Hindsight</span>
          <span className="status-dot">
            <span
              className={`dot ${
                hindsightOk ? 'dot-green' : hindsightConfigured ? 'dot-amber' : 'dot-red'
              }`}
            />
            {hindsightOk ? 'Connected' : hindsightConfigured ? 'Unavailable' : 'No Key'}
          </span>
        </div>
      </div>
    </aside>
  );
}
