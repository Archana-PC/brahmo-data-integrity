export default function StateMachineDiagram() {
  const transitions = [
    { from: 'ACTIVE', to: 'SUPERSEDED', label: 'Supersede (irreversible)', color: '#8b5cf6' },
    { from: 'ACTIVE', to: 'REVIEW_REQUIRED', label: 'Cascade invalidation', color: '#f59e0b' },
    { from: 'ACTIVE', to: 'LEGAL_HOLD', label: 'Admin hold', color: '#ef4444' },
    { from: 'ACTIVE', to: 'EXPIRED', label: 'Temporal check', color: '#64748b' },
    { from: 'REVIEW_REQUIRED', to: 'ACTIVE', label: 'Review confirmed', color: '#10b981' },
    { from: 'LEGAL_HOLD', to: 'ACTIVE', label: 'Admin release', color: '#10b981' },
  ];

  return (
    <div className="fade-in">
      <div className="section-title">🔀 Status Transition State Machine</div>
      <div className="card" style={{ padding: 24 }}>
        <div className="state-diagram">
          <div className="state-node state-active">
            ✅ ACTIVE<br/><span style={{fontSize:'0.65rem',fontWeight:400}}>Normal state</span>
          </div>
          <div className="state-node state-superseded" style={{ background: 'rgba(99,102,241,0.1)' }}>
            🔒 SUPERSEDED<br/><span style={{fontSize:'0.65rem',fontWeight:400}}>FINAL — no exit</span>
          </div>
          <div className="state-node state-review">
            ⚠️ REVIEW_REQUIRED<br/><span style={{fontSize:'0.65rem',fontWeight:400}}>Needs review</span>
          </div>
          <div className="state-node state-legal">
            ⚖️ LEGAL_HOLD<br/><span style={{fontSize:'0.65rem',fontWeight:400}}>Frozen</span>
          </div>
          <div className="state-node state-expired">
            ⏰ EXPIRED<br/><span style={{fontSize:'0.65rem',fontWeight:400}}>Past valid_until</span>
          </div>
        </div>

        <div style={{ marginTop: 20 }}>
          <div style={{ fontSize: '0.82rem', fontWeight: 600, marginBottom: 10 }}>Transitions:</div>
          {transitions.map((t, i) => (
            <div key={i} style={{
              display: 'flex', alignItems: 'center', gap: 8, padding: '6px 0',
              fontSize: '0.78rem', color: 'var(--text-secondary)',
            }}>
              <span style={{ color: t.color, fontWeight: 600, minWidth: 140 }}>{t.from}</span>
              <span style={{ color: t.color }}>→</span>
              <span style={{ color: t.color, fontWeight: 600, minWidth: 140 }}>{t.to}</span>
              <span style={{ color: 'var(--text-muted)' }}>{t.label}</span>
            </div>
          ))}
          <div style={{
            marginTop: 12, padding: 10, background: 'rgba(239,68,68,0.08)',
            borderRadius: 8, fontSize: '0.78rem', color: 'var(--accent-red)',
          }}>
            ⛔ SUPERSEDED → anything is <strong>BLOCKED</strong>. A superseded node cannot be reactivated.
          </div>
        </div>
      </div>
    </div>
  );
}
