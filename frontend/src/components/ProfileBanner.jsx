import { useProfile } from '../context/ProfileContext'

export default function ProfileBanner() {
  const { profile } = useProfile()
  if (!profile) return null

  const initials = profile.name.trim().split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2)

  return (
    <div className="glass-sm flex items-center justify-between gap-4 px-5 py-4 mb-6">
      <div className="flex items-center gap-4 min-w-0">
        <div className="relative flex-shrink-0">
          <div className="w-14 h-14 rounded-full bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center overflow-hidden border-2 border-white/20">
            {profile.photoUrl
              ? <img src={profile.photoUrl} alt={profile.name} className="w-full h-full object-cover"
                  onError={e => { e.target.style.display = 'none'; e.target.nextSibling.style.display = 'flex' }} />
              : null}
            <span className="text-white font-bold text-lg" style={{ display: profile.photoUrl ? 'none' : 'flex' }}>{initials}</span>
          </div>
          <span className="absolute bottom-0.5 right-0.5 w-3 h-3 rounded-full bg-emerald-400 border-2 border-surface-900 block" />
        </div>

        <div className="min-w-0">
          <div className="flex items-center gap-2 mb-0.5">
            <span className="text-base font-bold text-white">{profile.name}</span>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="flex-shrink-0">
              <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
            </svg>
          </div>
          <div className="text-xs text-slate-400 truncate max-w-[500px]">{profile.headline}</div>
        </div>
      </div>

      {profile.profileUrl && (
        <a href={profile.profileUrl} target="_blank" rel="noopener noreferrer"
           className="flex items-center gap-1.5 px-4 py-2 rounded-full border border-blue-500/30 text-blue-400 text-xs font-semibold hover:bg-blue-500/10 transition-colors no-underline flex-shrink-0">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6M15 3h6v6M10 14L21 3"/>
          </svg>
          View Profile
        </a>
      )}
    </div>
  )
}
