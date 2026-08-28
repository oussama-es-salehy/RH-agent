function barColor(score) {
  if (score >= 75) return 'bg-emerald-500'
  if (score >= 50) return 'bg-amber-500'
  return 'bg-rose-500'
}

export default function SkillBars({ scores = {} }) {
  const entries = Object.entries(scores)
  if (entries.length === 0) {
    return <p className="text-sm text-slate-500">Pas de scores par domaine</p>
  }
  return (
    <div className="space-y-3">
      {entries.map(([skill, score]) => (
        <div key={skill}>
          <div className="flex justify-between text-sm mb-1">
            <span className="text-slate-300">{skill}</span>
            <span className="text-slate-400">{score}%</span>
          </div>
          <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
            <div
              className={`h-full rounded-full transition-all ${barColor(score)}`}
              style={{ width: `${Math.min(100, score)}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  )
}
