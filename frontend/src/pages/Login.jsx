import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useProfile } from '../context/ProfileContext'
import { api } from '../api/client'

export default function Login() {
  const { saveProfile, profile } = useProfile()
  const navigate = useNavigate()
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ email: '', password: '', name: '', headline: '', profileUrl: '', photoUrl: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  if (profile?.access_token) { navigate('/', { replace: true }); return null }

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    if (!form.email.trim()) { setError('Email is required'); return }
    if (!form.password || form.password.length < 6) { setError('Password must be at least 6 characters'); return }
    if (mode === 'register' && !form.name.trim()) { setError('Full name is required'); return }

    setLoading(true)
    try {
      const result = mode === 'register'
        ? await api.register({ email: form.email, password: form.password, name: form.name, headline: form.headline || null, profile_url: form.profileUrl || null, photo_url: form.photoUrl || null })
        : await api.login({ email: form.email, password: form.password })

      saveProfile({
        access_token: result.access_token,
        email: result.user.email,
        name: result.user.name,
        headline: result.user.headline || '',
        profileUrl: result.user.profile_url || '',
        photoUrl: result.user.photo_url || '',
      })
      navigate('/')
    } catch (e) { setError(e.message) }
    setLoading(false)
  }

  const initials = form.name.trim().split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2)

  return (
    <div className="min-h-screen flex items-stretch -mx-6 -mt-8">
      {/* Left panel */}
      <div className="hidden lg:flex flex-col justify-center px-16 py-20 flex-1 relative overflow-hidden"
           style={{ background: 'linear-gradient(145deg, #0d1526 0%, #050b1a 60%, #071020 100%)' }}>
        {/* Glow orbs */}
        <div className="absolute top-1/4 left-1/3 w-64 h-64 rounded-full pointer-events-none"
             style={{ background: 'radial-gradient(circle, rgba(59,130,246,0.15) 0%, transparent 70%)' }} />
        <div className="absolute bottom-1/4 right-1/4 w-48 h-48 rounded-full pointer-events-none"
             style={{ background: 'radial-gradient(circle, rgba(6,182,212,0.10) 0%, transparent 70%)' }} />

        <div className="relative max-w-sm">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center mb-10 shadow-glow">
            <span className="text-white font-black text-2xl" style={{ fontFamily: 'Georgia, serif' }}>in</span>
          </div>

          <h1 className="text-4xl font-bold text-white leading-tight mb-4">
            Reach the right people.<br />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-cyan-400">The human way.</span>
          </h1>
          <p className="text-slate-400 text-base leading-relaxed mb-10">
            AI-assisted LinkedIn outreach with human-simulated execution. Send 20–25 personalised connection requests daily — safely.
          </p>

          <div className="flex flex-wrap gap-2">
            {['GPT-4o-mini powered', 'Human simulation', 'Chunk execution', 'No account risk'].map(t => (
              <span key={t} className="px-3 py-1.5 rounded-full text-xs font-medium border border-white/10 bg-white/5 text-slate-300">
                {t}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Right panel */}
      <div className="flex flex-col items-center justify-center px-8 py-16 flex-1 min-w-0">
        <div className="w-full max-w-md">
          <div className="glass p-8">
            <div className="text-center mb-8">
              <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center mx-auto mb-5 shadow-glow-sm">
                <span className="text-white font-black text-xl" style={{ fontFamily: 'Georgia, serif' }}>in</span>
              </div>
              <h2 className="text-xl font-bold text-white mb-1">
                {mode === 'login' ? 'Welcome back' : 'Create your account'}
              </h2>
              <p className="text-sm text-slate-400">
                {mode === 'login' ? 'Sign in to manage your LinkedIn campaigns' : 'Set up AI-assisted LinkedIn outreach'}
              </p>
            </div>

            {/* Live preview for register */}
            {mode === 'register' && form.name && (
              <div className="flex items-center gap-3 glass-sm px-4 py-3 mb-6">
                <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center flex-shrink-0 overflow-hidden">
                  {form.photoUrl
                    ? <img src={form.photoUrl} alt="" className="w-full h-full object-cover" onError={e => e.target.style.display='none'} />
                    : <span className="text-white font-bold text-sm">{initials || '?'}</span>
                  }
                </div>
                <div>
                  <div className="text-sm font-semibold text-white">{form.name}</div>
                  <div className="text-xs text-slate-400 truncate max-w-[260px]">{form.headline || 'Your headline'}</div>
                </div>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {error && (
                <div className="px-4 py-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
                  {error}
                </div>
              )}

              {mode === 'register' && (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-slate-400 mb-1.5">Full Name *</label>
                    <input className="input" value={form.name} onChange={set('name')} placeholder="Naresh Chaudhary" autoFocus />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-400 mb-1.5">Headline</label>
                    <input className="input" value={form.headline} onChange={set('headline')} placeholder="Applied AI Engineer | LLMs & Multi-Agent Systems" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-400 mb-1.5">LinkedIn Profile URL</label>
                    <input className="input" value={form.profileUrl} onChange={set('profileUrl')} placeholder="https://linkedin.com/in/yourname" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-400 mb-1.5">
                      Profile Photo URL <span className="text-slate-600 font-normal">(optional)</span>
                    </label>
                    <input className="input" value={form.photoUrl} onChange={set('photoUrl')} placeholder="Paste any public image URL" />
                    <p className="text-xs text-slate-600 mt-1">Tip: right-click your LinkedIn photo → Copy image address</p>
                  </div>
                </>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5">Email *</label>
                <input className="input" type="email" value={form.email} onChange={set('email')} placeholder="you@example.com" autoFocus={mode === 'login'} />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5">Password *</label>
                <input className="input" type="password" value={form.password} onChange={set('password')} placeholder="At least 6 characters" />
              </div>

              <button type="submit" disabled={loading}
                className="w-full py-3 mt-2 rounded-xl font-semibold text-white text-sm
                           bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-cyan-500
                           shadow-glow-sm hover:shadow-glow transition-all duration-200 disabled:opacity-50">
                {loading ? 'Please wait…' : mode === 'login' ? 'Sign In' : 'Create Account'}
              </button>
            </form>

            <div className="text-center mt-6 text-sm text-slate-500">
              {mode === 'login' ? (
                <span>Don't have an account?{' '}
                  <button className="text-blue-400 font-semibold hover:text-blue-300 transition-colors bg-transparent border-0 cursor-pointer"
                          onClick={() => { setMode('register'); setError('') }}>Sign up</button>
                </span>
              ) : (
                <span>Already have an account?{' '}
                  <button className="text-blue-400 font-semibold hover:text-blue-300 transition-colors bg-transparent border-0 cursor-pointer"
                          onClick={() => { setMode('login'); setError('') }}>Sign in</button>
                </span>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
