export default function MetricsRow({ overview }) {
  const strongBuys = Number(overview?.strong_buys ?? 0)
  const items = [
    ['Tracked Equities', overview?.tracked_equities ?? '—'],
    ['Countries', overview?.countries ?? '—'],
    ['Strong Buys', strongBuys > 0 ? strongBuys : '—'],
    ['Average Score', overview?.average_score ?? '—'],
  ]

  return (
    <div className="grid grid-cols-4 gap-4">
      {items.map(([label, value], idx) => (
        <div key={label} className={`metric-tile rounded-[22px] border p-5 ${idx===0 ? 'border-cyan-400/20 bg-[linear-gradient(180deg,rgba(4,18,34,0.98),rgba(8,16,28,0.94))]' : 'border-white/10 bg-[linear-gradient(180deg,rgba(5,13,23,0.98),rgba(7,13,22,0.94))]'}`}>
          <div className="text-xs uppercase tracking-[0.24em] text-slate-400">{label}</div>
          <div className="mt-2 text-5xl font-bold text-white">{value}</div>
        </div>
      ))}
    </div>
  )
}
