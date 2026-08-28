function scoreColor(score) {
  if (score >= 70) return 'from-emerald-500 to-emerald-600'
  if (score >= 50) return 'from-amber-500 to-amber-600'
  return 'from-rose-500 to-rose-600'
}

function statutBadge(statut) {
  if (statut === 'Qualifié')
    return 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
  if (statut === 'À revoir')
    return 'bg-amber-900/60 text-amber-300 border border-amber-700'
  return 'bg-rose-900/60 text-rose-300 border border-rose-700'
}

function initials(name) {
  if (!name) return '?'
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
}

export default function CandidateList({ candidates, selectedId, onSelect }) {
  if (!candidates?.length) {
    return <p className="text-slate-500 text-sm p-4">Aucun candidat pour ce filtre.</p>
  }

  return (
    <ul className="divide-y divide-slate-800">
      {candidates.map((c) => {
        const score = c.score_global || 0
        const active = selectedId === c.id
        return (
          <li key={c.id}>
            <button
              type="button"
              onClick={() => onSelect(c)}
              className={`w-full flex items-center gap-3 p-4 text-left transition ${
                active ? 'bg-slate-800/80' : 'hover:bg-slate-800/40'
              }`}
            >
              <div className="w-10 h-10 rounded-full bg-brand-600 flex items-center justify-center text-sm font-bold shrink-0">
                {initials(c.name)}
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium truncate">{c.name || 'Sans nom'}</p>
                <p className="text-xs text-slate-400 truncate">
                  {c.annees_experience ? `${c.annees_experience} ans exp.` : ''}
                  {c.dernier_diplome ? ` · ${c.dernier_diplome}` : ''}
                  {!c.annees_experience && !c.dernier_diplome ? (c.email || '—') : ''}
                </p>
                <div className="mt-2 h-1.5 rounded-full bg-slate-700 overflow-hidden">
                  <div
                    className={`h-full rounded-full bg-gradient-to-r ${scoreColor(score)}`}
                    style={{ width: `${score}%` }}
                  />
                </div>
              </div>
              <div className="text-right shrink-0 space-y-1">
                <span className="text-lg font-semibold block">{score}/100</span>
                {c.statut && (
                  <span
                    className={`inline-block text-xs px-2 py-0.5 rounded-full ${statutBadge(c.statut)}`}
                  >
                    {c.statut}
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
