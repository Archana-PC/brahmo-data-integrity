import { useState } from 'react';

export default function PointInTimeQuery({ nodes, onQuery }) {
  const [nodeId, setNodeId] = useState('');
  const [timestamp, setTimestamp] = useState('2025-01-15T10:00');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleQuery = async () => {
    if (!nodeId) return;
    setLoading(true);
    try {
      const data = await onQuery({ node_id: nodeId, target_timestamp: timestamp + ':00Z' });
      setResult(data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fade-in">
      <div className="section-title">🕐 Point-in-Time Reconstruction</div>
      <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 16 }}>
        "What did node X say on date Y?" — Reconstructs exact content from the immutable audit trail.
      </p>

      <div className="grid-2">
        <div className="form-group">
          <label>Node ID</label>
          <select value={nodeId} onChange={e => setNodeId(e.target.value)}>
            <option value="">Select a node...</option>
            {nodes?.map(n => (
              <option key={n.id} value={n.id}>{n.id} — {n.title}</option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label>Point in Time</label>
          <input type="datetime-local" value={timestamp} onChange={e => setTimestamp(e.target.value)} />
        </div>
      </div>

      <button className="btn btn-primary" onClick={handleQuery} disabled={loading || !nodeId}>
        {loading ? '⏳ Querying...' : '🔍 Reconstruct Content'}
      </button>

      {result && (
        <div className="pit-result">
          {result.found ? (
            <>
              <h4>✅ Content Found — {result.node_id} at {new Date(timestamp).toLocaleString()}</h4>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: 8 }}>
                Status at time: <span className={`badge badge-${result.status_at_time?.toLowerCase()}`}>{result.status_at_time}</span>
                &nbsp;• Source: {result.action_that_set_content}
                &nbsp;• Actor: {result.actor_id}
              </div>
              <pre>{result.content_at_time}</pre>
              {result.note && (
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: 8 }}>
                  ℹ️ {result.note}
                </div>
              )}
            </>
          ) : (
            <div className="alert alert-error">{result.error || 'No records found for this query'}</div>
          )}
        </div>
      )}
    </div>
  );
}
