import { useEffect, useRef, useState } from 'react';
import { fetchMemories, searchMemoriesSemantic } from '../services/api';

function formatDate(isoStr) {
  if (!isoStr) return '';
  return new Date(isoStr).toLocaleString();
}

// Memory Explorer page for inspecting retained Hindsight memories, reflection summaries, and semantic search.
export default function MemoryExplorerPage({ defaultProjectName, onProjectNameChange }) {
  const initialProjectRef = useRef((defaultProjectName || 'default').trim() || 'default');
  const [projectName, setProjectName] = useState(defaultProjectName || 'default');
  const [searchQuery, setSearchQuery] = useState('');
  const [memoryType, setMemoryType] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchMode, setSearchMode] = useState('list');

  async function loadAllMemories(targetProject, filterType = memoryType) {
    const clean = (targetProject || 'default').trim() || 'default';
    setLoading(true);
    setError(null);
    setSearchMode('list');
    try {
      const res = await fetchMemories({
        projectName: clean,
        memoryType: filterType || undefined,
        includeReflection: true,
      });
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Fetch initial memories once on mount without double-fetching when projectName changes in parent state.
  useEffect(() => {
    let cancelled = false;
    fetchMemories({
      projectName: initialProjectRef.current,
      includeReflection: true,
    })
      .then((res) => {
        if (!cancelled) {
          setData(res);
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

  // Run semantic search (Hindsight Recall) or fall back to listing all memories when query is blank.
  async function handleSemanticSearch(e) {
    e.preventDefault();
    const cleanProject = projectName.trim() || 'default';
    if (onProjectNameChange) {
      onProjectNameChange(cleanProject);
    }
    if (!searchQuery.trim()) {
      await loadAllMemories(cleanProject);
      return;
    }

    setLoading(true);
    setError(null);
    setSearchMode('semantic');
    try {
      const res = await searchMemoriesSemantic({
        project_name: cleanProject,
        query: searchQuery.trim(),
      });
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Memory Explorer</h1>
          <p className="page-subtitle">
            Inspect memories retained by Hindsight, team preferences, and semantic recall results.
          </p>
        </div>
        {data && <span className="badge badge-neutral mono">Bank: {data.bank_id}</span>}
      </div>

      {/* Project selector, memory type filter, and semantic search bar */}
      <form className="card" onSubmit={handleSemanticSearch}>
        <div className="form-grid">
          <div className="field-group" style={{ marginBottom: 0 }}>
            <label className="field-label" htmlFor="mem-project">
              Project / Team Name
            </label>
            <input
              id="mem-project"
              type="text"
              className="input"
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
            />
          </div>

          <div className="field-group" style={{ marginBottom: 0 }}>
            <label className="field-label" htmlFor="mem-type">
              Memory Type Filter
            </label>
            <select
              id="mem-type"
              className="select"
              value={memoryType}
              onChange={(e) => {
                const nextType = e.target.value;
                setMemoryType(nextType);
                loadAllMemories(projectName, nextType);
              }}
            >
              <option value="">All Types</option>
              <option value="world">World Facts</option>
              <option value="experience">Experiences</option>
              <option value="observation">Observations</option>
            </select>
          </div>
        </div>

        <div className="field-group" style={{ marginTop: '14px' }}>
          <label className="field-label" htmlFor="mem-search">
            Semantic Recall Query
          </label>
          <div className="btn-row">
            <input
              id="mem-search"
              type="text"
              className="input"
              placeholder="e.g. Black formatting, SQL injection, Python preferences..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{ flex: 1 }}
            />
            <button type="submit" className="btn btn-primary" disabled={loading}>
              Search Memories
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={loading}
              onClick={() => {
                setSearchQuery('');
                if (onProjectNameChange) {
                  onProjectNameChange(projectName.trim() || 'default');
                }
                loadAllMemories(projectName);
              }}
            >
              Refresh All
            </button>
          </div>
        </div>
      </form>

      {error && (
        <div className="alert alert-danger" style={{ marginTop: '16px' }}>
          {error}
        </div>
      )}

      {data && !data.available && (
        <div className="alert alert-warning" style={{ marginTop: '16px' }}>
          <strong>Hindsight Unavailable:</strong> {data.error || 'Cannot reach Hindsight Cloud.'}
        </div>
      )}

      {/* Hindsight Reflection synthesis card */}
      {data && data.reflection_summary && (
        <div className="card" style={{ marginTop: '16px' }}>
          <h2 className="card-title">Hindsight Reflection Summary</h2>
          <p style={{ fontSize: '14px', color: 'var(--text-secondary)', whiteSpace: 'pre-wrap' }}>
            {data.reflection_summary}
          </p>
        </div>
      )}

      {/* List of stored or recalled Hindsight memories */}
      <div className="card" style={{ marginTop: '16px' }}>
        <div className="issue-header">
          <h2 className="card-title" style={{ marginBottom: 0 }}>
            {searchMode === 'semantic' ? 'Semantic Recall Results' : 'Stored Hindsight Memories'} (
            {data ? data.memories.length : 0})
          </h2>
          {data && data.available && (
            <span className="badge badge-success">Live Hindsight Data</span>
          )}
        </div>

        {loading ? (
          <div className="empty-state">Querying Hindsight...</div>
        ) : !data || !data.available ? (
          <div className="empty-state">
            Connect Hindsight Cloud with a valid API key to explore retained memories.
          </div>
        ) : data.memories.length === 0 ? (
          <div className="empty-state">
            No memories found in bank <span className="mono">{data.bank_id}</span>.
          </div>
        ) : (
          <div>
            {data.memories.map((mem, idx) => (
              <div className="memory-card" key={mem.id || idx}>
                <div style={{ fontSize: '14px', color: 'var(--text-primary)' }}>{mem.text}</div>
                {mem.reason_useful && (
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '6px' }}>
                    <strong>Why useful:</strong> {mem.reason_useful}
                  </div>
                )}
                <div className="memory-tags">
                  {mem.memory_type && <span className="badge badge-accent">{mem.memory_type}</span>}
                  {mem.context && <span className="badge badge-neutral">{mem.context}</span>}
                  {(mem.tags || []).map((tag) => (
                    <span key={tag} className="badge badge-neutral">
                      #{tag}
                    </span>
                  ))}
                  {mem.created_at && (
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)', marginLeft: 'auto' }}>
                      {formatDate(mem.created_at)}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
