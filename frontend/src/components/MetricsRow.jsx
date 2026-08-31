export default function MetricsRow({ metrics }) {
  if (!metrics) return null
  const items = [
    { label: 'Candidatures', value: metrics.total, color: 'text-white' },
    { label: 'Score moyen', value: metrics.score_moyen, color: 'text-white' },
    { label: 'Retenues', value: metrics.retenues, color: 'text-emerald-400' },
    { label: 'Sous le seuil', value: metrics.sous_seuil, color: 'text-rose-400' },
    {
      label: 'À reprendre',
      value: metrics.en_echec + metrics.en_attente + metrics.grille_incomplete,
      color: 'text-amber-400',
      aide: `${metrics.en_echec} en échec · ${metrics.en_attente} en attente · ${metrics.grille_incomplete} grille incomplète`,
    },
  ]
  return (
    <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
      {items.map((item) => (
        <div
          key={item.label}
          title={item.aide}
          className="rounded-xl border border-slate-700 bg-slate-900/80 p-4"
        >
          <p className="text-xs uppercase tracking-wide text-slate-400">{item.label}</p>
          <p className={`mt-1 text-2xl font-semibold tabular-nums ${item.color}`}>{item.value}</p>
        </div>
      ))}
    </div>
  )
}
