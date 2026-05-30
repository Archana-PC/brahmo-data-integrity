import { useState } from 'react';

const STATUS_EMOJI = {
  ACTIVE: '✅', SUPERSEDED: '🔒', REVIEW_REQUIRED: '⚠️',
  LEGAL_HOLD: '⚖️', EXPIRED: '⏰',
};

const STATUS_CLASS = {
  ACTIVE: 'badge-active', SUPERSEDED: 'badge-superseded',
  REVIEW_REQUIRED: 'badge-review', LEGAL_HOLD: 'badge-legal', EXPIRED: 'badge-expired',
};

const TYPE_CLASS = {
  CONSTRAINT: 'type-constraint', DECISION: 'type-decision',
  ANTI_PATTERN: 'type-anti-pattern', FACT: 'type-fact',
};

export default function NodeList({ nodes, currentUser, onSupersede, onLegalHold, onReleaseHold }) {
  const [expandedId, setExpandedId] = useState(null);
  const [filter, setFilter] = useState('ALL');

  const filtered = filter === 'ALL' ? nodes : nodes.filter(n => n.status === filter);

  return (
    <div className="fade-in">
      <div style={{ display: 'flex', gap: 6, marginBottom: 16, flexWrap: 'wrap' }}>
        {['ALL', 'ACTIVE', 'SUPERSEDED', 'REVIEW_REQUIRED', 'LEGAL_HOLD'].map(s => (
          <button key={s} className={`btn ${filter === s ? 'btn-primary' : 'btn-outline'}`}
            onClick={() => setFilter(s)} style={{ fontSize: '0.72rem', padding: '5px 12px' }}>
            {s === 'ALL' ? '📋 All' : `${STATUS_EMOJI[s]} ${s.replace('_', ' ')}`}
          </button>
        ))}
      </div>

      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: 12 }}>
        Showing {filtered.length} of {nodes.length} nodes
      </div>

      {filtered.map(node => (
        <div key={node.id} className="card">
          <div className="card-header">
            <div>
              <span className="card-id">{node.id}</span>
              <span className={`badge ${TYPE_CLASS[node.type]}`} style={{ marginLeft: 8, fontSize: '0.65rem' }}>
                {node.type}
              </span>
            </div>
            <span className={`badge ${STATUS_CLASS[node.status]}`}>
              {STATUS_EMOJI[node.status]} {node.status}
            </span>
          </div>

          <div className="card-title">{node.title}</div>

          <div className="card-content" style={{
            maxHeight: expandedId === node.id ? 'none' : '60px',
            overflow: 'hidden',
          }}>
            {node.content}
          </div>

          <button className="btn btn-outline" onClick={() => setExpandedId(expandedId === node.id ? null : node.id)}
            style={{ marginTop: 6, fontSize: '0.7rem', padding: '3px 10px' }}>
            {expandedId === node.id ? '▲ Collapse' : '▼ Expand'}
          </button>

          <div className="card-meta">
            <span>📅 {new Date(node.created_at).toLocaleDateString()}</span>
            <span>👤 {node.created_by}</span>
            {node.department && <span>🏥 {node.department}</span>}
            <span>⭐ {(node.importance * 100).toFixed(0)}%</span>
            {node.superseded_by && <span>➡️ Replaced by: {node.superseded_by}</span>}
          </div>

          <div className="card-actions">
            {node.status === 'ACTIVE' && (
              <>
                <button className="btn btn-primary" onClick={() => onSupersede(node)}>
                  🔄 Supersede
                </button>
                {currentUser?.role === 'ADMIN' && (
                  <button className="btn btn-danger" onClick={() => onLegalHold(node)}>
                    ⚖️ Legal Hold
                  </button>
                )}
              </>
            )}
            {node.status === 'LEGAL_HOLD' && currentUser?.role === 'ADMIN' && (
              <button className="btn btn-success" onClick={() => onReleaseHold(node)}>
                🔓 Release Hold
              </button>
            )}
            {node.status === 'SUPERSEDED' && (
              <span style={{ fontSize: '0.75rem', color: 'var(--status-superseded)', fontStyle: 'italic' }}>
                🔒 SUPERSEDED is FINAL — cannot reactivate
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
