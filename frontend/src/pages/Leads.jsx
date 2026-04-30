import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api } from '../api/client'

const STATUS_BADGE = {
  sent:     'bg-blue-500/15 text-blue-400 border-blue-500/20',
  accepted: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20',
  approved: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20',
  failed:   'bg-red-500/15 text-red-400 border-red-500/20',
  skipped:  'bg-slate-500/15 text-slate-400 border-slate-500/20',
  pending:  'bg-amber-500/15 text-amber-400 border-amber-500/20',
}

function AddLeadForm({ campaignId, onAdded }) {
  const [profileUrl, setProfileUrl] = useState('')
  const [name, setName] = useState('')
  const [headline, setHeadline] = useState('')
  const [bulk, setBulk] = useState('')
  const [loading, setLoading] = useState(false)

  async function addSingle(e) {
    e.preventDefault()
    if (!profileUrl) return
    setLoading(true)
    try {
      const leads = await api.createLeadsBulk({ campaign_id: campaignId, leads: [{ campaign_id: campaignId, profile_url: profileUrl, name, headline }] })
      onAdded(leads); setProfileUrl(''); setName(''); setHeadline('')
    } catch (e) { alert(e.message) }
    setLoading(false)
  }

  async function addBulk(e) {
    e.preventDefault()
    const lines = bulk.split('\n').map(l => l.trim()).filter(Boolean)
    if (!lines.length) return
    setLoading(true)
    try {
      const leads = await api.createLeadsBulk({ campaign_id: campaignId, leads: lines.map(url => ({ campaign_id: campaignId, profile_url: url })) })
      onAdded(leads); setBulk('')
    } catch (e) { alert(e.message) }
    setLoading(false)
  }

  return (
    <div className="glass p-5 mb-5">
      <h2 className="section-title">Add Leads</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <form onSubmit={addSingle} className="space-y-3">
          <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Single Lead</div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">LinkedIn URL *</label>
            <input className="input" value={profileUrl} onChange={e => setProfileUrl(e.target.value)} placeholder="https://linkedin.com/in/..." />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Name</label>
            <input className="input" value={name} onChange={e => setName(e.target.value)} placeholder="John Doe" />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Headline</label>
            <input className="input" value={headline} onChange={e => setHeadline(e.target.value)} placeholder="CEO at Startup" />
          </div>
          <button className="btn-primary" type="submit" disabled={loading}>Add Lead</button>
        </form>
        <form onSubmit={addBulk} className="space-y-3">
          <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Bulk Import</div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">One URL per line</label>
            <textarea className="textarea" style={{ minHeight: 140 }} value={bulk} onChange={e => setBulk(e.target.value)}
                      placeholder={"https://linkedin.com/in/person1\nhttps://linkedin.com/in/person2\n..."} />
          </div>
          <button className="btn-sm bg-violet-500/15 text-violet-400 border border-violet-500/20 hover:bg-violet-500/25 py-2 px-4"
                  type="submit" disabled={loading}>
            {loading ? 'Importing…' : `Import ${bulk.split('\n').filter(Boolean).length} URLs`}
          </button>
        </form>
      </div>
    </div>
  )
}

function ApprovalPanel({ leads, campaignId, onApproved }) {
  const pending = leads.filter(l => l.status === 'pending')
  const [selected, setSelected] = useState([])
  const [loading, setLoading] = useState('')

  function toggleAll() { setSelected(selected.length === pending.length ? [] : pending.map(l => l.id)) }

  async function generateMessages() {
    setLoading('gen')
    try { const r = await api.generateMessagesBulk(campaignId); alert(`Generated ${r.generated} messages`); onApproved() }
    catch (e) { alert(e.message) }
    setLoading('')
  }

  async function approveBatch() {
    if (!selected.length) { alert('Select leads first'); return }
    if (selected.length > 25) { alert('Max 25 per batch (LinkedIn daily limit)'); return }
    setLoading('approve')
    try { const r = await api.approveBatch({ campaign_id: campaignId, lead_ids: selected }); alert(r.message); setSelected([]); onApproved() }
    catch (e) { alert(e.message) }
    setLoading('')
  }

  if (!pending.length) return null

  return (
    <div className="glass p-5 mb-5 border-amber-500/20" style={{ borderColor: 'rgba(245,158,11,0.2)' }}>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-sm font-bold text-white">Approve Batch <span className="text-amber-400 ml-1">({pending.length} pending)</span></h2>
        <div className="flex gap-2">
          <button className="btn-sm bg-violet-500/15 text-violet-400 border border-violet-500/20 hover:bg-violet-500/25 py-1.5 px-3"
                  onClick={generateMessages} disabled={!!loading}>
            {loading === 'gen' ? '…' : '✦ AI Generate Messages'}
          </button>
          <button className="btn-sm bg-emerald-500/15 text-emerald-400 border border-emerald-500/20 hover:bg-emerald-500/25 py-1.5 px-3"
                  onClick={approveBatch} disabled={!!loading}>
            {loading === 'approve' ? '…' : `Approve ${selected.length || ''} Selected`}
          </button>
        </div>
      </div>
      <p className="text-xs text-slate-500 mb-4">Select up to 25 leads. Agent executes in chunks of 3–5 with human-simulated pauses.</p>
      <div className="overflow-x-auto">
        <table className="tbl">
          <thead>
            <tr>
              <th style={{ width: 40 }}>
                <input type="checkbox" checked={selected.length === pending.length && pending.length > 0}
                       onChange={toggleAll} className="accent-blue-500" />
              </th>
              <th>Name / Profile</th>
              <th>Headline</th>
              <th>Message Preview</th>
            </tr>
          </thead>
          <tbody>
            {pending.map(lead => (
              <tr key={lead.id}>
                <td>
                  <input type="checkbox" checked={selected.includes(lead.id)} className="accent-blue-500"
                         onChange={() => setSelected(prev => prev.includes(lead.id) ? prev.filter(id => id !== lead.id) : [...prev, lead.id])} />
                </td>
                <td>
                  <a href={lead.profile_url} target="_blank" rel="noopener noreferrer"
                     className="text-blue-400 font-semibold hover:text-blue-300 no-underline text-xs">
                    {lead.name || 'Unknown'}
                  </a>
                </td>
                <td><span className="text-slate-400 text-xs">{lead.headline || '—'}</span></td>
                <td>
                  <span className={`text-xs ${lead.connection_message ? 'text-slate-300' : 'text-slate-600'}`}>
                    {lead.connection_message ? lead.connection_message.slice(0, 80) + '…' : 'No message'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default function Leads() {
  const { id } = useParams()
  const campaignId = parseInt(id)
  const [campaign, setCampaign] = useState(null)
  const [leads, setLeads] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  async function load() {
    try {
      const [c, l, st] = await Promise.all([api.getCampaign(campaignId), api.getLeads(campaignId), api.getCampaignStats(campaignId)])
      setCampaign(c); setLeads(l); setStats(st)
    } catch (e) { console.error(e) }
    setLoading(false)
  }

  useEffect(() => { load() }, [campaignId])
  function handleAdded(newLeads) { setLeads(prev => [...newLeads, ...prev]) }

  const counts = leads.reduce((acc, l) => ({ ...acc, [l.status]: (acc[l.status] || 0) + 1 }), {})

  if (loading) return (
    <div className="flex items-center justify-center py-32">
      <div className="text-slate-400 text-sm animate-pulse">Loading leads…</div>
    </div>
  )

  return (
    <div>
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <Link to="/campaigns" className="text-slate-400 hover:text-white text-sm no-underline transition-colors">← Campaigns</Link>
        <span className="text-slate-600">/</span>
        <h1 className="text-xl font-bold text-white">{campaign?.name}</h1>
        {campaign && (
          <span className={`badge border text-xs ${STATUS_BADGE[campaign.status] ?? ''}`}>{campaign.status}</span>
        )}
      </div>

      {/* Stats pills */}
      <div className="flex flex-wrap gap-2 mb-6">
        {Object.entries(counts).map(([status, count]) => (
          <span key={status} className={`badge border ${STATUS_BADGE[status] ?? 'bg-slate-500/15 text-slate-400 border-slate-500/20'}`}>
            {status}: {count}
          </span>
        ))}
        {stats && (
          <span className="badge border bg-white/5 text-slate-400 border-white/10">
            {stats.sent_today}/{stats.daily_limit} sent today
          </span>
        )}
      </div>

      <AddLeadForm campaignId={campaignId} onAdded={handleAdded} />
      <ApprovalPanel leads={leads} campaignId={campaignId} onApproved={load} />

      {/* All leads table */}
      <div className="glass overflow-hidden mb-5">
        <div className="px-5 py-4 border-b border-white/8 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">All Leads <span className="text-slate-500 font-normal ml-1">({leads.length})</span></h2>
          {leads.length > 0 && (
            <button className="btn-ghost text-xs py-1.5"
                    onClick={() => api.exportLeads(campaignId).catch(e => alert(e.message))}>
              ↓ Export CSV
            </button>
          )}
        </div>

        {leads.length === 0 ? (
          <div className="px-5 py-12 text-center text-slate-500 text-sm">No leads yet. Add some above.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="tbl">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Headline</th>
                  <th>Status</th>
                  <th>Sent At</th>
                  <th>Message Preview</th>
                </tr>
              </thead>
              <tbody>
                {leads.map(lead => (
                  <tr key={lead.id}>
                    <td>
                      <a href={lead.profile_url} target="_blank" rel="noopener noreferrer"
                         className="text-blue-400 font-semibold hover:text-blue-300 no-underline text-xs">
                        {lead.name || 'Unknown'}
                      </a>
                    </td>
                    <td><span className="text-slate-400">{lead.headline || '—'}</span></td>
                    <td><span className={`badge border ${STATUS_BADGE[lead.status] ?? ''}`}>{lead.status}</span></td>
                    <td className="text-slate-500">{lead.sent_at ? new Date(lead.sent_at).toLocaleString() : '—'}</td>
                    <td>
                      <span className={`text-xs ${lead.connection_message ? 'text-slate-300' : 'text-slate-600'}`}>
                        {lead.connection_message ? lead.connection_message.slice(0, 60) + '…' : '—'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Activity log */}
      {stats?.recent_logs?.length > 0 && (
        <div className="glass p-5">
          <h2 className="section-title">Recent Activity</h2>
          <div className="space-y-1">
            {stats.recent_logs.map((log, i) => (
              <div key={i} className="flex items-center gap-3 py-2 border-b border-white/5 last:border-b-0">
                <span className="text-xs font-semibold text-slate-300">{log.action}</span>
                <span className="text-xs text-slate-600">{new Date(log.timestamp).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
