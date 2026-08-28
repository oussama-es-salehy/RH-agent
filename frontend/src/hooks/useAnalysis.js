import { useCallback, useState } from 'react'

const API = import.meta.env.VITE_API_URL || ''

async function parseApiError(res) {
  const text = await res.text()
  try {
    const json = JSON.parse(text)
    const detail = json.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return detail.map((d) => d.msg || d).join(', ')
  } catch {
    /* pas du JSON */
  }
  if (res.status === 429) {
    return 'Limite OpenRouter atteinte. Attendez 1–2 minutes, analysez 1 CV à la fois, ou ajoutez des crédits sur openrouter.ai.'
  }
  return text || `Erreur ${res.status}`
}

export function useAnalysis(jobId) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const fetchResults = useCallback(async () => {
    if (!jobId) return
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`${API}/api/jobs/${jobId}/results`)
      if (!res.ok) throw new Error(await parseApiError(res))
      setData(await res.json())
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [jobId])

  return { data, loading, error, fetchResults, setData }
}

export async function createJob(title, description) {
  const res = await fetch(`${API}/api/jobs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, description }),
  })
  if (!res.ok) throw new Error(await parseApiError(res))
  return res.json()
}

export async function uploadCvs(jobId, files) {
  const form = new FormData()
  for (const f of files) form.append('files', f)
  const res = await fetch(`${API}/api/jobs/${jobId}/upload`, {
    method: 'POST',
    body: form,
  })
  if (!res.ok) throw new Error(await parseApiError(res))
  return res.json()
}

export async function runAnalyze(jobId) {
  const res = await fetch(`${API}/api/jobs/${jobId}/analyze`, { method: 'POST' })
  if (!res.ok) throw new Error(await parseApiError(res))
  return res.json()
}

export async function listJobs() {
  const res = await fetch(`${API}/api/jobs`)
  if (!res.ok) throw new Error(await parseApiError(res))
  return res.json()
}
