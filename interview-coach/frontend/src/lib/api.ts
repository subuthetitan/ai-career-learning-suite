import { create } from 'zustand'

export interface Profile {
  id: string; name: string; education?: string; year?: string; college?: string
  languages: string[]; existing_skills: string[]; target_role: string; experience: string
  interview_date?: string | null; minutes_per_day: number; confidence: number
  preferred_type: string; is_demo: number
}

interface ProfileStore {
  profileId: string | null
  profile: Profile | null
  setProfileId: (id: string | null) => void
  setProfile: (p: Profile | null) => void
}

export const useProfile = create<ProfileStore>((set) => ({
  profileId: localStorage.getItem('forge.profileId'),
  profile: null,
  setProfileId: (id) => {
    if (id) localStorage.setItem('forge.profileId', id); else localStorage.removeItem('forge.profileId')
    set({ profileId: id, profile: null })
  },
  setProfile: (profile) => set({ profile }),
}))

export class ApiError extends Error {
  status: number
  constructor(status: number, msg: string) { super(msg); this.status = status }
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; signal?: AbortSignal; raw?: boolean } = {}): Promise<T> {
  const headers: Record<string, string> = {}
  const pid = useProfile.getState().profileId
  if (pid) headers['X-Profile-Id'] = pid
  let body: BodyInit | undefined
  if (opts.body instanceof FormData) body = opts.body
  else if (opts.body !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(opts.body) }
  let res: Response
  try {
    res = await fetch(path.startsWith('/api') ? path : '/api' + path, { method: opts.method || (body ? 'POST' : 'GET'), headers, body, signal: opts.signal })
  } catch (e: any) {
    if (e?.name === 'AbortError') throw e
    throw new ApiError(0, 'Cannot reach the backend (is it running on port 8101?)')
  }
  if (!res.ok) {
    let msg = res.statusText
    try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail ?? j) } catch { /* ignore */ }
    throw new ApiError(res.status, msg)
  }
  if (opts.raw) return res as unknown as T
  if (res.status === 204) return undefined as T
  return res.json()
}

export const get = <T = any>(p: string) => api<T>(p)
export const post = <T = any>(p: string, body?: unknown) => api<T>(p, { method: 'POST', body: body ?? {} })
