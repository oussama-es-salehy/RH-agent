const FILTERS = [
  { id: 'all', label: 'Tous' },
  { id: 'Qualifié', label: '✅ Qualifié' },
  { id: 'À revoir', label: '⚠️ À revoir' },
  { id: 'Rejeté', label: '❌ Rejeté' },
]

export function filterCandidates(candidates, filter) {
  if (!candidates) return []
  if (filter === 'all') return candidates
  // Filtrage par statut pondéré (Qualifié / À revoir / Rejeté)
  return candidates.filter((c) => c.statut === filter)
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
