function initials(nom) {
  if (!nom) return '?'
  return nom
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
}

function statutBadge(statut) {
  if (statut === 'Retenu') return 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
  return 'bg-rose-900/60 text-rose-300 border border-rose-700'
}

export default function CandidateList({ candidatures, selectedId, onSelect, seuil }) {
  if (!candidatures?.length) {
    return <p className="p-4 text-sm text-slate-500">Aucune candidature pour ce filtre.</p>
  }

  return (
    <ul className="divide-y divide-slate-800">
      {candidatures.map((c, i) => {
        const evaluee = c.etat === 'evaluee'
        const retenu = c.statut === 'Retenu'
        const precedent = candidatures[i - 1]
        // Marque visuelle du seuil, entre le dernier retenu et le premier sous le seuil.
        const coupure =
          evaluee && !retenu && (!precedent || precedent.statut === 'Retenu')

        return (
          <li key={c.id}>
            {coupure && (
              <div className="flex items-center gap-2 bg-slate-900/60 px-4 py-1 text-[10px] uppercase tracking-wider text-slate-500">
                <span className="h-px flex-1 bg-slate-700" />
                seuil {seuil}
                <span className="h-px flex-1 bg-slate-700" />
              </div>
            )}
            <button
              type="button"
              onClick={() => onSelect(c)}
              className={`flex w-full items-center gap-3 p-4 text-left transition ${
                selectedId === c.id ? 'bg-slate-800/80' : 'hover:bg-slate-800/40'
              }`}
            >
              <div
                className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
                  evaluee ? 'bg-brand-600' : 'bg-slate-700 text-slate-400'
                }`}
              >
                {initials(c.nom)}
              </div>

              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{c.nom || 'Sans nom'}</p>
                <p className="truncate text-xs text-slate-400">{c.email || '—'}</p>
                <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-700">
                  <div
                    className={`h-full rounded-full ${
                      !evaluee ? 'bg-slate-600' : retenu ? 'bg-emerald-500' : 'bg-rose-500'
                    }`}
                    style={{ width: `${Math.max(0, c.score || 0)}%` }}
                  />
                </div>
                {(c.criteres_manquants?.length > 0 || c.criteres_obsoletes?.length > 0) && (
                  <p className="mt-1 text-[10px] text-amber-400">
                    {c.criteres_manquants?.length > 0 &&
                      `${c.criteres_manquants.length} critère(s) non évalué(s)`}
                    {c.criteres_manquants?.length > 0 && c.criteres_obsoletes?.length > 0 && ' · '}
                    {c.criteres_obsoletes?.length > 0 && 'consigne modifiée depuis'}
                  </p>
                )}
              </div>

              <div className="shrink-0 space-y-1 text-right">
                <span className="block font-mono text-lg font-semibold tabular-nums">
                  {evaluee ? c.score : '—'}
                </span>
                {evaluee ? (
                  <span
                    className={`inline-block rounded-full px-2 py-0.5 text-xs ${statutBadge(c.statut)}`}
                  >
                    {c.statut}
                  </span>
                ) : (
                  <span className="inline-block rounded-full border border-amber-700 bg-amber-900/60 px-2 py-0.5 text-xs text-amber-300">
                    {c.etat === 'echec' ? 'Échec' : 'En attente'}
                  </span>
                )}
              </div>
            </button>
          </li>
        )
      })}
    </ul>
  )
}
