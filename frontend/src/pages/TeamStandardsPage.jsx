import { useEffect, useRef, useState } from 'react';
import { createStandard, fetchStandards, updateStandard } from '../services/api';

// Clickable starter rules that prefill the form inputs without saving anything automatically.
const EXAMPLE_RULES = [
  { category: 'Readability', text: 'Prefer readable and simple code.' },
  { category: 'Naming', text: 'Use meaningful variable names.' },
  { category: 'Python', text: 'Follow PEP 8 for Python.' },
  { category: 'Control Flow', text: 'Avoid unnecessary nested conditions.' },
  { category: 'Reliability', text: 'Handle exceptions properly.' },
  { category: 'Architecture', text: "Follow the project's existing architecture." },
];

// Team Standards page for adding, updating, and viewing coding standards stored in Hindsight.
export default function TeamStandardsPage({ defaultProjectName, onProjectNameChange }) {
  const initialProjectRef = useRef((defaultProjectName || 'default').trim() || 'default');
  const [projectName, setProjectName] = useState(defaultProjectName || 'default');
  const [category, setCategory] = useState('General');
  const [ruleText, setRuleText] = useState('');
  const [standardsData, setStandardsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [statusMessage, setStatusMessage] = useState(null);

  // Inline edit state for modifying an existing standard.
  const [editingId, setEditingId] = useState(null);
  const [editCategory, setEditCategory] = useState('');
  const [editRuleText, setEditRuleText] = useState('');

  async function loadStandards(targetProject) {
    const clean = (targetProject || 'default').trim() || 'default';
    setLoading(true);
    setError(null);
    try {
      const data = await fetchStandards(clean);
      setStandardsData(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Load standards once on initial mount using the project name active when this tab opened.
  useEffect(() => {
    let cancelled = false;
    fetchStandards(initialProjectRef.current)
      .then((data) => {
        if (!cancelled) {
          setStandardsData(data);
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

  async function handleAddStandard(e) {
    e.preventDefault();
    if (!ruleText.trim()) {
      setError('Enter a coding standard rule.');
      return;
    }
    const cleanProject = projectName.trim() || 'default';
    if (onProjectNameChange) {
      onProjectNameChange(cleanProject);
    }
    setSaving(true);
    setError(null);
    setStatusMessage(null);
    try {
      const created = await createStandard({
        project_name: cleanProject,
        category: category.trim() || 'General',
        rule_text: ruleText.trim(),
      });
      setRuleText('');
      setStatusMessage(
        created.memory_saved
          ? {
              type: 'success',
              text: `Standard saved and retained in Hindsight bank ${created.bank_id}.`,
            }
          : {
              type: 'warning',
              text: `Standard recorded locally, but Hindsight retain failed: ${created.memory_error || 'Unknown error'}`,
            }
      );
      await loadStandards(cleanProject);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleSaveEdit(standardId) {
    if (!editRuleText.trim()) {
      setError('Rule text cannot be empty.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const updated = await updateStandard(standardId, {
        category: editCategory.trim() || 'General',
        rule_text: editRuleText.trim(),
      });
      setEditingId(null);
      setStatusMessage(
        updated.memory_saved
          ? {
              type: 'success',
              text: `Updated standard retained in Hindsight bank ${updated.bank_id}.`,
            }
          : {
              type: 'warning',
              text: `Updated locally, but Hindsight retain failed: ${updated.memory_error || 'Unknown error'}`,
            }
      );
      await loadStandards(projectName);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Team Standards</h1>
          <p className="page-subtitle">
            Define coding rules stored in Hindsight and applied during every code review.
          </p>
        </div>
        {standardsData && (
          <span className="badge badge-neutral mono">Bank: {standardsData.bank_id}</span>
        )}
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      {statusMessage && (
        <div
          className={`alert ${
            statusMessage.type === 'success' ? 'alert-success' : 'alert-warning'
          }`}
        >
          {statusMessage.text}
        </div>
      )}

      {standardsData && !standardsData.memory_available && standardsData.memory_error && (
        <div className="alert alert-warning">
          <strong>Hindsight Status:</strong> {standardsData.memory_error}
        </div>
      )}

      {/* Add new coding standard form */}
      <form className="card" onSubmit={handleAddStandard}>
        <h2 className="card-title">Add Coding Standard</h2>

        <div className="form-grid">
          <div className="field-group" style={{ marginBottom: 0 }}>
            <label className="field-label" htmlFor="std-project">
              Project / Team Name
            </label>
            <div className="btn-row">
              <input
                id="std-project"
                type="text"
                className="input"
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                style={{ flex: 1 }}
              />
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  if (onProjectNameChange) onProjectNameChange(projectName.trim() || 'default');
                  loadStandards(projectName);
                }}
              >
                Load Project
              </button>
            </div>
          </div>

          <div className="field-group" style={{ marginBottom: 0 }}>
            <label className="field-label" htmlFor="std-category">
              Category
            </label>
            <input
              id="std-category"
              type="text"
              className="input"
              placeholder="e.g. Python, Security, Architecture"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            />
          </div>
        </div>

        <div className="field-group" style={{ marginTop: '14px' }}>
          <label className="field-label" htmlFor="std-rule">
            Standard Rule
          </label>
          <textarea
            id="std-rule"
            className="textarea"
            rows={3}
            placeholder="Describe the coding standard your team follows..."
            value={ruleText}
            onChange={(e) => setRuleText(e.target.value)}
          />
          <div className="chip-list">
            {EXAMPLE_RULES.map((ex) => (
              <button
                key={ex.text}
                type="button"
                className="suggestion-chip"
                onClick={() => {
                  setCategory(ex.category);
                  setRuleText(ex.text);
                }}
              >
                + {ex.text}
              </button>
            ))}
          </div>
        </div>

        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Saving to Hindsight...' : 'Save Team Standard'}
        </button>
      </form>

      {/* Standards recorded in SQLite along with their Hindsight save confirmation */}
      <div className="card" style={{ marginTop: '16px' }}>
        <h2 className="card-title">
          Configured Standards ({standardsData ? standardsData.standards.length : 0})
        </h2>
        {loading ? (
          <div className="empty-state">Loading standards...</div>
        ) : !standardsData || standardsData.standards.length === 0 ? (
          <div className="empty-state">
            No standards added for this project yet. Add one above or click an example rule.
          </div>
        ) : (
          <div>
            {standardsData.standards.map((std) => (
              <div className="memory-card" key={std.id}>
                {editingId === std.id ? (
                  <div>
                    <div className="field-group">
                      <input
                        type="text"
                        className="input"
                        value={editCategory}
                        onChange={(e) => setEditCategory(e.target.value)}
                      />
                    </div>
                    <div className="field-group">
                      <textarea
                        className="textarea"
                        rows={2}
                        value={editRuleText}
                        onChange={(e) => setEditRuleText(e.target.value)}
                      />
                    </div>
                    <div className="btn-row">
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        disabled={saving}
                        onClick={() => handleSaveEdit(std.id)}
                      >
                        Save Changes
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => setEditingId(null)}
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <div>
                    <div className="issue-header" style={{ marginBottom: '6px' }}>
                      <div className="issue-meta">
                        <span className="badge badge-accent">{std.category}</span>
                        <span
                          className={`badge ${
                            std.memory_saved ? 'badge-success' : 'badge-medium'
                          }`}
                        >
                          {std.memory_saved ? 'Saved in Hindsight' : 'Hindsight Not Confirmed'}
                        </span>
                      </div>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => {
                          setEditingId(std.id);
                          setEditCategory(std.category);
                          setEditRuleText(std.rule_text);
                        }}
                      >
                        Edit
                      </button>
                    </div>
                    <div style={{ fontSize: '14px', color: 'var(--text-primary)' }}>
                      {std.rule_text}
                    </div>
                    {std.memory_error && (
                      <div style={{ fontSize: '12px', color: 'var(--warning-text)', marginTop: '6px' }}>
                        Hindsight error: {std.memory_error}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Live Hindsight memories tagged as coding-standard */}
      {standardsData &&
        standardsData.hindsight_memories &&
        standardsData.hindsight_memories.length > 0 && (
          <div className="card" style={{ marginTop: '16px' }}>
            <h2 className="card-title">
              Hindsight Stored Standards ({standardsData.hindsight_memories.length})
            </h2>
            {standardsData.hindsight_memories.map((mem, idx) => (
              <div className="memory-card" key={mem.id || idx}>
                <div style={{ fontSize: '13px', color: 'var(--text-primary)' }}>{mem.text}</div>
                <div className="memory-tags">
                  {(mem.tags || []).map((tag) => (
                    <span key={tag} className="badge badge-neutral">
                      #{tag}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
    </div>
  );
}
