import { useState } from 'react';

export default function ComplianceExport({ onExport }) {
  const [startDate, setStartDate] = useState('2024-01-01');
  const [endDate, setEndDate] = useState('2026-12-31');
  const [loading, setLoading] = useState(false);

  const handleExport = async () => {
    setLoading(true);
    try {
      const csv = await onExport({
        start_date: startDate + 'T00:00:00Z',
        end_date: endDate + 'T23:59:59Z',
      });
      const blob = new Blob([csv], { type: 'text/csv' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `brahmo_compliance_${startDate}_${endDate}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fade-in">
      <div className="section-title">📊 Compliance Export</div>
      <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 16 }}>
        Anonymized CSV export — actor IDs replaced with pseudonyms, PHI content truncated.
        Full content viewable in-app only.
      </p>
      <div className="grid-2">
        <div className="form-group">
          <label>Start Date</label>
          <input type="date" value={startDate} onChange={e => setStartDate(e.target.value)} />
        </div>
        <div className="form-group">
          <label>End Date</label>
          <input type="date" value={endDate} onChange={e => setEndDate(e.target.value)} />
        </div>
      </div>
      <button className="btn btn-primary" onClick={handleExport} disabled={loading}>
        {loading ? '⏳ Generating...' : '📥 Download Anonymized CSV'}
      </button>
    </div>
  );
}
