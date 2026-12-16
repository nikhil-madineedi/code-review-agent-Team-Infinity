import { useEffect, useState } from 'react';
import ReviewResults from '../components/ReviewResults';
import { fetchReviewDetail, fetchReviewHistory } from '../services/api';

function formatDate(isoStr) {
  if (!isoStr) return '';
  return new Date(isoStr).toLocaleString();
}

// Displays past code reviews stored in SQLite and opens any review in full detail.
export default function ReviewHistoryPage({ selectedReviewId, onSelectReviewId }) {
  const [projectFilter, setProjectFilter] = useState('');
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [selectedReview, setSelectedReview] = useState(null);
  const [error, setError] = useState(null);

  async function loadHistory(filterValue = projectFilter) {
    setLoading(true);
    setError(null);
    try {
      const rows = await fetchReviewHistory(filterValue.trim() || undefined);
      setReviews(rows);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Open a review directly from the history table without triggering the parent selectedReviewId effect.
  async function openReview(reviewId) {
    setDetailLoading(true);
    setError(null);
    try {
      const detail = await fetchReviewDetail(reviewId);
      setSelectedReview(detail);
    } catch (err) {
      setError(err.message);
    } finally {
      setDetailLoading(false);
    }
  }

  // Load the review list once when the Review History page mounts.
  useEffect(() => {
    let cancelled = false;
    fetchReviewHistory()
      .then((rows) => {
        if (!cancelled) {
          setReviews(rows);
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

  // Load a specific review when navigated here from the Dashboard's Recent Reviews table.
  useEffect(() => {
    if (!selectedReviewId) {
      return;
    }
    let cancelled = false;
    Promise.resolve()
      .then(() => {
        if (!cancelled) {
          setDetailLoading(true);
          setError(null);
        }
        return fetchReviewDetail(selectedReviewId);
      })
      .then((detail) => {
        if (!cancelled) {
          setSelectedReview(detail);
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
          setDetailLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [selectedReviewId]);

  function handleFeedbackRecorded(newFeedback) {
    setSelectedReview((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        status: 'Feedback Recorded',
        feedbacks: [...(prev.feedbacks || []), newFeedback],
      };
    });
    loadHistory();
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Review History</h1>
          <p className="page-subtitle">
            Browse past reviews stored in SQLite and inspect Hindsight memories used for each one.
          </p>
        </div>
        {selectedReview && (
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setSelectedReview(null);
              if (onSelectReviewId) onSelectReviewId(null);
            }}
          >
            Back to Review List
          </button>
        )}
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      {detailLoading && (
        <div className="card">
          <div className="empty-state">Loading review details...</div>
        </div>
      )}

      {/* Detailed view of a single selected review */}
      {selectedReview && !detailLoading ? (
        <div>
          <div className="card">
            <div className="issue-header">
              <div>
                <h2 className="card-title" style={{ marginBottom: '2px' }}>
                  Submitted {selectedReview.language} Code
                </h2>
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  {formatDate(selectedReview.created_at)}
                </span>
              </div>
              <span className="badge badge-neutral mono">Bank: {selectedReview.bank_id}</span>
            </div>
            <pre
              className="code-block"
              style={{ marginTop: '10px', maxHeight: '320px', overflowY: 'auto' }}
            >
              {selectedReview.code}
            </pre>
          </div>

          <ReviewResults
            review={selectedReview}
            onFeedbackRecorded={handleFeedbackRecorded}
          />
        </div>
      ) : (
        /* Review list table with project filter */
        !detailLoading && (
          <div className="card">
            <div className="btn-row" style={{ marginBottom: '14px' }}>
              <input
                type="text"
                className="input"
                placeholder="Filter by project name..."
                value={projectFilter}
                onChange={(e) => setProjectFilter(e.target.value)}
                style={{ maxWidth: '280px' }}
              />
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => loadHistory(projectFilter)}
              >
                Filter
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  setProjectFilter('');
                  loadHistory('');
                }}
              >
                Reset
              </button>
            </div>

            {loading ? (
              <div className="empty-state">Loading review history...</div>
            ) : reviews.length === 0 ? (
              <div className="empty-state">No review records found.</div>
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Project</th>
                      <th>Language</th>
                      <th>Issues</th>
                      <th>Status</th>
                      <th>Memory</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {reviews.map((rev) => (
                      <tr
                        key={rev.id}
                        className="table-row-clickable"
                        onClick={() => openReview(rev.id)}
                      >
                        <td style={{ color: 'var(--text-muted)', fontSize: '12px' }}>
                          {formatDate(rev.created_at)}
                        </td>
                        <td>
                          <strong>{rev.project_name}</strong>
                        </td>
                        <td>{rev.language}</td>
                        <td>{rev.issue_count}</td>
                        <td>
                          <span className="badge badge-neutral">{rev.status}</span>
                        </td>
                        <td>
                          <span
                            className={`badge ${
                              rev.memory_status === 'connected' ? 'badge-success' : 'badge-medium'
                            }`}
                          >
                            {rev.memory_status}
                          </span>
                        </td>
                        <td>
                          <button type="button" className="btn btn-secondary btn-sm">
                            Open
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )
      )}
    </div>
  );
}
