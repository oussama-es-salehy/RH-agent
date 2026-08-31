import { useEffect, useMemo, useState } from 'react'
import GrilleEditor from './GrilleEditor'
import { classer } from '../lib/scoring'
import { getGrille, getModeles, patchPoids, patchSeuil, putGrille, reevaluer } from '../hooks/useAnalysis'

/** Ce qui distingue un réglage gratuit d'un changement à réévaluer. */
function diffGrille(reference, courante) {
  const parCle = Object.fromEntries(reference.map((c) => [c.cle, c]))
  const cles = new Set(courante.map((c) => c.cle))

  const ajoutes = courante.filter((c) => !parCle[c.cle]).map((c) => c.libelle)
  const reformules = courante
    .filter((c) => parCle[c.cle] && parCle[c.cle].description.trim() !== c.description.trim())
    .map((c) => c.libelle)
  const retires = reference.filter((c) => !cles.has(c.cle)).map((c) => c.libelle)

  return { ajoutes, reformules, retires, structurel: ajoutes.length + reformules.length + retires.length > 0 }
}

export default function GrillePage({ jobId, classement, onRetour, onRafraichir }) {
  const [criteres, setCriteres] = useState([])
  const [seuil, setSeuil] = useState(70)
  const [reference, setReference] = useState({ criteres: [], seuil: 70 })
  const [modeles, setModeles] = useState([])
  const [impact, setImpact] = useState(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    let annule = false
    ;(async () => {
      try {
        const [g, m] = await Promise.all([getGrille(jobId), getModeles()])
        if (annule) return
        const propres = g.criteres.map(({ cle, libelle, description, poids }) => ({
          cle,
          libelle,
          description,
          poids,
        }))
        setCriteres(propres)
        setSeuil(g.seuil)
        setReference({ criteres: propres, seuil: g.seuil })
        setImpact(g.impact)
        setModeles(m.modeles)
      } catch (e) {
        if (!annule) setErreur(e.message)
      }
    })()
    return () => {
      annule = true
    }
  }, [jobId])

  const diff = useMemo(() => diffGrille(reference.criteres, criteres), [reference, criteres])
  const modifie =
    diff.structurel ||
    seuil !== reference.seuil ||
    criteres.some((c) => {
      const ref = reference.criteres.find((r) => r.cle === c.cle)
      return ref && (ref.poids !== c.poids || ref.libelle !== c.libelle)
    })

  /* Aperçu local : le classement suit le curseur, sans aller-retour réseau
     ni la moindre réévaluation. Le serveur reste la référence après enregistrement. */
  const apercu = useMemo(
    () => classer(classement?.candidatures || [], criteres, seuil),
    [classement, criteres, seuil],
  )

  const appliquerModele = (m) => {
    setCriteres(m.criteres.map(({ cle, libelle, description, poids }) => ({ cle, libelle, description, poids })))
    setSeuil(m.seuil)
  }

  const enregistrer = async () => {
    setBusy(true)
    setErreur('')
    setMessage('')
    try {
      let reponse
      if (diff.structurel) {
        reponse = await putGrille(jobId, criteres, seuil)
      } else {
        // Chemin gratuit : ni réévaluation, ni appel IA.
        if (seuil !== reference.seuil) await patchSeuil(jobId, seuil)
        reponse = await patchPoids(jobId, Object.fromEntries(criteres.map((c) => [c.cle, c.poids])))
      }
      setReference({ criteres, seuil })
      setImpact(reponse.impact)
      setMessage(
        diff.structurel
          ? 'Grille enregistrée.'
          : 'Classement réordonné — aucune candidature réévaluée, aucun appel IA.',
      )
      onRafraichir?.()
    } catch (e) {
      setErreur(e.message)
    } finally {
      setBusy(false)
    }
  }

  const lancerReevaluation = async () => {
    setBusy(true)
    setErreur('')
    try {
      const r = await reevaluer(jobId, { completions: true })
      setImpact(r.impact)
      setMessage(
        `Réévaluation terminée : ${r.evaluation.evaluees} candidature(s) complétée(s), ` +
          `${r.evaluation.echecs} en échec.`,
      )
      onRafraichir?.()
    } catch (e) {
      setErreur(e.message)
    } finally {
      setBusy(false)
    }
  }

  const aCompleter = impact?.candidatures_a_completer || 0

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <button
            type="button"
            onClick={onRetour}
            className="text-sm text-slate-400 hover:text-white"
          >
            ← Retour au classement
          </button>
          <h2 className="mt-1 text-xl font-semibold">Grille d&apos;évaluation</h2>
          <p className="text-sm text-slate-400">
            Vous décidez de ce qui compte et de combien ça compte. L&apos;IA ne fait que remplir.
          </p>
        </div>
        <button
          type="button"
          onClick={enregistrer}
          disabled={busy || !modifie}
          className="rounded-lg bg-brand-600 px-5 py-2 text-sm font-medium hover:bg-brand-700 disabled:opacity-40"
        >
          {busy ? 'Enregistrement…' : 'Enregistrer'}
        </button>
      </div>

      {/* Bandeau d'impact — distingue le gratuit de ce qui demande une réévaluation */}
      {diff.structurel ? (
        <div className="rounded-lg border border-amber-700/50 bg-amber-900/20 p-4 text-sm text-amber-300">
          <p className="font-medium">Ce changement demandera une réévaluation.</p>
          <ul className="mt-1 space-y-0.5 text-xs">
            {diff.ajoutes.length > 0 && <li>Critères ajoutés : {diff.ajoutes.join(', ')}</li>}
            {diff.reformules.length > 0 && (
              <li>Consignes reformulées : {diff.reformules.join(', ')}</li>
            )}
            {diff.retires.length > 0 && (
              <li>
                Critères retirés : {diff.retires.join(', ')} — désactivés, pas effacés, et sans
                réévaluation.
              </li>
            )}
          </ul>
        </div>
      ) : (
        <div className="rounded-lg border border-emerald-700/40 bg-emerald-900/20 p-4 text-sm text-emerald-300">
          Poids et seuil se recalculent à la lecture. Aucune candidature à réévaluer, aucun
          appel à l&apos;IA.
        </div>
      )}

      {aCompleter > 0 && (
        <div className="flex flex-wrap items-center gap-3 rounded-lg border border-amber-700/50 bg-amber-900/20 p-4 text-sm text-amber-300">
          <span>
            {aCompleter} candidature(s) n&apos;ont pas de note pour un critère ajouté. Leur score
            reste calculé sur les critères déjà évalués.
          </span>
          <button
            type="button"
            onClick={lancerReevaluation}
            disabled={busy}
            className="ml-auto rounded-lg border border-amber-500 px-3 py-1.5 text-xs font-medium hover:bg-amber-500/10 disabled:opacity-50"
          >
            Réévaluer maintenant ({aCompleter} appels)
          </button>
        </div>
      )}

      {(message || erreur) && (
        <div
          className={`rounded-lg p-3 text-sm ${
            erreur ? 'bg-rose-900/30 text-rose-300' : 'bg-slate-800 text-slate-300'
          }`}
        >
          {erreur || message}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-5">
        <section className="lg:col-span-3 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
          <GrilleEditor
            criteres={criteres}
            seuil={seuil}
            onCriteresChange={setCriteres}
            onSeuilChange={setSeuil}
            modeles={modeles}
            onModele={appliquerModele}
            verrouillerStructure
          />
        </section>

        <aside className="lg:col-span-2 space-y-3 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
          <div className="flex items-baseline justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Classement
            </h3>
            <span className="inline-flex items-center gap-1.5 text-xs text-emerald-400">
              <i className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              aperçu en direct
            </span>
          </div>

          {apercu.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-500">
              Aucune candidature pour l&apos;instant.
            </p>
          ) : (
            <ol className="space-y-1.5">
              {apercu.map((c, i) => {
                const retenu = c.statut === 'Retenu'
                const precedent = apercu[i - 1]
                const coupure =
                  c.score !== null && !retenu && (!precedent || precedent.statut === 'Retenu')
                return (
                  <li key={c.id}>
                    {coupure && (
                      <div className="my-2 flex items-center gap-2 text-[10px] uppercase tracking-wider text-slate-500">
                        <span className="h-px flex-1 bg-slate-700" />
                        seuil {seuil}
                        <span className="h-px flex-1 bg-slate-700" />
                      </div>
                    )}
                    <div className="flex items-center gap-3 rounded-lg border border-slate-700 bg-slate-800/60 p-2.5">
                      <span className="w-4 text-right font-mono text-xs text-slate-500">
                        {c.score === null ? '!' : i + 1}
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-baseline justify-between gap-2">
                          <span className="truncate text-sm">{c.nom || 'Sans nom'}</span>
                          <span
                            className={`font-mono text-sm font-semibold tabular-nums ${
                              c.score === null
                                ? 'text-slate-500'
                                : retenu
                                  ? 'text-emerald-400'
                                  : 'text-rose-400'
                            }`}
                          >
                            {c.score === null ? '—' : c.score}
                          </span>
                        </div>
                        <div className="mt-1.5 h-1 overflow-hidden rounded-full bg-slate-700">
                          <div
                            className={`h-full rounded-full transition-all ${
                              retenu ? 'bg-emerald-500' : 'bg-rose-500'
                            }`}
                            style={{ width: `${Math.max(0, c.score || 0)}%` }}
                          />
                        </div>
                        {c.etat === 'echec' && (
                          <p className="mt-1 text-[10px] text-amber-400">
                            Échec technique — non évaluée, relançable
                          </p>
                        )}
                        {c.criteresManquants?.length > 0 && (
                          <p className="mt-1 text-[10px] text-amber-400">
                            {c.criteresManquants.length} critère(s) non évalué(s)
                          </p>
                        )}
                      </div>
                    </div>
                  </li>
                )
              })}
            </ol>
          )}

          <p className="pt-1 text-xs text-slate-500">
            Cet aperçu se recalcule localement pendant que vous réglez. Enregistrez pour le
            rendre définitif.
          </p>
        </aside>
      </div>
    </div>
  )
}
