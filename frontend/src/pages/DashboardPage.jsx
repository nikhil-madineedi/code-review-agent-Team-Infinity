import { useEffect, useState } from 'react';
import { fetchDashboard } from '../services/api';

function formatDate(isoStr) {
  if (!isoStr) return '';
  return new Date(isoStr).toLocaleString();
}

// Overview page showing review counts, Hindsight memory totals, recent reviews, and learning steps.
export default function DashboardPage({ onNavigate, onOpenReview }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Load dashboard metrics once when the Dashboard mounts.
  useEffect(() => {
    let cancelled = false;
    fetchDashboard()
      .then((data) => {
        if (!cancelled) {
          setStats(data);
          setError(null);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">
            Overview of code reviews, findings, and persistent Hindsight team memory.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => onNavigate('review')}>
          New Code Review
        </button>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      {stats && !stats.memory_available && stats.memory_error && (
        <div className="alert alert-warning">
          <strong>Hindsight Memory Unavailable:</strong> {stats.memory_error}
        </div>
      )}

      {/* Top metric cards */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Total Code Reviews</div>
          <div className="stat-value">{loading ? '—' : stats ? stats.total_reviews : 0}</div>
          <div className="stat-note">Stored in local SQLite history</div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Total Issues Identified</div>
          <div className="stat-value">{loading ? '—' : stats ? stats.total_issues : 0}</div>
          <div className="stat-note">Across all reviewed languages</div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Saved Hindsight Memories</div>
          <div className="stat-value">
            {loading
              ? '—'
              : stats && stats.memory_available && stats.saved_memories_count !== null
                ? stats.saved_memories_count
                : 'N/A'}
          </div>
          <div className="stat-note">
            {stats && stats.memory_available
              ? `Active bank: ${stats.active_bank_id}`
              : 'Connect Hindsight Cloud to track memories'}
          </div>
        </div>
      </div>

      <div className="two-col-grid">
        {/* Recent reviews table (clickable rows open Review History) */}
        <div className="card">
          <div className="issue-header">
            <h2 className="card-title" style={{ marginBottom: 0 }}>
              Recent Reviews
            </h2>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onNavigate('history')}
            >
              View All
            </button>
          </div>

          {loading ? (
            <div className="empty-state">Loading recent reviews...</div>
          ) : !stats || stats.recent_reviews.length === 0 ? (
            <div className="empty-state">
              No code reviews yet. Submit your first snippet on the Code Review page.
            </div>
          ) : (
            <div className="table-wrap" style={{ marginTop: '10px' }}>
              <table className="table">
                <thead>
                  <tr>
                    <th>Project</th>
                    <th>Language</th>
                    <th>Issues</th>
                    <th>Status</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_reviews.map((rev) => (
                    <tr
                      key={rev.id}
                      className="table-row-clickable"
                      onClick={() => onOpenReview(rev.id)}
                    >
                      <td>
                        <strong>{rev.project_name}</strong>
                      </td>
                      <td>{rev.language}</td>
                      <td>{rev.issue_count}</td>
                      <td>
                        <span className="badge badge-neutral">{rev.status}</span>
                      </td>
                      <td style={{ color: 'var(--text-muted)', fontSize: '12px' }}>
                        {formatDate(rev.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Short explanation of the Hindsight learning loop */}
        <div className="card">
          <h2 className="card-title">How CodeMind AI Learns</h2>
          <div className="learning-steps">
            <div className="learning-step">
              <div className="step-num">1</div>
              <div>
                <strong style={{ fontSize: '13px' }}>Recall &amp; Reflect</strong>
                <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                  Before analyzing code, Hindsight retrieves team coding standards, past feedback, and recurring patterns for your project bank.
                </p>
              </div>
            </div>

            <div className="learning-step">
              <div className="step-num">2</div>
              <div>
                <strong style={{ fontSize: '13px' }}>Personalized Groq Review</strong>
                <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                  Groq reviews your code using those retrieved memories so it enforces team rules and skips previously rejected suggestions.
                </p>
              </div>
            </div>

            <div className="learning-step">
              <div className="step-num">3</div>
              <div>
                <strong style={{ fontSize: '13px' }}>Retain Developer Feedback</strong>
                <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                  When you Accept, Reject, or explain a finding, Hindsight retains that preference and improves future reviews.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
