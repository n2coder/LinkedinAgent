const BASE = '/api'

function getToken() {
  try {
    const profile = JSON.parse(localStorage.getItem('li_agent_profile') || '{}')
    return profile.access_token || null
  } catch {
    return null
  }
}

function authHeaders() {
  const token = getToken()
  return token ? { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' } : { 'Content-Type': 'application/json' }
}

async function req(method, path, body, opts = {}) {
  const headers = opts.headers || authHeaders()
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    // If unauthorized, clear profile and redirect to login
    if (res.status === 401) {
      localStorage.removeItem('li_agent_profile')
      window.location.href = '/login'
      throw new Error('Session expired — please log in again')
    }
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

export const api = {
  // Auth
  register: (data) => req('POST', '/auth/register', data),
  login: (data) => req('POST', '/auth/login', data),
  getMe: () => req('GET', '/auth/me'),

  // Campaigns
  getCampaigns: () => req('GET', '/campaigns/'),
  getCampaign: (id) => req('GET', `/campaigns/${id}`),
  createCampaign: (data) => req('POST', '/campaigns/', data),
  updateCampaign: (id, data) => req('PATCH', `/campaigns/${id}`, data),
  deleteCampaign: (id) => req('DELETE', `/campaigns/${id}`),
  generateQuery: (id) => req('POST', `/campaigns/${id}/generate-query`),
  activateCampaign: (id) => req('POST', `/campaigns/${id}/activate`),
  pauseCampaign: (id) => req('POST', `/campaigns/${id}/pause`),
  resumeCampaign: (id) => req('POST', `/campaigns/${id}/resume`),

  // Leads
  getLeads: (campaignId) => req('GET', `/leads/campaign/${campaignId}`),
  createLeadsBulk: (data) => req('POST', '/leads/bulk', data),
  approveBatch: (data) => req('POST', '/leads/approve-batch', data),
  generateMessage: (leadId) => req('POST', `/leads/${leadId}/generate-message`),
  generateMessagesBulk: (campaignId) =>
    req('POST', `/leads/campaign/${campaignId}/generate-messages-bulk`),
  updateLead: (id, data) => req('PATCH', `/leads/${id}`, data),

  startScrape: (id) => req('POST', `/campaigns/${id}/start-scrape`),

  // Usage
  getUsageStats: () => req('GET', '/usage/stats'),

  // Stats
  getCampaignStats: (id) => req('GET', `/tasks/campaign/${id}/stats`),

  // Agent status
  getAgentStatus: () => req('GET', '/agent/campaign-status'),

  // CSV export — returns blob, triggers download
  exportLeads: async (campaignId) => {
    const token = getToken()
    const headers = token ? { Authorization: `Bearer ${token}` } : {}
    const res = await fetch(`${BASE}/leads/campaign/${campaignId}/export`, { headers })
    if (!res.ok) throw new Error('Export failed')
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `leads-campaign-${campaignId}.csv`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  },
}
