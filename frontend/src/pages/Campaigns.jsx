import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import ProfileBanner from '../components/ProfileBanner'

const BADGE = {
  active:    'bg-emerald-500/15 text-emerald-400 border-emerald-500/20',
  paused:    'bg-amber-500/15 text-amber-400 border-amber-500/20',
  completed: 'bg-blue-500/15 text-blue-400 border-blue-500/20',
  draft:     'bg-slate-500/15 text-slate-400 border-slate-500/20',
}

function CampaignForm({ onCreated }) {
  const [form, setForm] = useState({ name: '', keywords: '', location: '', industry: '', experience_level: '', daily_limit: 25 })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  async function submit(e) {
    e.preventDefault()
    if (!form.name || !form.keywords) { setError('Name and keywords are required'); return }
    setLoading(true); setError('')
    try {
      const campaign = await api.createCampaign({ ...form, daily_limit: Number(form.daily_limit) })
      onCreated(campaign)
      setForm({ name: '', keywords: '', location: '', industry: '', experience_level: '', daily_limit: 25 })
    } catch (e) { setError(e.message) }
    setLoading(false)
  }

  return (
    <div className="glass p-6 mb-6">
      <h2 className="section-title">New Campaign</h2>
      {error && <div className="mb-4 px-4 py-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm">{error}</div>}
      <form onSubmit={submit}>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          <div className="md:col-span-2">
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Campaign Name *</label>
            <input className="input" value={form.name} onChange={set('name')} placeholder="e.g. SaaS Founders Q2" />
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Keywords *</label>
            <input className="input" value={form.keywords} onChange={set('keywords')} placeholder="e.g. SaaS founder, startup CEO" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Location</label>
            <input className="input" value={form.location} onChange={set('location')} placeholder="e.g. San Francisco" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Industry</label>
            <input className="input" value={form.industry} onChange={set('industry')} placeholder="e.g. Software, FinTech" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Experience Level</label>
            <input className="input" value={form.experience_level} onChange={set('experience_level')} placeholder="e.g. Senior, C-suite" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Daily Limit</label>
            <input className="input" type="number" min={1} max={25} value={form.daily_limit} onChange={set('daily_limit')} />
          </div>
        </div>
        <button className="btn-primary" type="submit" disabled={loading}>
          {loading ? 'Creating…' : '+ Create Campaign'}
        </button>
      </form>
    </div>
  )
}

function CampaignCard({ campaign, onUpdate }) {
  const [loading, setLoading] = useState('')

  async function act(action) {
    setLoading(action)
    try {
      let updated
      if (action === 'generate') updated = await api.generateQuery(campaign.id)
      else if (action === 'scrape') { const r = await api.startScrape(campaign.id); alert(r.message); return }
      else if (action === 'activate') updated = await api.activateCampaign(campaign.id)
      else if (action === 'pause') updated = await api.pauseCampaign(campaign.id)
      else if (action === 'resume') updated = await api.resumeCampaign(campaign.id)
      else if (action === 'delete') { await api.deleteCampaign(campaign.id); onUpdate(null); return }
      if (updated) onUpdate(updated)
    } catch (e) { alert(e.message) }
    setLoading('')
  }

  const pct = Math.min(Math.round((campaign.sent_today / campaign.daily_limit) * 100), 100)

  return (
    <div className="glass p-5 hover:border-white/20 transition-all duration-200">
      {/* Header row */}
      <div className="flex items-start justify-between gap-4 mb-4">
        <div className="min-w-0">
          <div className="flex items-center gap-2.5 mb-1">
            <span className="text-base font-bold text-white">{campaign.name}</span>
            <span className={`badge border ${BADGE[campaign.status] ?? BADGE.draft}`}>{campaign.status}</span>
          </div>
          <div className="text-xs text-slate-400">
            {campaign.keywords}
            {campaign.location && <span> · {campaign.location}</span>}
            {campaign.industry && <span> · {campaign.industry}</span>}
          </div>
        </div>
        {/* Action buttons */}
        <div className="flex flex-wrap gap-1.5 flex-shrink-0">
          {!campaign.boolean_query && (
            <button className="btn-sm bg-blue-500/15 text-blue-400 border border-blue-500/20 hover:bg-blue-500/25"
                    onClick={() => act('generate')} disabled={!!loading}>
              {loading === 'generate' ? '…' : 'Generate Query'}
            </button>
          )}
          {campaign.search_url && (
            <button className="btn-sm bg-violet-500/15 text-violet-400 border border-violet-500/20 hover:bg-violet-500/25"
                    onClick={() => act('scrape')} disabled={!!loading}
                    title="Agent automatically opens LinkedIn and collects profiles">
              {loading === 'scrape' ? '…' : 'Auto-Scrape'}
            </button>
          )}
          <Link to={`/campaigns/${campaign.id}/leads`}
                className="btn-sm bg-cyan-500/15 text-cyan-400 border border-cyan-500/20 hover:bg-cyan-500/25 no-underline">
            Leads
          </Link>
          {campaign.status === 'draft' && (
            <button className="btn-sm bg-emerald-500/15 text-emerald-400 border border-emerald-500/20 hover:bg-emerald-500/25"
                    onClick={() => act('activate')} disabled={!!loading}>
              {loading === 'activate' ? '…' : 'Activate'}
            </button>
          )}
          {campaign.status === 'active' && (
            <button className="btn-sm bg-amber-500/15 text-amber-400 border border-amber-500/20 hover:bg-amber-500/25"
                    onClick={() => act('pause')} disabled={!!loading}>
              {loading === 'pause' ? '…' : 'Pause'}
            </button>
          )}
          {campaign.status === 'paused' && (
            <button className="btn-sm bg-emerald-500/15 text-emerald-400 border border-emerald-500/20 hover:bg-emerald-500/25"
                    onClick={() => act('resume')} disabled={!!loading}>
              {loading === 'resume' ? '…' : 'Resume'}
            </button>
          )}
          <button className="btn-sm bg-red-500/10 text-red-400 border border-red-500/15 hover:bg-red-500/20"
                  onClick={() => { if (confirm('Delete this campaign?')) act('delete') }} disabled={!!loading}>
            Delete
          </button>
        </div>
      </div>

      {/* Progress bar */}
      <div className="mb-4">
        <div className="flex justify-between text-xs text-slate-500 mb-1.5">
          <span>Sent today</span>
          <span className="text-slate-300 font-medium">{campaign.sent_today} / {campaign.daily_limit}</span>
        </div>
        <div className="h-1 bg-white/8 rounded-full overflow-hidden">
          <div className="h-full bg-gradient-to-r from-blue-500 to-cyan-400 rounded-full transition-all duration-500"
               style={{ width: `${pct}%` }} />
        </div>
      </div>

      {/* Boolean query */}
      {campaign.boolean_query && (
        <div className="border-t border-white/8 pt-4">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Boolean Query</div>
          <div className="bg-white/5 rounded-lg px-3 py-2 text-xs font-mono text-slate-300 break-all mb-3">
            {campaign.boolean_query}
          </div>
          {campaign.search_tips && (
            <div className="text-xs text-blue-300 bg-blue-500/10 border border-blue-500/15 rounded-lg px-3 py-2 mb-3">
              💡 {campaign.search_tips}
            </div>
          )}
          <div className="flex gap-2 flex-wrap">
            {campaign.search_url && (
              <a href={campaign.search_url} target="_blank" rel="noopener noreferrer"
                 className="btn-sm bg-blue-500/15 text-blue-400 border border-blue-500/20 hover:bg-blue-500/25 no-underline">
                Open Search ↗
              </a>
            )}
            {campaign.broad_url && campaign.broad_url !== campaign.search_url && (
              <a href={campaign.broad_url} target="_blank" rel="noopener noreferrer"
                 className="btn-sm bg-white/5 text-slate-400 border border-white/10 hover:bg-white/10 no-underline">
                Broad Search ↗
              </a>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default function Campaigns() {
  const [campaigns, setCampaigns] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.getCampaigns().then(setCampaigns).catch(console.error).finally(() => setLoading(false))
  }, [])

  function handleCreated(c) { setCampaigns((prev) => [c, ...prev]) }
  function handleUpdate(id, updated) {
    if (!updated) { setCampaigns((prev) => prev.filter((c) => c.id !== id)); return }
    setCampaigns((prev) => prev.map((c) => (c.id === id ? updated : c)))
  }

  if (loading) return (
    <div className="flex items-center justify-center py-32">
      <div className="text-slate-400 text-sm animate-pulse">Loading campaigns…</div>
    </div>
  )

  return (
    <div>
      <ProfileBanner />
      <h1 className="text-2xl font-bold text-white mb-6">Campaigns</h1>
      <CampaignForm onCreated={handleCreated} />
      <div>
        <div className="text-sm font-semibold text-slate-400 mb-4">Your Campaigns ({campaigns.length})</div>
        {campaigns.length === 0 && (
          <div className="glass p-12 text-center text-slate-500 text-sm">No campaigns yet. Create one above.</div>
        )}
        <div className="space-y-4">
          {campaigns.map((c) => (
            <CampaignCard key={c.id} campaign={c} onUpdate={(updated) => handleUpdate(c.id, updated)} />
          ))}
        </div>
      </div>
    </div>
  )
}
