import { createContext, useContext, useState, useEffect } from 'react'
import { api } from '../api/client'

const ProfileContext = createContext(null)

const STORAGE_KEY = 'li_agent_profile'

export function ProfileProvider({ children }) {
  const [profile, setProfile] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY)
      return saved ? JSON.parse(saved) : null
    } catch {
      return null
    }
  })
  const [loading, setLoading] = useState(false)

  // On mount, verify token is still valid
  useEffect(() => {
    if (profile?.access_token) {
      setLoading(true)
      api.getMe()
        .then((user) => {
          // Update profile with fresh data from server
          const updated = { ...profile, ...user, access_token: profile.access_token }
          localStorage.setItem(STORAGE_KEY, JSON.stringify(updated))
          setProfile(updated)
        })
        .catch(() => {
          // Token invalid — clear profile
    localStorage.removeItem(STORAGE_KEY)
    setProfile(null)
        })
        .finally(() => setLoading(false))
  }
  }, []) // Only on mount

  function saveProfile(data) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
    setProfile(data)
  }

  function clearProfile() {
    localStorage.removeItem(STORAGE_KEY)
    setProfile(null)
  }

  function updateProfile(updates) {
    const updated = { ...profile, ...updates }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(updated))
    setProfile(updated)
  }

  return (
    <ProfileContext.Provider value={{ profile, loading, saveProfile, clearProfile, updateProfile }}>
      {children}
    </ProfileContext.Provider>
  )
}

export function useProfile() {
  return useContext(ProfileContext)
}

