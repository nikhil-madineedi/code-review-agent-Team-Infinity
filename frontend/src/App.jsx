import { useEffect, useState } from 'react';
import Sidebar from './components/Sidebar';
import CodeReviewPage from './pages/CodeReviewPage';
import DashboardPage from './pages/DashboardPage';
import MemoryExplorerPage from './pages/MemoryExplorerPage';
import ReviewHistoryPage from './pages/ReviewHistoryPage';
import TeamStandardsPage from './pages/TeamStandardsPage';
import { fetchHealth } from './services/api';

// Root application shell managing sidebar navigation and shared project context.
export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [sharedProjectName, setSharedProjectName] = useState('default');
  const [selectedReviewId, setSelectedReviewId] = useState(null);

  // Refresh backend health indicators whenever the user switches pages.
  useEffect(() => {
    fetchHealth()
      .then((data) => setHealth(data))
      .catch(() => setHealth(null));
  }, [activePage]);

  // Open a specific review directly inside Review History when clicked from the Dashboard.
  function handleOpenReviewFromDashboard(reviewId) {
    setSelectedReviewId(reviewId);
    setActivePage('history');
  }

  return (
    <div className="app-layout">
      {/* Mobile-only top bar with hamburger toggle */}
      <div className="mobile-topbar">
        <strong style={{ fontSize: '15px' }}>CodeMind AI</strong>
        <button
          type="button"
          className="menu-btn"
          onClick={() => setMobileMenuOpen((prev) => !prev)}
        >
          {mobileMenuOpen ? 'Close' : 'Menu'}
        </button>
      </div>

      <Sidebar
        activePage={activePage}
        onNavigate={(page) => {
          if (page !== 'history') {
            setSelectedReviewId(null);
          }
          setActivePage(page);
        }}
        isOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
        health={health}
      />

      <main className="main-area">
        <div className="main-content">
          {activePage === 'dashboard' && (
            <DashboardPage
              onNavigate={setActivePage}
              onOpenReview={handleOpenReviewFromDashboard}
            />
          )}
          {activePage === 'review' && (
            <CodeReviewPage
              defaultProjectName={sharedProjectName}
              onProjectNameChange={setSharedProjectName}
            />
          )}
          {activePage === 'standards' && (
            <TeamStandardsPage
              defaultProjectName={sharedProjectName}
              onProjectNameChange={setSharedProjectName}
            />
          )}
          {activePage === 'memories' && (
            <MemoryExplorerPage
              defaultProjectName={sharedProjectName}
              onProjectNameChange={setSharedProjectName}
            />
          )}
          {activePage === 'history' && (
            <ReviewHistoryPage
              selectedReviewId={selectedReviewId}
              onSelectReviewId={setSelectedReviewId}
            />
          )}
        </div>
      </main>
    </div>
  );
}
