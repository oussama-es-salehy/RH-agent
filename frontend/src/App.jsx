import { useEffect, useState } from 'react'
import Dashboard from './components/Dashboard'
import GrilleEditor from './components/GrilleEditor'
import GrillePage from './components/GrillePage'
import {
  createJob,
  getModeles,
  listJobs,
  reevaluer,
  runAnalyze,
  uploadCvs,
  useAnalysis,
} from './hooks/useAnalysis'

export default function App() {
  const [vue, setVue] = useState('accueil')
  const [offres, setOffres] = useState([])
  const [modeles, setModeles] = useState([])

  const [titre, setTitre] = useState('')
  const [description, setDescription] = useState('')
  const [criteres, setCriteres] = useState([])
  const [seuil, setSeuil] = useState(70)

  const [jobId, setJobId] = useState(null)
  const [fichiers, setFichiers] = useState([])
  const [statut, setStatut] = useState('')
  const [busy, setBusy] = useState(false)

  const { data, loading, error, fetchResults, setData } = useAnalysis(jobId)

  useEffect(() => {
    getModeles()
      .then((m) => {
        setModeles(m.modeles)
        const defaut = m.modeles[0]
        if (defaut) {
          setCriteres(defaut.criteres.map(({ cle, libelle, description: d, poids }) => ({
            cle,
            libelle,
            description: d,
            poids,
          })))
          setSeuil(defaut.seuil)
        }
      })
      .catch((e) => setStatut(e.message))
  }, [])

  useEffect(() => {
    if (vue === 'accueil') listJobs().then(setOffres).catch(console.error)
  }, [vue])

  useEffect(() => {
    if ((vue === 'classement' || vue === 'grille') && jobId) fetchResults()
  }, [vue, jobId, fetchResults])

  const creer = async (e) => {
    e.preventDefault()
    setBusy(true)
    setStatut('')
    try {
      const job = await createJob({ title: titre, description, criteres, seuil })
      setJobId(job.id)
      setStatut('Offre créée avec sa grille.')
      setVue('upload')
    } catch (err) {
      setStatut(err.message)
    } finally {
      setBusy(false)
    }
  }

  const analyser = async () => {
    if (!jobId || !fichiers.length) return
    setBusy(true)
    setStatut('Envoi et évaluation en cours…')
    try {
      await uploadCvs(jobId, fichiers)
      const r = await runAnalyze(jobId)
      const { ingestion, evaluation } = r
      setStatut(
        `${ingestion.creees} candidature(s) créée(s), ${ingestion.doublons_ignores} doublon(s) ignoré(s), ` +
          `${evaluation.evaluees} évaluée(s), ${evaluation.echecs} en échec.`,
      )
      setFichiers([])
      setVue('classement')
    } catch (err) {
      setStatut(err.message)
    } finally {
      setBusy(false)
    }
  }

  const reprendre = async () => {
    setBusy(true)
    setStatut('Reprise en cours…')
    try {
      const r = await reevaluer(jobId, { completions: true })
      setStatut(
        `${r.evaluation.evaluees} candidature(s) traitée(s), ${r.evaluation.echecs} encore en échec.`,
      )
      fetchResults()
    } catch (err) {
      setStatut(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-slate-800 bg-slate-900/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
          <h1
            className="cursor-pointer text-lg font-bold tracking-tight hover:text-brand-400"
            onClick={() => {
              setVue('accueil')
              setJobId(null)
              setData(null)
            }}
          >
            🤖 Notation de candidatures
          </h1>
          {data?.job?.title && (
            <span className="truncate text-xs text-slate-400">{data.job.title}</span>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-8 px-4 py-8">
        {vue === 'accueil' && (
          <div className="space-y-8">
            <section className="rounded-xl border border-slate-700 bg-slate-900/60 p-6">
              <h2 className="mb-1 text-lg font-semibold">Créer une offre</h2>
              <p className="mb-5 text-sm text-slate-400">
                Chaque offre porte sa propre grille : c’est vous qui décidez des critères, de
                leur importance et du seuil.
              </p>
              <form onSubmit={creer} className="space-y-5">
                <input
                  type="text"
                  placeholder="Intitulé du poste"
                  value={titre}
                  onChange={(e) => setTitre(e.target.value)}
                  required
                  className="w-full rounded-lg border border-slate-600 bg-slate-800 px-4 py-2"
                />
                <textarea
                  placeholder="Fiche de poste complète"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  required
                  rows={5}
                  className="w-full rounded-lg border border-slate-600 bg-slate-800 px-4 py-2"
                />
                <div className="rounded-lg border border-slate-700 bg-slate-900/60 p-5">
                  <GrilleEditor
                    criteres={criteres}
                    seuil={seuil}
                    onCriteresChange={setCriteres}
                    onSeuilChange={setSeuil}
                    modeles={modeles}
                    onModele={(m) => {
                      setCriteres(
                        m.criteres.map(({ cle, libelle, description: d, poids }) => ({
                          cle,
                          libelle,
                          description: d,
                          poids,
                        })),
                      )
                      setSeuil(m.seuil)
                    }}
                  />
                </div>
                <button
                  type="submit"
                  disabled={busy || criteres.length === 0}
                  className="rounded-lg bg-brand-600 px-6 py-2 font-medium hover:bg-brand-700 disabled:opacity-50"
                >
                  Créer l’offre
                </button>
              </form>
            </section>

            <section className="rounded-xl border border-slate-700 bg-slate-900/60 p-6">
              <h2 className="mb-4 text-lg font-semibold">Offres existantes</h2>
              {offres.length === 0 ? (
                <p className="text-sm text-slate-400">Aucune offre pour l’instant.</p>
              ) : (
                <div className="grid gap-3 md:grid-cols-2">
                  {offres.map((o) => (
                    <button
                      key={o.id}
                      type="button"
                      onClick={() => {
                        setJobId(o.id)
                        setVue('classement')
                      }}
                      className="rounded-lg border border-slate-700 bg-slate-800/50 p-4 text-left transition-colors hover:border-brand-500"
                    >
                      <h3 className="font-medium text-white">{o.title}</h3>
                      <p className="mt-1 text-xs text-slate-400">
                        Seuil {o.seuil ?? 70}/100 · grille v{o.grille_version ?? 1}
                      </p>
                    </button>
                  ))}
                </div>
              )}
            </section>
          </div>
        )}

        {vue === 'upload' && (
          <section className="mx-auto max-w-xl space-y-6 rounded-xl border border-slate-700 bg-slate-900/60 p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Ajouter des CV</h2>
              <button
                type="button"
                onClick={() => setVue('classement')}
                className="text-sm text-slate-400 hover:text-white"
              >
                Voir le classement
              </button>
            </div>
            <p className="text-sm text-slate-400">
              Une même candidature reçue deux fois ne sera comptée qu’une seule fois pour cette
              offre.
            </p>
            <input
              type="file"
              accept=".pdf,.docx"
              multiple
              onChange={(e) => setFichiers([...e.target.files])}
              className="block w-full text-sm text-slate-400 file:mr-4 file:rounded-lg file:border-0 file:bg-slate-800 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-brand-400 hover:file:bg-slate-700"
            />
            <button
              type="button"
              onClick={analyser}
              disabled={busy || !fichiers.length}
              className="w-full rounded-lg bg-emerald-600 px-6 py-3 font-medium hover:bg-emerald-700 disabled:opacity-50"
            >
              Envoyer et évaluer
            </button>
          </section>
        )}

        {vue === 'grille' && jobId && (
          <GrillePage
            jobId={jobId}
            classement={data}
            onRetour={() => setVue('classement')}
            onRafraichir={fetchResults}
          />
        )}

        {vue === 'classement' && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <button
                type="button"
                onClick={() => setVue('accueil')}
                className="text-sm text-slate-400 hover:text-white"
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
                  type="button"
                  onClick={() => setVue('upload')}
                  className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium hover:bg-brand-700"
                >
                  Ajouter des CV
                </button>
              </div>
            </div>

            {loading && !data ? (
              <p className="py-12 text-center text-slate-400">Chargement…</p>
            ) : data ? (
              <Dashboard
                data={data}
                jobId={jobId}
                onConfigurerGrille={() => setVue('grille')}
                onReevaluer={reprendre}
              />
            ) : (
              <p className="py-12 text-center text-slate-400">Aucune donnée.</p>
            )}
          </div>
        )}

        {(statut || error) && (
          <div
            className={`rounded-lg p-4 text-center text-sm font-medium ${
              error ? 'bg-rose-900/30 text-rose-400' : 'bg-slate-800 text-slate-300'
            }`}
          >
            {error || statut}
          </div>
        )}
      </main>
    </div>
  )
}
