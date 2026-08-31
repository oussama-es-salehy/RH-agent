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
    return 'Quota IA atteint. Attendez une à deux minutes, puis relancez les évaluations en échec.'
  }
  return text || `Erreur ${res.status}`
}

async function call(url, options) {
  const res = await fetch(`${API}${url}`, options)
  if (!res.ok) throw new Error(await parseApiError(res))
  return res.json()
}

function json(method, body) {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

/* ─── Offres ─────────────────────────────────────────────── */

export const listJobs = () => call('/api/jobs')

export const createJob = (payload) => call('/api/jobs', json('POST', payload))

/* ─── Grille ─────────────────────────────────────────────── */

export const getModeles = () => call('/api/grille/modeles')

export const getGrille = (jobId) => call(`/api/jobs/${jobId}/grille`)

/** Pose la grille complète. Peut demander une réévaluation — la réponse le dit. */
export const putGrille = (jobId, criteres, seuil) =>
  call(`/api/jobs/${jobId}/grille`, json('PUT', { criteres, seuil }))

/** Gratuit : aucune réévaluation, aucun appel IA. */
export const patchPoids = (jobId, poids) =>
  call(`/api/jobs/${jobId}/poids`, json('PATCH', { poids }))

/** Gratuit : le statut est déduit à la lecture. */
export const patchSeuil = (jobId, seuil) =>
  call(`/api/jobs/${jobId}/seuil`, json('PATCH', { seuil }))

/* ─── CVs et évaluations ─────────────────────────────────── */

export async function uploadCvs(jobId, files) {
  const form = new FormData()
  for (const f of files) form.append('files', f)
  return call(`/api/jobs/${jobId}/upload`, { method: 'POST', body: form })
}

export const runAnalyze = (jobId) =>
  call(`/api/jobs/${jobId}/analyze`, { method: 'POST' })

/** Reprend les échecs et comble les critères ajoutés depuis. Toujours explicite. */
export const reevaluer = (jobId, body = {}) =>
  call(`/api/jobs/${jobId}/reevaluer`, json('POST', body))

export const getFiche = (jobId, candId) =>
  call(`/api/jobs/${jobId}/results/${candId}`)

/* ─── Classement ─────────────────────────────────────────── */

export function useAnalysis(jobId) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const fetchResults = useCallback(async () => {
    if (!jobId) return
    setLoading(true)
    setError(null)
    try {
      setData(await call(`/api/jobs/${jobId}/results`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [jobId])

  return { data, loading, error, fetchResults, setData }
}
