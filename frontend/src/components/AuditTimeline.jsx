import { useState } from 'react';

export default function AuditTimeline({ entries }) {
  const [expanded, setExpanded] = useState({});

  const actionClass = (action) => {
    const map = {
      CREATE: 'action-create', SUPERSEDE: 'action-supersede',
      STATUS_CHANGE: 'action-status-change', LEGAL_HOLD: 'action-legal-hold',
      LEGAL_RELEASE: 'action-legal-release', ACCESS_LOGGED: 'action-create',
      CASCADE_SKIP: 'action-cascade-skip',
    };
    return map[action] || '';
  };

  const actionEmoji = (action) => {
    const map = {
      CREATE: '📝', SUPERSEDE: '🔄', STATUS_CHANGE: '🔀',
      LEGAL_HOLD: '⚖️', LEGAL_RELEASE: '🔓', ACCESS_LOGGED: '👁️',
      CASCADE_SKIP: '⏭️',
    };
    return map[action] || '📋';
  };

  if (!entries?.length) return <div className="empty-state">No audit entries found</div>;

  return (
    <div className="fade-in">
      <div className="section-title">📜 Audit Trail (Append-Only, Tamper-Proof)</div>
      <div className="timeline">
        {entries.map((entry, i) => (
          <div key={entry.id || i} className={`timeline-entry ${actionClass(entry.action)}`}>
            <div className="timeline-time">
              {new Date(entry.timestamp).toLocaleString()} • {entry.actor_id}
              {entry.actor_role && ` (${entry.actor_role})`}
            </div>
            <div className="timeline-action">
              {actionEmoji(entry.action)} {entry.action} — Node: {entry.node_id}
            </div>
            {entry.reason && (
              <div className="timeline-detail">💬 {entry.reason}</div>
            )}
            {(entry.old_value || entry.new_value) && (
              <button className="btn btn-outline" style={{ fontSize: '0.68rem', padding: '2px 8px', marginTop: 6 }}
                onClick={() => setExpanded({ ...expanded, [i]: !expanded[i] })}>
                {expanded[i] ? '▲ Hide Snapshot' : '📸 View Full Snapshot'}
              </button>
            )}
            {expanded[i] && (
              <div style={{ marginTop: 8 }}>
                {entry.old_value && (
                  <div>
                    <div style={{ fontSize: '0.68rem', color: 'var(--accent-red)', marginBottom: 2 }}>OLD VALUE (complete snapshot):</div>
                    <div className="timeline-snapshot">{entry.old_value}</div>
                  </div>
                )}
                {entry.new_value && (
                  <div style={{ marginTop: 6 }}>
                    <div style={{ fontSize: '0.68rem', color: 'var(--accent-green)', marginBottom: 2 }}>NEW VALUE (complete snapshot):</div>
                    <div className="timeline-snapshot">{entry.new_value}</div>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
