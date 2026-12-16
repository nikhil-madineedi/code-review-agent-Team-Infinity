import { useState } from 'react';
import { submitIssueFeedback } from '../services/api';
import MemoryPanel from './MemoryPanel';
import SeverityBadge from './SeverityBadge';

const FEEDBACK_ACTIONS = ['Accept', 'Reject', 'Not relevant', 'Already handled'];

export default function ReviewResults({ review, onFeedbackRecorded }) {
  const [selectedActions, setSelectedActions] = useState({});
  const [explanations, setExplanations] = useState({});
  const [submittingIndex, setSubmittingIndex] = useState(null);
  const [feedbackResults, setFeedbackResults] = useState({});
  const [feedbackErrors, setFeedbackErrors] = useState({});

  if (!review) {
    return null;
  }

  const existingFeedbacksByIndex = {};
  (review.feedbacks || []).forEach((fb) => {
    if (!existingFeedbacksByIndex[fb.issue_index]) {
      existingFeedbacksByIndex[fb.issue_index] = [];
    }
    existingFeedbacksByIndex[fb.issue_index].push(fb);
  });

  async function handleSaveFeedback(issueIndex) {
    const action = selectedActions[issueIndex];
    if (!action) {
      setFeedbackErrors((prev) => ({
        ...prev,
        [issueIndex]: 'Select a feedback action before saving.',
      }));
      return;
    }

    setSubmittingIndex(issueIndex);
    setFeedbackErrors((prev) => ({ ...prev, [issueIndex]: null }));
    try {
      const result = await submitIssueFeedback(review.id, {
        issue_index: issueIndex,
        action,
        explanation: explanations[issueIndex] || '',
      });
      setFeedbackResults((prev) => ({ ...prev, [issueIndex]: result }));
      if (onFeedbackRecorded) {
        onFeedbackRecorded(result.feedback);
      }
    } catch (err) {
      setFeedbackErrors((prev) => ({ ...prev, [issueIndex]: err.message }));
    } finally {
      setSubmittingIndex(null);
    }
  }

  return (
    <div style={{ marginTop: '20px' }}>
      <MemoryPanel
        bankId={review.bank_id}
        memories={review.retrieved_memories}
        reflectionSummary={review.reflection_summary}
        memoryStatus={review.memory_status}
        memoryWarning={review.memory_warning}
      />

      <div className="card" style={{ marginTop: '16px' }}>
        <div className="issue-header">
          <div>
            <h3 className="card-title" style={{ marginBottom: '2px' }}>
              Review Summary — {review.project_name} ({review.language})
            </h3>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              Review #{review.id} · Status: {review.status}
            </span>
          </div>
          <span
            className={`badge ${
              review.issues.length === 0 ? 'badge-success' : 'badge-accent'
            }`}
          >
            {review.issues.length} {review.issues.length === 1 ? 'Issue' : 'Issues'} Found
          </span>
        </div>

        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '8px' }}>
          {review.summary}
        </p>

        {review.no_significant_issues || review.issues.length === 0 ? (
          <div className="alert alert-success" style={{ marginTop: '14px', marginBottom: 0 }}>
            No significant issues were found in the submitted code.
          </div>
        ) : (
          <div>
            {review.issues.map((issue, idx) => {
              const savedList = existingFeedbacksByIndex[idx] || [];
              const latestResult = feedbackResults[idx];
              const errorMsg = feedbackErrors[idx];

              return (
                <div className="issue-card" key={idx}>
                  <div className="issue-header">
                    <div className="issue-title">
                      {idx + 1}. {issue.title}
                    </div>
                    <div className="issue-meta">
                      {issue.category && (
                        <span className="badge badge-neutral">{issue.category}</span>
                      )}
                      <SeverityBadge severity={issue.severity} />
                    </div>
                  </div>

                  <div className="issue-section">
                    <strong>Explanation:</strong> {issue.explanation}
                  </div>

                  {issue.snippet_or_line && (
                    <div className="issue-section">
                      <strong>Location / Snippet:</strong>
                      <pre className="code-block">{issue.snippet_or_line}</pre>
                    </div>
                  )}

                  <div className="issue-section">
                    <strong>Suggested Improvement:</strong>
                    <pre className="code-block">{issue.suggested_improvement}</pre>
                  </div>

                  <div className="issue-section">
                    <strong>Reason for Suggestion:</strong> {issue.reason}
                  </div>

                  <div className="feedback-box">
                    <div className="field-label" style={{ marginBottom: '8px' }}>
                      Developer Feedback (teaches Hindsight for future reviews)
                    </div>
                    <div className="feedback-actions">
                      {FEEDBACK_ACTIONS.map((action) => (
                        <button
                          key={action}
                          type="button"
                          className={`feedback-chip ${
                            selectedActions[idx] === action ? 'selected' : ''
                          }`}
                          onClick={() =>
                            setSelectedActions((prev) => ({ ...prev, [idx]: action }))
                          }
                        >
                          {action}
                        </button>
                      ))}
                    </div>

                    <div className="field-group" style={{ marginBottom: '10px' }}>
                      <input
                        type="text"
                        className="input"
                        placeholder="Optional explanation (e.g., We use Black formatting and do not want manual formatting suggestions)"
                        value={explanations[idx] || ''}
                        onChange={(e) =>
                          setExplanations((prev) => ({ ...prev, [idx]: e.target.value }))
                        }
                      />
                    </div>

                    <div className="btn-row">
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        disabled={submittingIndex === idx}
                        onClick={() => handleSaveFeedback(idx)}
                      >
                        {submittingIndex === idx ? 'Saving Feedback...' : 'Save Feedback to Hindsight'}
                      </button>
                    </div>

                    {errorMsg && (
                      <div className="alert alert-danger" style={{ marginTop: '10px', marginBottom: 0 }}>
                        {errorMsg}
                      </div>
                    )}

                    {latestResult && (
                      <div
                        className={`alert ${
                          latestResult.memory_saved ? 'alert-success' : 'alert-warning'
                        }`}
                        style={{ marginTop: '10px', marginBottom: 0 }}
                      >
                        {latestResult.memory_saved ? (
                          <span>
                            Feedback recorded and retained in Hindsight bank{' '}
                            <span className="mono">{latestResult.bank_id}</span>.
                            {latestResult.repeated_pattern_retained
                              ? ' Repeated pattern was also flagged in Hindsight.'
                              : ''}
                          </span>
                        ) : (
                          <span>
                            Feedback saved locally in SQLite, but Hindsight retain failed:{' '}
                            {latestResult.memory_error || 'Unknown Hindsight error.'}
                          </span>
                        )}
                      </div>
                    )}

                    {savedList.length > 0 && (
                      <div style={{ marginTop: '10px', fontSize: '12px', color: 'var(--text-secondary)' }}>
                        <strong>Recorded Feedback History:</strong>
                        {savedList.map((fb) => (
                          <div key={fb.id} style={{ marginTop: '4px' }}>
                            <span className="badge badge-neutral" style={{ marginRight: '6px' }}>
                              {fb.action}
                            </span>
                            <span>{fb.explanation || 'No explanation'}</span>
                            <span style={{ marginLeft: '8px', color: 'var(--text-muted)' }}>
                              ({fb.memory_saved ? 'Saved in Hindsight' : 'Not saved in Hindsight'})
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
