import { useState, useRef, useEffect } from 'react'
import { useProfile } from '../context/ProfileContext'

export default function ProfileChip() {
  const { profile, clearProfile } = useProfile()
  const [menuOpen, setMenuOpen] = useState(false)
  const wrapperRef = useRef(null)

  useEffect(() => {
    function handleClickOutside(e) {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target)) setMenuOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  if (!profile) return null

  const initials = profile.name.trim().split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2)

  return (
    <div className="relative" ref={wrapperRef}>
      <button
        onClick={() => setMenuOpen(o => !o)}
        className="flex items-center gap-2.5 bg-white/8 hover:bg-white/12 border border-white/12 rounded-full pl-1 pr-3 py-1 transition-colors cursor-pointer"
      >
        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center overflow-hidden flex-shrink-0 border border-white/20">
          {profile.photoUrl
            ? <img src={profile.photoUrl} alt="" className="w-full h-full object-cover"
                onError={e => { e.target.style.display = 'none'; e.target.nextSibling.style.display = 'flex' }} />
            : null}
          <span className="text-white font-bold text-xs" style={{ display: profile.photoUrl ? 'none' : 'flex' }}>{initials}</span>
        </div>
        <div className="text-left hidden sm:block">
          <div className="text-xs font-semibold text-white leading-tight">{profile.name}</div>
          {profile.headline && (
            <div className="text-[10px] text-slate-400 leading-tight max-w-[160px] truncate">{profile.headline}</div>
          )}
        </div>
        <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" className="text-slate-400 flex-shrink-0">
          <path d="M2 4l4 4 4-4"/>
        </svg>
      </button>

      {menuOpen && (
        <div className="absolute top-[calc(100%+8px)] right-0 glass border border-white/12 rounded-xl overflow-hidden min-w-[200px] z-50 shadow-glass">
          {profile.profileUrl && (
            <a href={profile.profileUrl} target="_blank" rel="noopener noreferrer"
               className="flex items-center gap-2 px-4 py-3 text-xs text-slate-300 hover:bg-white/8 hover:text-white transition-colors no-underline border-b border-white/8">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6M15 3h6v6M10 14L21 3"/>
              </svg>
              View LinkedIn Profile
            </a>
          )}
          <button
            className="w-full flex items-center gap-2 px-4 py-3 text-xs text-red-400 hover:bg-red-500/10 transition-colors cursor-pointer bg-transparent border-0 text-left"
            onClick={() => { clearProfile(); setMenuOpen(false) }}
          >
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9"/>
            </svg>
            Sign Out
          </button>
        </div>
      )}
    </div>
  )
}
