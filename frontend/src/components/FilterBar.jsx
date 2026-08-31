const FILTERS = [
  { id: 'all', label: 'Toutes' },
  { id: 'Retenu', label: '✅ Retenues' },
  { id: 'Sous le seuil', label: '⬇️ Sous le seuil' },
  { id: 'incomplete', label: '⚠️ Grille incomplète' },
  { id: 'echec', label: '⏻ En échec' },
]

/**
 * Un filtre n'est qu'une vue : rien n'est jamais retiré du jeu de données,
 * y compris un dossier sous le seuil ou une évaluation en panne.
 */
export function filterCandidates(candidatures, filtre) {
  if (!candidatures) return []
  if (filtre === 'all') return candidatures
  if (filtre === 'echec') return candidatures.filter((c) => c.etat === 'echec')
  if (filtre === 'incomplete')
    return candidatures.filter((c) => (c.criteres_manquants || []).length > 0)
  return candidatures.filter((c) => c.statut === filtre)
}

export default function FilterBar({ active, onChange }) {
  return (
    <div className="flex flex-wrap gap-2">
      {FILTERS.map((f) => (
        <button
          key={f.id}
          type="button"
          onClick={() => onChange(f.id)}
          className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
            active === f.id
              ? 'bg-brand-600 text-white'
              : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
          }`}
        >
          {f.label}
        </button>
      ))}
    </div>
  )
}
