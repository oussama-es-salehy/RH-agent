const SIZE = 220
const CENTER = SIZE / 2
const RADIUS = 80

function polar(angle, r) {
  const rad = ((angle - 90) * Math.PI) / 180
  return {
    x: CENTER + r * Math.cos(rad),
    y: CENTER + r * Math.sin(rad),
  }
}

export default function RadarChart({ scores = {} }) {
  const keys = Object.keys(scores).slice(0, 5)
  if (keys.length === 0) {
    return (
      <p className="text-sm text-slate-500 text-center py-8">Aucune compétence à afficher</p>
    )
  }

  const n = keys.length
  const step = 360 / n

  const gridLevels = [0.25, 0.5, 0.75, 1]
  const dataPoints = keys.map((k, i) => {
    const value = Math.min(100, Math.max(0, scores[k] || 0)) / 100
    return polar(i * step, RADIUS * value)
  })
  const dataPath =
    dataPoints.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ') + ' Z'

  return (
    <svg width={SIZE} height={SIZE} className="mx-auto">
      {gridLevels.map((level) => {
        const pts = Array.from({ length: n }, (_, i) => polar(i * step, RADIUS * level))
        const d = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ') + ' Z'
        return (
          <path key={level} d={d} fill="none" stroke="#334155" strokeWidth="1" />
        )
      })}
      {keys.map((k, i) => {
        const end = polar(i * step, RADIUS)
        const label = polar(i * step, RADIUS + 18)
        return (
          <g key={k}>
            <line x1={CENTER} y1={CENTER} x2={end.x} y2={end.y} stroke="#475569" />
            <text
              x={label.x}
              y={label.y}
              textAnchor="middle"
              dominantBaseline="middle"
              className="fill-slate-400 text-[9px]"
            >
              {k.length > 10 ? `${k.slice(0, 8)}…` : k}
            </text>
          </g>
        )
      })}
      <path d={dataPath} fill="rgba(99,102,241,0.35)" stroke="#6366f1" strokeWidth="2" />
    </svg>
  )
}
