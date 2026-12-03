const API_BASE = import.meta.env.VITE_API_URL || '';

function authHeaders(extra = {}) {
  const token = localStorage.getItem('aasra_token');
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers: authHeaders(options.headers) });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || 'Something went wrong. Please try again.');
  return body;
}

export const api = {
  register: (data) => request('/api/auth/register', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
  login: async (data) => {
    const result = await request('/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    localStorage.setItem('aasra_token', result.access_token);
    return result;
  },
  me: () => request('/api/auth/me'),
  cases: () => request('/api/cases'),
  createCase: (data) => request('/api/cases', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
  dashboard: (caseId) => request(`/api/cases/${caseId}/dashboard`),
  assets: (caseId) => request(`/api/cases/${caseId}/assets`),
  tasks: (caseId) => request(`/api/cases/${caseId}/tasks`),
  claims: (caseId) => request(`/api/cases/${caseId}/claims`),
  documents: (caseId) => request(`/api/cases/${caseId}/documents`),
  uploadDocument: (caseId, formData) => request(`/api/cases/${caseId}/documents`, { method: 'POST', body: formData }),
  analyze: (caseId) => request(`/api/cases/${caseId}/analyze`, { method: 'POST' }),
  updateTask: (taskId, data) => request(`/api/tasks/${taskId}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
  updateAsset: (assetId, data) => request(`/api/assets/${assetId}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
  createClaim: (assetId, data) => request(`/api/assets/${assetId}/claims`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
  updateClaim: (claimId, data) => request(`/api/claims/${claimId}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
};
