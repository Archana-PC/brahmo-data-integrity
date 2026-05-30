const API_BASE = 'http://localhost:8001/api';

export const api = {
  // Health
  health: () => fetch(`${API_BASE}/health`).then(r => r.json()),

  // Users
  getUsers: () => fetch(`${API_BASE}/users`).then(r => r.json()),

  // Nodes
  getNodes: () => fetch(`${API_BASE}/nodes`).then(r => r.json()),
  getNode: (id, actorId) => fetch(`${API_BASE}/nodes/${id}?actor_id=${actorId || ''}`).then(r => r.json()),

  // REVOKE Verification
  verifyRevoke: () => fetch(`${API_BASE}/revoke/verify`, { method: 'POST' }).then(r => r.json()),

  // Supersede
  supersede: (data) => fetch(`${API_BASE}/supersede`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).then(r => r.ok ? r.json() : r.json().then(e => { throw new Error(e.detail) })),

  // Status change
  changeStatus: (data) => fetch(`${API_BASE}/status/change`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).then(r => r.ok ? r.json() : r.json().then(e => { throw new Error(e.detail) })),

  // State machine
  getStateMachine: () => fetch(`${API_BASE}/status/machine`).then(r => r.json()),

  // Legal Hold
  placeHold: (data) => fetch(`${API_BASE}/legal-hold/place`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).then(r => r.ok ? r.json() : r.json().then(e => { throw new Error(e.detail) })),

  releaseHold: (data) => fetch(`${API_BASE}/legal-hold/release`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).then(r => r.ok ? r.json() : r.json().then(e => { throw new Error(e.detail) })),

  // Audit
  getAudit: (nodeId, limit = 50) => {
    let url = `${API_BASE}/audit?limit=${limit}`;
    if (nodeId) url += `&node_id=${nodeId}`;
    return fetch(url).then(r => r.json());
  },

  pointInTime: (data) => fetch(`${API_BASE}/audit/point-in-time`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).then(r => r.json()),

  nodeHistory: (nodeId) => fetch(`${API_BASE}/audit/node/${nodeId}/history`).then(r => r.json()),

  // Compliance Export
  complianceExport: (data) => fetch(`${API_BASE}/compliance/export`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }).then(r => r.text()),

  // Edges
  getEdges: () => fetch(`${API_BASE}/edges`).then(r => r.json()),
};
