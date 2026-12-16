import { useState } from 'react';
import ReviewResults from '../components/ReviewResults';
import { submitCodeReview } from '../services/api';

const LANGUAGES = ['Python', 'Java', 'JavaScript', 'C', 'C++'];

// Sample snippet with both formatting and security issues for quick testing.
const SAMPLE_PYTHON = `def calculate_discount(price,user_type):
    if user_type=="vip":
        return price*0.8
    else:
        return price*0.95

def get_user(conn, user_id):
    query = f"SELECT * FROM users WHERE id = {user_id}"
    return conn.execute(query).fetchone()
`;

// Code submission page where developers pick a project/language, paste code, and submit for AI review.
export default function CodeReviewPage({ defaultProjectName, onProjectNameChange }) {
  const [projectName, setProjectName] = useState(defaultProjectName || 'default');
  const [language, setLanguage] = useState('Python');
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [review, setReview] = useState(null);

  // Send code to POST /api/reviews and store the returned review + retrieved memories.
  async function handleSubmit(e) {
    e.preventDefault();
    if (!projectName.trim()) {
      setError('Please enter a project or team name.');
      return;
    }
    if (!code.trim()) {
      setError('Please paste code to review.');
      return;
    }

    setLoading(true);
    setError(null);
    if (onProjectNameChange) {
      onProjectNameChange(projectName.trim());
    }

    try {
      const result = await submitCodeReview({
        project_name: projectName.trim(),
        language,
        code,
      });
      setReview(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Update the visible review state immediately when a developer saves feedback on an issue.
  function handleFeedbackRecorded(newFeedback) {
    setReview((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        status: 'Feedback Recorded',
        feedbacks: [...(prev.feedbacks || []), newFeedback],
      };
    });
  }

  const lineCount = code ? code.split('\n').length : 0;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Code Review</h1>
          <p className="page-subtitle">
            Submit code to run a memory-aware review powered by Hindsight and Groq.
          </p>
        </div>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => {
            setLanguage('Python');
            setCode(SAMPLE_PYTHON);
          }}
        >
          Load Sample Python Snippet
        </button>
      </div>

      {/* Code submission form */}
      <form className="card" onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="field-group" style={{ marginBottom: 0 }}>
            <label className="field-label" htmlFor="project-name-input">
              Project / Team Name
            </label>
            <input
              id="project-name-input"
              type="text"
              className="input"
              placeholder="e.g. backend-team or payment-api"
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
            />
          </div>

          <div className="field-group" style={{ marginBottom: 0 }}>
            <label className="field-label" htmlFor="language-select">
              Programming Language
            </label>
            <select
              id="language-select"
              className="select"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              {LANGUAGES.map((lang) => (
                <option key={lang} value={lang}>
                  {lang}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="field-group" style={{ marginTop: '14px' }}>
          <div className="issue-header" style={{ marginBottom: '4px' }}>
            <label className="field-label" htmlFor="code-editor">
              Code Editor
            </label>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              {lineCount} {lineCount === 1 ? 'line' : 'lines'}
            </span>
          </div>
          <textarea
            id="code-editor"
            className="textarea code-editor"
            placeholder="Paste your Python, Java, JavaScript, C, or C++ code here..."
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
        </div>

        {error && <div className="alert alert-danger">{error}</div>}

        <div className="btn-row">
          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? 'Recalling Memory & Analyzing Code...' : 'Submit for AI Review'}
          </button>
          {code && (
            <button
              type="button"
              className="btn btn-secondary"
              disabled={loading}
              onClick={() => {
                setCode('');
                setReview(null);
                setError(null);
              }}
            >
              Clear
            </button>
          )}
        </div>
      </form>

      {/* Retrieved Hindsight context, AI review summary, and issue feedback controls */}
      <ReviewResults review={review} onFeedbackRecorded={handleFeedbackRecorded} />
    </div>
  );
}
