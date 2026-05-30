import { useState } from 'react';

export default function SupersedeDialog({ node, onClose, onConfirm }) {
  const [title, setTitle] = useState(node.title.replace('— SUPERSEDED', '').trim());
  const [content, setContent] = useState(node.content);
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    if (!content.trim() || !reason.trim()) return;
    setLoading(true);
    try {
      await onConfirm({
        old_node_id: node.id,
        new_title: title,
        new_content: content,
        reason,
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <h2>🔄 Supersede Node</h2>
        <div className="alert alert-info">
          This will <strong>INSERT</strong> a new node and mark <strong>{node.id}</strong> as SUPERSEDED.
          The old content is preserved byte-for-byte in the audit trail. Nothing is deleted.
        </div>

        <div style={{ background: 'rgba(0,0,0,0.2)', padding: 12, borderRadius: 8, marginBottom: 16 }}>
          <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginBottom: 4 }}>OLD NODE (will be preserved)</div>
          <div style={{ fontSize: '0.8rem', color: 'var(--status-superseded)' }}>{node.id}: {node.title}</div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: 4, maxHeight: 60, overflow: 'hidden' }}>
            {node.content}
          </div>
        </div>

        <div className="form-group">
          <label>New Node Title</label>
          <input value={title} onChange={e => setTitle(e.target.value)} />
        </div>
        <div className="form-group">
          <label>New Content (FULL replacement — not a diff)</label>
          <textarea rows={5} value={content} onChange={e => setContent(e.target.value)} />
        </div>
        <div className="form-group">
          <label>Reason for Superseding</label>
          <input value={reason} onChange={e => setReason(e.target.value)}
            placeholder="e.g., Updated lactate window based on SCCM 2025 guidelines" />
        </div>

        <div className="modal-actions">
          <button className="btn btn-outline" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={handleSubmit} disabled={loading || !content.trim() || !reason.trim()}>
            {loading ? '⏳ Processing...' : '🔄 Confirm Supersede'}
          </button>
        </div>
      </div>
    </div>
  );
}
