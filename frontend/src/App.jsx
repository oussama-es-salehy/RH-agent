import { useState, useEffect } from 'react'
import Dashboard from './components/Dashboard'
import {
  createJob,
  runAnalyze,
  uploadCvs,
  useAnalysis,
  listJobs
} from './hooks/useAnalysis'

export default function App() {
  const [view, setView] = useState('home') // 'home', 'dashboard', 'upload'
  const [jobs, setJobs] = useState([])
  
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [jobId, setJobId] = useState(null)
  const [files, setFiles] = useState([])
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)
  
  const { data, loading, error, fetchResults, setData } = useAnalysis(jobId)

  // Fetch jobs on mount
  useEffect(() => {
    if (view === 'home') {
      fetchJobs()
    }
  }, [view])

  // Automatically fetch candidates when entering dashboard
  useEffect(() => {
    if (view === 'dashboard' && jobId) {
      fetchResults()
    }
  }, [view, jobId, fetchResults])

  const fetchJobs = async () => {
    try {
      const allJobs = await listJobs()
      setJobs(allJobs || [])
    } catch (err) {
      console.error(err)
    }
  }

  const handleCreate = async (e) => {
    e.preventDefault()
    setBusy(true)
    setStatus('')
    try {
      const job = await createJob(title, description)
      setJobId(job.id)
      setStatus(`Offre créée : ${job.id}`)
      setView('upload')
    } catch (err) {
      setStatus(err.message)
    } finally {
      setBusy(false)
    }
  }

  const handleOpenJob = (id) => {
    setJobId(id)
    setView('dashboard')
  }

  const handleUploadAndAnalyze = async () => {
    if (!jobId || files.length === 0) return
    setBusy(true)
    setStatus('Upload et analyse en cours…')
    try {
      await uploadCvs(jobId, files)
      await runAnalyze(jobId)
      setStatus(`Analyse terminée`)
      setFiles([])
      fetchResults()
      setView('dashboard')
    } catch (err) {
      setStatus(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <h1 
            className="text-lg font-bold tracking-tight cursor-pointer hover:text-brand-400"
            onClick={() => { setView('home'); setJobId(null); setData(null); }}
          >
            🤖 Agentic CV Analyzer
          </h1>
          {jobId && (
            <span className="text-xs text-slate-500 font-mono truncate max-w-[200px]">
              Offre: {jobId}
            </span>
          )}
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 py-8 space-y-8">
        
        {view === 'home' && (
          <div className="grid md:grid-cols-2 gap-8">
            <section className="rounded-xl border border-slate-700 bg-slate-900/60 p-6 space-y-4">
              <h2 className="text-lg font-semibold">Créer une nouvelle offre</h2>
              <form onSubmit={handleCreate} className="space-y-4">
                <input
                  type="text"
                  placeholder="Titre du poste"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  required
                  className="w-full rounded-lg bg-slate-800 border border-slate-600 px-4 py-2"
                />
                <textarea
                  placeholder="Fiche de poste (description complète)"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  required
                  rows={6}
                  className="w-full rounded-lg bg-slate-800 border border-slate-600 px-4 py-2"
                />
                <button
                  type="submit"
                  disabled={busy}
                  className="rounded-lg bg-brand-600 px-6 py-2 font-medium hover:bg-brand-700 disabled:opacity-50"
                >
                  Créer l&apos;offre
                </button>
              </form>
            </section>

            <section className="rounded-xl border border-slate-700 bg-slate-900/60 p-6 space-y-4">
              <h2 className="text-lg font-semibold">Offres existantes</h2>
              {jobs.length === 0 ? (
                <p className="text-sm text-slate-400">Aucune offre trouvée.</p>
              ) : (
                <div className="space-y-3">
                  {jobs.map(job => (
                    <div 
                      key={job.id} 
                      onClick={() => handleOpenJob(job.id)}
                      className="p-4 rounded-lg bg-slate-800/50 border border-slate-700 hover:border-brand-500 cursor-pointer transition-colors"
                    >
                      <h3 className="font-medium text-white">{job.title}</h3>
                      <p className="text-xs text-slate-400 font-mono mt-1">{job.id}</p>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        )}

        {view === 'upload' && (
          <section className="rounded-xl border border-slate-700 bg-slate-900/60 p-6 space-y-6 max-w-xl mx-auto">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Ajouter de nouveaux CVs</h2>
              <button
                onClick={() => setView('dashboard')}
                className="text-sm text-slate-400 hover:text-white"
              >
                Retour aux candidats
              </button>
            </div>
            
            <div className="space-y-4">
              <input
                type="file"
                accept=".pdf,.docx"
                multiple
                onChange={(e) => setFiles([...e.target.files])}
                className="block w-full text-sm text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-slate-800 file:text-brand-400 hover:file:bg-slate-700"
              />
              <button
                type="button"
                onClick={handleUploadAndAnalyze}
                disabled={busy || !files.length}
                className="w-full rounded-lg bg-emerald-600 px-6 py-3 font-medium hover:bg-emerald-700 disabled:opacity-50"
              >
                Uploader et Analyser
              </button>
            </div>
          </section>
        )}

        {view === 'dashboard' && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <button
                type="button"
                onClick={() => setView('home')}
                className="text-sm text-slate-400 hover:text-white flex items-center"
              >
                ← Retour aux offres
              </button>
              
              <div className="flex items-center gap-4">
                <button
                  type="button"
                  onClick={fetchResults}
                  disabled={loading}
                  className="text-sm text-brand-500 hover:underline"
                >
                  Rafraîchir
                </button>
                <button
                  onClick={() => setView('upload')}
                  className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium hover:bg-brand-700 flex items-center gap-2"
                >
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                  </svg>
                  Ajouter un CV
                </button>
              </div>
            </div>

            {loading && !data ? (
              <div className="text-center py-12 text-slate-400">Chargement des données...</div>
            ) : data && data.candidates ? (
              <Dashboard data={data} jobId={jobId} />
            ) : (
              <div className="text-center py-12 text-slate-400">
                Aucun candidat analysé pour cette offre.
              </div>
            )}
          </div>
        )}

        {(status || error) && (
          <div className={`p-4 rounded-lg text-sm font-medium text-center ${error ? 'bg-rose-900/30 text-rose-400' : 'bg-slate-800 text-slate-300'}`}>
            {error || status}
          </div>
        )}
      </main>
    </div>
  )
}
