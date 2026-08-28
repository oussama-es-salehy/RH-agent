export default function MetricsRow({ metrics }) {
  if (!metrics) return null
  const items = [
    { label: 'CVs analysés', value: metrics.total, color: 'text-white' },
    { label: 'Score moyen', value: `${metrics.score_moyen}%`, color: 'text-white' },
    {
      label: 'Qualifiés',
      value: metrics.qualifies ?? metrics.compatibles ?? 0,
      color: 'text-emerald-400',
    },
    {
      label: 'À revoir',
      value: metrics.a_revoir ?? '—',
      color: 'text-amber-400',
    },
    {
      label: 'Rejetés',
      value: metrics.rejetes ?? metrics.a_rejeter ?? 0,
      color: 'text-rose-400',
    },
  ]
  return (
    <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
      {items.map((item) => (
        <div
          key={item.label}
          className="rounded-xl border border-slate-700 bg-slate-900/80 p-4"
        >
          <p className="text-xs uppercase tracking-wide text-slate-400">{item.label}</p>
          <p className={`mt-1 text-2xl font-semibold ${item.color}`}>{item.value}</p>
        </div>
      ))}
    </div>
  )
}
