import { useState, useEffect, useCallback } from 'react';
import { api } from './api';
import NodeList from './components/NodeList';
import SupersedeDialog from './components/SupersedeDialog';
import RevokeVerifier from './components/RevokeVerifier';
import AuditTimeline from './components/AuditTimeline';
import PointInTimeQuery from './components/PointInTimeQuery';
import ComplianceExport from './components/ComplianceExport';
import StateMachineDiagram from './components/StateMachineDiagram';

const TABS = [
  { id: 'nodes', label: '📋 Nodes', icon: '📋' },
  { id: 'revoke', label: '🔒 REVOKE Verify', icon: '🔒' },
  { id: 'audit', label: '📜 Audit Trail', icon: '📜' },
  { id: 'pit', label: '🕐 Point-in-Time', icon: '🕐' },
  { id: 'export', label: '📊 Compliance', icon: '📊' },
  { id: 'machine', label: '🔀 State Machine', icon: '🔀' },
];

const DEMO_USERS = [
  { id: 'U-MEERA', name: 'Dr. Meera (HOD Medicine)', role: 'HOD', department: 'medicine' },
  { id: 'U-VIKRAM', name: 'Dr. Vikram (HOD Ortho)', role: 'HOD', department: 'ortho' },
  { id: 'U-PRIYA', name: 'Nurse Priya', role: 'VIEWER', department: 'ortho' },
  { id: 'U-ANANYA', name: 'Dr. Ananya (Junior)', role: 'EDITOR', department: 'medicine' },
  { id: 'U-SURESH', name: 'Admin Suresh', role: 'ADMIN', department: 'admin' },
];

export default function App() {
  const [tab, setTab] = useState('nodes');
  const [user, setUser] = useState(DEMO_USERS[0]);
  const [nodes, setNodes] = useState([]);
  const [audit, setAudit] = useState([]);
  const [supersedeNode, setSupersedeNode] = useState(null);
  const [alert, setAlert] = useState(null);
  const [connected, setConnected] = useState(null);

  const showAlert = (msg, type = 'info') => {
    setAlert({ msg, type });
    setTimeout(() => setAlert(null), 5000);
  };

  const loadNodes = useCallback(async () => {
    try {
      const data = await api.getNodes();
      setNodes(data);
      setConnected(true);
    } catch {
      setConnected(false);
    }
  }, []);

  const loadAudit = useCallback(async () => {
    try {
      const data = await api.getAudit();
      setAudit(data);
    } catch { /* ignore */ }
  }, []);

  useEffect(() => { loadNodes(); loadAudit(); }, [loadNodes, loadAudit]);

  const handleSupersede = async (data) => {
    try {
      const result = await api.supersede({ ...data, actor_id: user.id });
      showAlert(`✅ Superseded: ${data.old_node_id} → ${result.new_node?.id}`, 'success');
      setSupersedeNode(null);
      await loadNodes();
      await loadAudit();
    } catch (e) {
      showAlert(`❌ ${e.message}`, 'error');
    }
  };

  const handleLegalHold = async (node) => {
    const reason = prompt('Legal hold reason:', 'Medico-legal case: Rajan vs Supra');
    if (!reason) return;
    try {
      await api.placeHold({ node_ids: [node.id], actor_id: user.id, reason });
      showAlert(`⚖️ Legal hold placed on ${node.id}`, 'success');
      await loadNodes();
      await loadAudit();
    } catch (e) {
      showAlert(`❌ ${e.message}`, 'error');
    }
  };

  const handleReleaseHold = async (node) => {
    const reason = prompt('Release reason:', 'Legal case resolved');
    if (!reason) return;
    try {
      await api.releaseHold({ node_ids: [node.id], actor_id: user.id, reason });
      showAlert(`🔓 Legal hold released on ${node.id}`, 'success');
      await loadNodes();
      await loadAudit();
    } catch (e) {
      showAlert(`❌ ${e.message}`, 'error');
    }
  };

  return (
    <div className="app-container">
      <header className="app-header">
        <div>
          <h1>BRAHMO Data Integrity</h1>
          <div className="subtitle">Append-Only Architecture • Database-Level Immutability • Zero LLM</div>
        </div>
        <div className="user-selector">
          <label>User:</label>
          <select value={user.id} onChange={e => setUser(DEMO_USERS.find(u => u.id === e.target.value))}>
            {DEMO_USERS.map(u => (
              <option key={u.id} value={u.id}>{u.name} ({u.role})</option>
            ))}
          </select>
          <span style={{
            padding: '3px 8px', borderRadius: 12, fontSize: '0.68rem', fontWeight: 600,
            background: connected ? 'rgba(16,185,129,0.15)' : connected === false ? 'rgba(239,68,68,0.15)' : 'rgba(245,158,11,0.15)',
            color: connected ? '#10b981' : connected === false ? '#ef4444' : '#f59e0b',
          }}>
            {connected ? '● Connected' : connected === false ? '● Disconnected' : '● Checking...'}
          </span>
        </div>
      </header>

      {alert && <div className={`alert alert-${alert.type}`}>{alert.msg}</div>}

      <nav className="tab-nav">
        {TABS.map(t => (
          <button key={t.id} className={`tab-btn ${tab === t.id ? 'active' : ''}`}
            onClick={() => { setTab(t.id); if (t.id === 'audit') loadAudit(); }}>
            {t.label}
          </button>
        ))}
      </nav>

      {tab === 'nodes' && (
        <NodeList nodes={nodes} currentUser={user}
          onSupersede={n => setSupersedeNode(n)}
          onLegalHold={handleLegalHold}
          onReleaseHold={handleReleaseHold} />
      )}
      {tab === 'revoke' && <RevokeVerifier onRunTests={() => api.verifyRevoke()} />}
      {tab === 'audit' && <AuditTimeline entries={audit} />}
      {tab === 'pit' && <PointInTimeQuery nodes={nodes} onQuery={d => api.pointInTime(d)} />}
      {tab === 'export' && <ComplianceExport onExport={d => api.complianceExport(d)} />}
      {tab === 'machine' && <StateMachineDiagram />}

      {supersedeNode && (
        <SupersedeDialog node={supersedeNode}
          onClose={() => setSupersedeNode(null)}
          onConfirm={handleSupersede} />
      )}
    </div>
  );
}
