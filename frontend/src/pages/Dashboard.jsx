import { useEffect, useState, useRef } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import ProfileBanner from '../components/ProfileBanner'

const STATUS_COLOR = { online: '#34d399', offline: '#f87171', never: '#64748b' }

const CAMPAIGN_BADGE = {
  active:    'bg-emerald-500/15 text-emerald-400 border-emerald-500/20',
  paused:    'bg-amber-500/15 text-amber-400 border-amber-500/20',
  completed: 'bg-blue-500/15 text-blue-400 border-blue-500/20',
  draft:     'bg-slate-500/15 text-slate-400 border-slate-500/20',
}

function AgentDot({ status, minutesAgo }) {
  const cls = status === 'online' ? 'dot-online' : status === 'offline' ? 'dot-offline' : 'dot-never'
  const tip = status === 'online'
    ? `Agent online (${minutesAgo}m ago)`
    : status === 'offline'
    ? `Agent offline — last seen ${minutesAgo}m ago`
    : 'Agent never connected'
  return <span className={`${cls} inline-block flex-shrink-0 mt-1`} title={tip} />
}

function GlobalAgentStatus({ agentStatus }) {
  const entries = Object.values(agentStatus)
  const onlineEntry = entries.find((e) => e.status === 'online')
  const offlineEntry = entries.find((e) => e.status === 'offline')

  let status, label, subLabel
  if (onlineEntry) {
    status = 'online'; label = 'Agent Running'; subLabel = `Last heartbeat ${onlineEntry.minutes_ago}m ago`
  } else if (offlineEntry) {
    status = 'offline'; label = 'Agent Offline'; subLabel = `Last seen ${offlineEntry.minutes_ago}m ago — start agent to resume`
  } else {
    status = 'never'
    label = entries.length > 0 ? 'Agent Never Connected' : 'Agent Not Started'
    subLabel = 'Run start_agent.bat to start the agent'
  }

  const borderColor = STATUS_COLOR[status]

  return (
    <div className="glass p-4 mb-6 flex items-center justify-between gap-4"
         style={{ borderLeft: `3px solid ${borderColor}` }}>
      <div className="flex items-center gap-3">
        <span className={status === 'online' ? 'dot-online' : status === 'offline' ? 'dot-offline' : 'dot-never'} />
        <div>
          <div className="text-sm font-semibold text-white">{label}</div>
          <div className="text-xs text-slate-400 mt-0.5">{subLabel}</div>
        </div>
      </div>
      {status === 'online' ? (
        <span className="text-xs font-semibold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-3 py-1 rounded-full flex-shrink-0">
          Press Ctrl+C in terminal to stop
        </span>
      ) : (
        <span className="text-xs text-slate-400 flex-shrink-0">
          Run <code className="bg-white/8 px-2 py-0.5 rounded text-slate-300">start_agent.bat</code>
        </span>
      )}
    </div>
  )
}

function StatCard({ value, label, sub }) {
  return (
    <div className="glass p-5">
      <div className="text-3xl font-bold text-white mb-1">{value}</div>
      <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">{label}</div>
      {sub && <div className="text-xs text-slate-500 mt-1">{sub}</div>}
    </div>
  )
}

export default function Dashboard() {
  const [campaigns, setCampaigns] = useState([])
  const [usageStats, setUsageStats] = useState(null)
  const [agentStatus, setAgentStatus] = useState({})
  const [loading, setLoading] = useState(true)
  const pollRef = useRef(null)

  function applyAgentStatus(data) {
    const incoming = {}
    for (const entry of (data?.campaigns || [])) incoming[entry.campaign_id] = entry
    setAgentStatus((prev) => {
      const changed =
        Object.keys(incoming).some(id => prev[id]?.status !== incoming[id].status || prev[id]?.minutes_ago !== incoming[id].minutes_ago) ||
        Object.keys(prev).some(id => !incoming[id])
      return changed ? incoming : prev
    })
  }

  useEffect(() => {
    Promise.all([api.getCampaigns(), api.getUsageStats().catch(() => null), api.getAgentStatus().catch(() => null)])
      .then(([camps, usage, agentData]) => {
        setCampaigns(camps); setUsageStats(usage)
        if (agentData) applyAgentStatus(agentData)
      })
      .catch(console.error)
      .finally(() => setLoading(false))

    pollRef.current = setInterval(() => { api.getAgentStatus().then(applyAgentStatus).catch(() => {}) }, 30000)
    return () => clearInterval(pollRef.current)
  }, [])

  const sent = campaigns.reduce((s, c) => s + (c.sent_today || 0), 0)
  const active = campaigns.filter((c) => c.status === 'active').length

  if (loading) return (
    <div className="flex items-center justify-center py-32">
      <div className="text-slate-400 text-sm animate-pulse">Loading dashboard…</div>
    </div>
  )

  const budgetPct = usageStats ? Math.min(Math.round((usageStats.total_cost / usageStats.daily_budget) * 100), 100) : null
  const budgetBarColor = budgetPct > 80 ? 'bg-red-500' : budgetPct > 50 ? 'bg-amber-500' : 'bg-emerald-500'

  return (
    <div className="space-y-6">
      <ProfileBanner />

      <div>
        <h1 className="text-2xl font-bold text-white mb-6">Dashboard</h1>
        <GlobalAgentStatus agentStatus={agentStatus} />

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <StatCard value={campaigns.length} label="Total Campaigns" />
          <StatCard value={active} label="Active Campaigns" />
          <StatCard value={sent} label="Sent Today" />
          {usageStats ? (
            <div className="glass p-5">
              <div className="text-3xl font-bold text-white mb-1">{usageStats.total_calls}</div>
              <div className="text-xs text-slate-400 font-medium uppercase tracking-wider mb-3">AI Calls Today</div>
              <div className="flex justify-between text-xs mb-1.5">
                <span className="text-slate-500">Budget</span>
                <span className={`font-semibold ${budgetPct > 80 ? 'text-red-400' : budgetPct > 50 ? 'text-amber-400' : 'text-emerald-400'}`}>
                  ${usageStats.total_cost.toFixed(4)} / ${usageStats.daily_budget}
                </span>
              </div>
              <div className="h-1.5 bg-white/10 rounded-full overflow-hidden">
                <div className={`h-full ${budgetBarColor} rounded-full transition-all duration-500`} style={{ width: `${budgetPct}%` }} />
              </div>
            </div>
          ) : <StatCard value="—" label="AI Budget" />}
        </div>

        {/* Campaigns list */}
        <div className="glass overflow-hidden">
          <div className="px-6 py-4 border-b border-white/8 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">All Campaigns</h2>
            <Link to="/campaigns" className="text-xs text-blue-400 hover:text-blue-300 no-underline transition-colors">
              Manage →
            </Link>
          </div>

          {campaigns.length === 0 ? (
            <div className="px-6 py-12 text-center text-slate-500 text-sm">
              No campaigns yet. <Link to="/campaigns" className="text-blue-400 no-underline hover:text-blue-300">Create one →</Link>
            </div>
          ) : (
            <div className="divide-y divide-white/5">
              {campaigns.map((c) => (
                <div key={c.id} className="px-6 py-4 flex items-center justify-between gap-4 hover:bg-white/3 transition-colors">
                  <div className="flex items-start gap-3 min-w-0">
                    <AgentDot status={agentStatus[c.id]?.status ?? 'never'} minutesAgo={agentStatus[c.id]?.minutes_ago} />
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-white truncate">{c.name}</div>
                      <div className="text-xs text-slate-500 truncate mt-0.5">{c.keywords}</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-3 flex-shrink-0">
                    <span className="text-xs text-slate-500">{c.sent_today}/{c.daily_limit} sent</span>
                    <span className={`badge border ${CAMPAIGN_BADGE[c.status] ?? CAMPAIGN_BADGE.draft}`}>{c.status}</span>
                    <Link to={`/campaigns/${c.id}/leads`}
                          className="text-xs text-blue-400 hover:text-blue-300 no-underline transition-colors font-medium">
                      Manage
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
