import { useEffect, useMemo, useState } from 'react'
import CandidateList from './CandidateList'
import FilterBar, { filterCandidates } from './FilterBar'
import MetricsRow from './MetricsRow'
import RadarChart from './RadarChart'
import { getFiche } from '../hooks/useAnalysis'

function statutBadge(statut) {
  if (statut === 'Retenu') return 'bg-emerald-900/60 text-emerald-300 border-emerald-700'
  return 'bg-rose-900/60 text-rose-300 border-rose-700'
}

/** Décomposition d'une note : d'où viennent les points, critère par critère. */
function Decomposition({ fiche, seuil }) {
  const c = fiche.candidature
  const retenu = c.statut === 'Retenu'

  if (c.etat !== 'evaluee') {
    return (
      <div className="space-y-3 rounded-lg border border-amber-700/40 bg-amber-900/10 p-4">
        <h4 className="font-semibold text-amber-300">
          {c.etat === 'echec' ? 'Évaluation en échec — reprise possible' : 'En attente d’évaluation'}
        </h4>
        {c.derniere_erreur && <p className="text-sm text-slate-300">{c.derniere_erreur}</p>}
        <p className="text-sm text-slate-400">
          Aucun jugement n’a été porté sur ce candidat : ce n’est pas un refus. Le lot a continué
          et le texte du CV est conservé, la reprise ne demande aucun nouvel envoi de fichier.
        </p>
        <p className="font-mono text-xs text-slate-500">
          état = {c.etat} · {c.tentatives} tentative(s)
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[560px] border-collapse text-sm">
          <thead>
            <tr>
              {['Critère', 'Note', 'Poids', 'Apporte', 'Justification'].map((h, i) => (
                <th
                  key={h}
                  className={`border-b border-slate-700 pb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500 ${
                    i > 0 && i < 4 ? 'text-right' : 'text-left'
                  } px-2`}
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {c.detail.map((d) => (
              <tr key={d.cle} className={d.note === null ? 'text-amber-400' : ''}>
                <td className="border-b border-slate-800 px-2 py-3 font-medium">
                  {d.libelle}
                  {d.obsolete && (
                    <span className="ml-2 rounded border border-amber-700 px-1.5 text-[10px] text-amber-400">
                      consigne modifiée
                    </span>
                  )}
                </td>
                <td className="border-b border-slate-800 px-2 py-3 text-right font-mono tabular-nums">
                  {d.note === null ? '—' : `${d.note} / 100`}
                </td>
                <td className="border-b border-slate-800 px-2 py-3 text-right font-mono tabular-nums text-slate-400">
                  {d.pourcentage} %
                </td>
                <td className="border-b border-slate-800 px-2 py-3 text-right font-mono tabular-nums">
                  {d.apport === null ? '—' : d.apport}
                </td>
                <td className="border-b border-slate-800 px-2 py-3 text-xs leading-relaxed text-slate-400">
                  {d.justification ||
                    'Critère ajouté après l’évaluation de cette candidature — en attente de réévaluation.'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-wider text-slate-500">
            Somme des apports
            {c.criteres_manquants?.length > 0 && ' — sur les critères évalués'}
          </p>
          <p
            className={`font-mono text-3xl font-semibold tabular-nums ${
              retenu ? 'text-emerald-400' : 'text-rose-400'
            }`}
          >
            {c.score} / 100
          </p>
        </div>
        <div className="text-right">
          <span
            className={`inline-block rounded-full border px-3 py-1 text-xs ${statutBadge(c.statut)}`}
          >
            {c.statut}
          </span>
          <p className="mt-1 text-xs text-slate-500">Seuil de l’offre : {seuil}/100</p>
        </div>
      </div>

      {!retenu && (
        <p className="text-xs text-slate-500">
          Ce dossier est sous le seuil. Il reste dans le classement, entièrement consultable, et
          n’est jamais supprimé automatiquement.
        </p>
      )}

      {c.criteres_archives?.length > 0 && (
        <div className="rounded-lg border border-slate-700 bg-slate-800/40 p-3">
          <p className="mb-2 text-xs uppercase tracking-wider text-slate-500">
            Critères retirés de la grille — hors calcul, conservés pour l’historique
          </p>
          <ul className="space-y-1 text-xs text-slate-400">
            {c.criteres_archives.map((a) => (
              <li key={a.cle}>
                <span className="font-medium text-slate-300">{a.libelle}</span> — {a.note}/100 ·{' '}
                {a.justification}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

export default function Dashboard({ data, jobId, onConfigurerGrille, onReevaluer }) {
  const [filtre, setFiltre] = useState('all')
  const [selectionId, setSelectionId] = useState(null)
  const [fiche, setFiche] = useState(null)

  const filtrees = useMemo(
    () => filterCandidates(data?.candidatures, filtre),
    [data?.candidatures, filtre],
  )

  useEffect(() => {
    if (!selectionId) {
      setFiche(null)
      return
    }
    let annule = false
    getFiche(jobId, selectionId)
      .then((f) => !annule && setFiche(f))
      .catch(() => !annule && setFiche(null))
    return () => {
      annule = true
    }
  }, [jobId, selectionId, data])

  const scoresRadar = useMemo(() => {
    if (!fiche) return {}
    return Object.fromEntries(
      fiche.candidature.detail
        .filter((d) => d.note !== null)
        .map((d) => [d.libelle, d.note]),
    )
  }, [fiche])

  const aReprendre =
    (data?.metrics?.en_echec || 0) +
    (data?.metrics?.en_attente || 0) +
    (data?.metrics?.grille_incomplete || 0)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold">{data?.job?.title || 'Classement'}</h2>
          <p className="text-sm text-slate-400">
            Score recalculé à la lecture depuis les notes par critère et les poids courants.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={onConfigurerGrille}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium hover:bg-brand-700"
          >
            Configurer la grille
          </button>
          <button
            type="button"
            onClick={() => window.open(`/api/jobs/${jobId}/export`, '_blank')}
            className="rounded-lg border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800"
          >
            Export CSV
          </button>
        </div>
      </div>

      <MetricsRow metrics={data?.metrics} />

      {aReprendre > 0 && (
        <div className="flex flex-wrap items-center gap-3 rounded-lg border border-amber-700/50 bg-amber-900/20 p-4 text-sm text-amber-300">
          <span>
            {aReprendre} candidature(s) à reprendre — évaluation en échec, en attente, ou critère
            ajouté depuis. Aucune n’a été perdue.
          </span>
          <button
            type="button"
            onClick={onReevaluer}
            className="ml-auto rounded-lg border border-amber-500 px-3 py-1.5 text-xs font-medium hover:bg-amber-500/10"
          >
            Reprendre ({aReprendre} appels)
          </button>
        </div>
      )}

      <FilterBar active={filtre} onChange={setFiltre} />

      <div className="grid gap-6 overflow-hidden rounded-xl border border-slate-700 bg-slate-900/50 lg:grid-cols-5">
        <div className="max-h-[640px] overflow-y-auto border-slate-700 lg:col-span-2 lg:border-r">
          <CandidateList
            candidatures={filtrees}
            selectedId={selectionId}
            onSelect={(c) => setSelectionId(c.id)}
            seuil={data?.seuil}
          />
        </div>

        <div className="p-6 lg:col-span-3">
          {!fiche ? (
            <p className="py-16 text-center text-slate-500">
              Sélectionnez une candidature pour voir le détail de sa note.
            </p>
          ) : (
            <div className="space-y-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h3 className="text-lg font-semibold">
                    {fiche.candidature.nom || 'Sans nom'}
                  </h3>
                  <p className="text-sm text-slate-400">
                    {fiche.candidature.email}
                    {fiche.candidature.telephone && ` · ${fiche.candidature.telephone}`}
                  </p>
                  {fiche.candidature.canaux?.length > 1 && (
                    <p className="mt-1 text-xs text-slate-500">
                      Reçue {fiche.candidature.canaux.length} fois — dédoublonnée, une seule
                      candidature conservée pour cette offre.
                    </p>
                  )}
                </div>
              </div>

              <Decomposition fiche={fiche} seuil={fiche.seuil} />

              {Object.keys(scoresRadar).length >= 3 && (
                <div className="border-t border-slate-800 pt-4">
                  <RadarChart scores={scoresRadar} />
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
