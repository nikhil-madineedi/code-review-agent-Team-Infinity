// Displays which Hindsight memories and reflection summary were retrieved for a code review.
export default function MemoryPanel({
  bankId,
  memories,
  reflectionSummary,
  memoryStatus,
  memoryWarning,
}) {
  return (
    <div className="card">
      <div className="issue-header">
        <h3 className="card-title" style={{ marginBottom: 0 }}>
          Hindsight Memory Context
        </h3>
        <div className="issue-meta">
          <span className="badge badge-neutral mono">Bank: {bankId}</span>
          <span
            className={`badge ${
              memoryStatus === 'connected' ? 'badge-success' : 'badge-medium'
            }`}
          >
            {memoryStatus === 'connected' ? 'Memory Connected' : 'Memory Degraded'}
          </span>
        </div>
      </div>

      {/* Show a clear warning whenever Hindsight could not be reached */}
      {memoryWarning && (
        <div className="alert alert-warning" style={{ marginTop: '12px', marginBottom: 0 }}>
          <strong>Hindsight Warning:</strong> {memoryWarning}
        </div>
      )}

      {/* Show Hindsight's synthesized reflection if available */}
      {reflectionSummary && (
        <div className="alert alert-info" style={{ marginTop: '12px', marginBottom: 0 }}>
          <strong>Hindsight Reflection:</strong> {reflectionSummary}
        </div>
      )}

      {/* List each retrieved memory unit along with tags and why it was useful */}
      {memories && memories.length > 0 ? (
        <div style={{ marginTop: '12px' }}>
          <div className="field-label" style={{ marginBottom: '6px' }}>
            Retrieved Memories Applied to This Review ({memories.length})
          </div>
          {memories.map((mem, idx) => (
            <div className="memory-card" key={mem.id || idx}>
              <div style={{ fontSize: '13px', color: 'var(--text-primary)' }}>{mem.text}</div>
              {mem.reason_useful && (
                <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '6px' }}>
                  <strong>Why retrieved:</strong> {mem.reason_useful}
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
              </div>
            </div>
          ))}
        </div>
      ) : (
        !memoryWarning && (
          <div style={{ marginTop: '12px', fontSize: '13px', color: 'var(--text-muted)' }}>
            No prior team memories matched this review yet. Submit feedback below or add Team Standards to teach CodeMind AI.
          </div>
        )
      )}
    </div>
  );
}
