import { useMemo, useState } from 'react'
import CandidateList from './CandidateList'
import FilterBar, { filterCandidates } from './FilterBar'
import MetricsRow from './MetricsRow'
import RadarChart from './RadarChart'
import SkillBars from './SkillBars'

function statutBadge(statut) {
  if (statut === 'Qualifié') return 'bg-emerald-900/60 text-emerald-300 border-emerald-700'
  if (statut === 'À revoir') return 'bg-amber-900/60 text-amber-300 border-amber-700'
  return 'bg-rose-900/60 text-rose-300 border-rose-700'
}

export default function Dashboard({ data, jobId }) {
  const [filter, setFilter] = useState('all')
  const [selected, setSelected] = useState(null)

  const filtered = useMemo(
    () => filterCandidates(data?.candidates, filter),
    [data?.candidates, filter],
  )

  const exportCsv = () => {
    window.open(`/api/jobs/${jobId}/export`, '_blank')
  }

  // Scores à afficher dans le radar/barres : priorité aux scores_criteres, sinon scores_domaines
  const scoreData = selected
    ? selected.scores_criteres || selected.scores_domaines || {}
    : {}

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold">{data?.job?.title || 'Résultats'}</h2>
          <p className="text-sm text-slate-400">Classement et analyse détaillée par critères pondérés</p>
        </div>
        <button
          type="button"
          onClick={exportCsv}
          className="rounded-lg border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800"
        >
          Export CSV
        </button>
      </div>

      <MetricsRow metrics={data?.metrics} />
      <FilterBar active={filter} onChange={setFilter} />

      <div className="grid lg:grid-cols-5 gap-6 rounded-xl border border-slate-700 overflow-hidden bg-slate-900/50">
        <div className="lg:col-span-2 border-r border-slate-700 max-h-[600px] overflow-y-auto">
          <CandidateList
            candidates={filtered}
            selectedId={selected?.id}
            onSelect={setSelected}
          />
        </div>
        <div className="lg:col-span-3 p-6">
          {selected ? (
            <div className="space-y-5">
              {/* En-tête candidat */}
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h3 className="text-lg font-semibold">{selected.name}</h3>
                  <p className="text-sm text-slate-400">
                    {selected.email && <span>{selected.email} · </span>}
                    {selected.annees_experience && (
                      <span>{selected.annees_experience} ans d'expérience · </span>
                    )}
                    {selected.dernier_diplome && <span>{selected.dernier_diplome}</span>}
                  </p>
                </div>
                <div className="text-right shrink-0">
                  {selected.statut && (
                    <span
                      className={`inline-block text-xs px-3 py-1 rounded-full border ${statutBadge(selected.statut)}`}
                    >
                      {selected.statut}
                    </span>
                  )}
                  <p className="text-2xl font-bold mt-1">{selected.score_global}/100</p>
                  <p className="text-xs text-slate-400">{selected.recommandation} · {selected.tag}</p>
                </div>
              </div>

              {/* Pondérations appliquées */}
              {selected.ponderations_appliquees &&
                Object.keys(selected.ponderations_appliquees).length > 0 && (
                  <div className="rounded-lg bg-slate-800/40 border border-slate-700 p-3">
                    <p className="text-xs uppercase text-slate-500 mb-2">
                      Critères pondérés (offre : {data?.job?.title || '—'})
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(selected.ponderations_appliquees).map(([k, w]) => (
                        <span
                          key={k}
                          className="text-xs bg-slate-700 text-slate-300 px-2 py-0.5 rounded"
                        >
                          {k.replace(/_/g, ' ')} · <strong>{w}%</strong>
                        </span>
                      ))}
                    </div>
                  </div>
                )}

              {/* Radar + Barres par critère */}
              <div className="grid md:grid-cols-2 gap-6">
                <RadarChart scores={scoreData} />
                <SkillBars scores={scoreData} />
              </div>

              {/* Justification IA */}
              {(selected.justification || selected.summary) && (
                <div className="rounded-lg bg-slate-800/60 p-4 text-sm text-slate-300 leading-relaxed border-l-2 border-brand-500">
                  <p className="text-xs uppercase text-slate-500 mb-2">Analyse IA</p>
                  {selected.justification || selected.summary}
                </div>
              )}

              {/* Points forts / faibles */}
              {(selected.points_forts?.length > 0 || selected.points_faibles?.length > 0) && (
                <div className="grid md:grid-cols-2 gap-4 text-sm">
                  {selected.points_forts?.length > 0 && (
                    <div>
                      <p className="text-emerald-400 text-xs uppercase mb-2">Points forts</p>
                      <ul className="list-disc list-inside text-slate-300 space-y-1">
                        {selected.points_forts.map((p) => (
                          <li key={p}>{p}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {selected.points_faibles?.length > 0 && (
                    <div>
                      <p className="text-rose-400 text-xs uppercase mb-2">Points faibles</p>
                      <ul className="list-disc list-inside text-slate-300 space-y-1">
                        {selected.points_faibles.map((p) => (
                          <li key={p}>{p}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* Compétences détectées */}
              {selected.competences_detectees?.length > 0 && (
                <div>
                  <p className="text-xs uppercase text-slate-500 mb-2">Compétences détectées</p>
                  <div className="flex flex-wrap gap-2">
                    {selected.competences_detectees.map((comp) => (
                      <span
                        key={comp}
                        className="text-xs bg-slate-800 border border-slate-600 text-slate-300 px-2 py-0.5 rounded"
                      >
                        {comp}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Langues */}
              {selected.langues_detectees?.length > 0 && (
                <div>
                  <p className="text-xs uppercase text-slate-500 mb-2">Langues</p>
                  <div className="flex flex-wrap gap-2">
                    {selected.langues_detectees.map((lang) => (
                      <span
                        key={lang}
                        className="text-xs bg-blue-900/50 border border-blue-700 text-blue-300 px-2 py-0.5 rounded"
                      >
                        {lang}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Indicateur fallback */}
              {selected.fallback_mode && (
                <div className="rounded-lg bg-amber-900/20 border border-amber-700/40 p-3 text-xs text-amber-400">
                  ⚠️ Analyse heuristique locale (LLM indisponible) — résultats approximatifs
                </div>
              )}
            </div>
          ) : (
            <p className="text-slate-500 text-center py-16">
              Sélectionnez un candidat pour voir le détail
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
