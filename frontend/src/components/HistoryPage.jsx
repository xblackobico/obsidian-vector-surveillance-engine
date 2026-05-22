import { useMemo, useState } from 'react'
import { Activity, AlertCircle, CheckCircle2, Clock3, Filter } from 'lucide-react'

function pill(status) {
  return status === 'ok'
    ? 'border-emerald-400/20 bg-emerald-500/10 text-emerald-200'
    : 'border-amber-400/20 bg-amber-500/10 text-amber-200'
}

function labelFor(item) {
  if (item.title) return item.title
  return `${item.event_type} • ${item.action}`
}

function describe(item) {
  const parts = []
  if (item.ticker) parts.push(item.ticker)
  if (item.page_source) parts.push(item.page_source)
  if (item.reason) parts.push(item.reason)
  return parts.join(' • ') || 'Activity recorded'
}

export default function HistoryPage({ history, filters, setFilters }) {
  const [localTicker, setLocalTicker] = useState(filters.ticker || '')
  const summary = history?.summary || {}
  const eventTypes = summary.event_types || []
  const items = history?.items || []

  const topTypes = useMemo(() => eventTypes.slice(0, 6), [eventTypes])

  const applyTicker = () => setFilters((prev) => ({ ...prev, ticker: localTicker.trim().toUpperCase() }))
  const clearFilters = () => {
    setLocalTicker('')
    setFilters({ event_type: '', ticker: '', action: '', page_source: '' })
  }

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-12 gap-5">
        <section className="col-span-8 panel overflow-hidden">
          <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
            <div>
              <div className="text-[11px] uppercase tracking-[0.22em] text-slate-500">Activity Center</div>
              <div className="mt-1 text-xl font-semibold text-white">System History</div>
            </div>
            <div className="rounded-xl border border-cyan-400/15 bg-cyan-500/10 px-3 py-2 text-sm text-cyan-200">Last event {summary.last_event_time || '—'}</div>
          </div>
          <div className="grid grid-cols-4 gap-4 p-5">
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-2 text-slate-400"><Activity size={16} /> Total Events</div>
              <div className="mt-3 text-3xl font-semibold text-white">{summary.total_events || 0}</div>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-2 text-slate-400"><AlertCircle size={16} /> Recent Issues</div>
              <div className="mt-3 text-3xl font-semibold text-white">{summary.recent_failures || 0}</div>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-2 text-slate-400"><CheckCircle2 size={16} /> Healthy Events</div>
              <div className="mt-3 text-3xl font-semibold text-white">{Math.max((summary.total_events || 0) - (summary.recent_failures || 0), 0)}</div>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-2 text-slate-400"><Clock3 size={16} /> Event Types</div>
              <div className="mt-3 text-3xl font-semibold text-white">{eventTypes.length}</div>
            </div>
          </div>
        </section>
        <section className="col-span-4 panel overflow-hidden">
          <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
            <div className="text-lg font-semibold text-white">Filters</div>
            <Filter size={16} className="text-slate-400" />
          </div>
          <div className="space-y-3 p-5">
            <select className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" value={filters.event_type} onChange={(e) => setFilters((prev) => ({ ...prev, event_type: e.target.value }))}>
              <option value="">All event types</option>
              {eventTypes.map((item) => <option key={item.event_type} value={item.event_type}>{item.event_type} ({item.count})</option>)}
            </select>
            <select className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" value={filters.page_source} onChange={(e) => setFilters((prev) => ({ ...prev, page_source: e.target.value }))}>
              <option value="">All pages</option>
              {['watchlist', 'alerts', 'research', 'portfolio', 'scheduler'].map((value) => <option key={value} value={value}>{value}</option>)}
            </select>
            <input className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Ticker" value={localTicker} onChange={(e) => setLocalTicker(e.target.value)} />
            <div className="flex items-center gap-3">
              <button className="rounded-xl bg-cyan-500 px-4 py-3 font-semibold text-slate-950" onClick={applyTicker}>Apply</button>
              <button className="rounded-xl border border-white/10 px-4 py-3 text-slate-300 hover:bg-white/10" onClick={clearFilters}>Clear</button>
            </div>
          </div>
        </section>
      </div>

      <div className="grid grid-cols-12 gap-5">
        <section className="col-span-4 panel overflow-hidden">
          <div className="border-b border-white/10 px-5 py-4 text-lg font-semibold text-white">Event Mix</div>
          <div className="space-y-3 p-5">
            {topTypes.map((item) => (
              <div key={item.event_type} className="rounded-xl border border-white/10 bg-white/5 p-3">
                <div className="flex items-center justify-between gap-3">
                  <div className="font-medium text-white">{item.event_type}</div>
                  <div className="text-cyan-300">{item.count}</div>
                </div>
              </div>
            ))}
            {!topTypes.length && <div className="text-sm text-slate-400">No activity has been recorded yet.</div>}
          </div>
        </section>
        <section className="col-span-8 panel overflow-hidden">
          <div className="border-b border-white/10 px-5 py-4 text-lg font-semibold text-white">Timeline</div>
          <div className="max-h-[760px] space-y-3 overflow-auto p-5">
            {items.map((item) => (
              <div key={item.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <div className="font-semibold text-white">{labelFor(item)}</div>
                      <div className={`rounded-full border px-2 py-1 text-xs ${pill(item.status)}`}>{item.status || 'ok'}</div>
                      {item.ticker && <div className="rounded-full border border-white/10 px-2 py-1 text-xs text-slate-300">{item.ticker}</div>}
                    </div>
                    <div className="mt-2 text-sm text-slate-400">{describe(item)}</div>
                    {item.new_value && <div className="mt-3 rounded-xl border border-white/10 bg-[#0b1018] px-3 py-3 text-xs text-slate-300">New: {JSON.stringify(item.new_value)}</div>}
                    {!item.new_value && item.old_value && <div className="mt-3 rounded-xl border border-white/10 bg-[#0b1018] px-3 py-3 text-xs text-slate-300">Previous: {JSON.stringify(item.old_value)}</div>}
                  </div>
                  <div className="text-right text-xs text-slate-500">
                    <div>{item.event_time || '—'}</div>
                    <div className="mt-1 uppercase tracking-[0.18em]">{item.action}</div>
                  </div>
                </div>
              </div>
            ))}
            {!items.length && <div className="text-sm text-slate-400">No history matched the current filters.</div>}
          </div>
        </section>
      </div>
    </div>
  )
}
