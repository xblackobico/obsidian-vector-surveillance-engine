import { useEffect, useMemo, useState } from 'react'
import { CalendarDays, Edit3, ExternalLink, Search, Trash2 } from 'lucide-react'
import Header from '../layout/Header'
import Sidebar from '../layout/Sidebar'
import MetricsRow from '../components/MetricsRow'
import ScreenerTable from '../components/ScreenerTable'
import DeepDivePanel from '../components/DeepDivePanel'
import LoadingSplash from '../components/LoadingSplash'
import TickerLogo from '../components/TickerLogo'
import PortfolioPage from '../components/PortfolioPage'
import HistoryPage from '../components/HistoryPage'
import { displaySignal, signalClassName, signalTextClass } from '../utils/signalUtils'
import {
  addWatchlist,
  createAlertRule,
  fetchHistory,
  createResearchNote,
  deleteAlertRule,
  deleteResearchNote,
  fetchAlerts,
  fetchCalendar,
  fetchFilters,
  fetchOverview,
  fetchResearchNotes,
  fetchReview,
  fetchSectorStocks,
  fetchSectors,
  fetchStockDetail,
  fetchStocks,
  fetchWatchlist,
  removeWatchlist,
  updateAlertRule,
  updateResearchNote,
  fetchPortfolio,
  createPortfolioTrade,
  updatePortfolioTrade,
  deletePortfolioTrade,
} from '../services/api'

function SectionHeader({ title, right }) {
  return <div className="flex items-center justify-between border-b border-white/10 bg-black px-5 py-3 text-base font-bold text-white"><span>{title}</span>{right}</div>
}

function formatMoney(value) {
  if (value == null || Number.isNaN(Number(value))) return '—'
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 2 }).format(Number(value))
}

function formatMarketCap(value) {
  if (value == null || Number.isNaN(Number(value))) return '—'
  const n = Number(value)
  if (Math.abs(n) >= 1e12) return `${(n / 1e12).toFixed(2)}T`
  if (Math.abs(n) >= 1e9) return `${(n / 1e9).toFixed(2)}B`
  if (Math.abs(n) >= 1e6) return `${(n / 1e6).toFixed(2)}M`
  return n.toLocaleString('en-US')
}

function SearchableTickerField({ id, rows, value, onChange, placeholder = 'Search ticker from watchlist' }) {
  return (
    <div className="space-y-2">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
        <input
          list={id}
          className="w-full rounded-xl border border-white/10 bg-[#0f1520] py-3 pl-10 pr-3 text-white outline-none placeholder:text-slate-500"
          placeholder={placeholder}
          value={value}
          onChange={(e) => onChange(e.target.value.toUpperCase())}
        />
      </div>
      <datalist id={id}>
        {rows.map((row) => (
          <option key={row.ticker} value={row.ticker}>{`${row.ticker} • ${row.company_name}`}</option>
        ))}
      </datalist>
    </div>
  )
}

function OverviewPage({ overview, filters, query, setQuery, stocks, selectedTicker, setSelectedTicker, detail, watchlist, toggleWatchlist, loadingStocks }) {
  return (
    <div className="grid grid-cols-12 gap-5">
      <section className="col-span-7 space-y-4">
        <MetricsRow overview={overview} />
        <div className="rounded-2xl border border-white/10 bg-[linear-gradient(180deg,rgba(8,15,24,0.98),rgba(8,13,22,0.94))] px-4 py-3 text-sm text-slate-300">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <span><span className="text-slate-500">Coverage</span> {overview?.priced_tickers ?? '—'} / {overview?.tracked_equities ?? '—'} priced ({overview?.price_coverage_pct ?? '—'}%)</span>
            <span><span className="text-slate-500">Prices</span> {overview?.latest_price_date || '—'}</span>
            <span><span className="text-slate-500">Scores</span> {overview?.latest_score_date || '—'}</span>
            <span><span className="text-slate-500">Forecasts</span> {overview?.latest_forecast_date || '—'}</span>
            <span><span className="text-slate-500">Macro</span> {overview?.latest_macro_date || '—'}</span>
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs uppercase tracking-[0.16em] text-slate-500">
            <span>Prices {overview?.refresh_plan?.prices || '—'}</span>
            <span>Scores {overview?.refresh_plan?.scores || '—'}</span>
            <span>Forecasts {overview?.refresh_plan?.forecasts || '—'}</span>
            <span>Macro {overview?.refresh_plan?.macro || '—'}</span>
          </div>
        </div>
        <div className="panel p-4">
          <div className="mb-4 text-base font-bold uppercase tracking-[0.2em] text-slate-400">Market Filters</div>
          <div className="grid grid-cols-5 gap-3">
            <input className="rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white outline-none" placeholder="Search ticker or company" value={query.search} onChange={e => setQuery({ ...query, search: e.target.value })} />
            <select className="rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" value={query.country} onChange={e => setQuery({ ...query, country: e.target.value })}><option value="">All Countries</option>{filters.countries.map(v => <option key={v}>{v}</option>)}</select>
            <select className="rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" value={query.region} onChange={e => setQuery({ ...query, region: e.target.value })}><option value="">All Regions</option>{filters.regions.map(v => <option key={v}>{v}</option>)}</select>
            <select className="rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" value={query.development_class} onChange={e => setQuery({ ...query, development_class: e.target.value })}><option value="">All Classes</option>{filters.development_classes.map(v => <option key={v}>{v}</option>)}</select>
            <select className="rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" value={query.sector} onChange={e => setQuery({ ...query, sector: e.target.value })}><option value="">All Sectors</option>{filters.sectors.map(v => <option key={v}>{v}</option>)}</select>
          </div>
          <div className="mt-3 flex items-center gap-3">
            <div className="w-full">
              <input type="range" min="0" max="100" value={query.min_score} onChange={e => setQuery({ ...query, min_score: Number(e.target.value) })} className="w-full" />
              <div className="text-sm text-slate-400">Minimum Score: {query.min_score}</div>
            </div>
            {loadingStocks && <div className="text-sm text-cyan-300">Loading…</div>}
          </div>
        </div>
        <ScreenerTable title="Top Opportunities" rows={stocks} selectedTicker={selectedTicker} onSelect={setSelectedTicker} watchlist={watchlist} onToggleWatchlist={toggleWatchlist} />
      </section>
      <section className="col-span-5 space-y-4">
        <DeepDivePanel detail={detail} compact />
        <div className="panel overflow-hidden">
          <SectionHeader title="Regional Opportunity View" right={<span className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Click to filter</span>} />
          <div className="max-h-[360px] space-y-3 overflow-auto p-4">
            {(overview?.regional_opportunity || []).map((r, idx) => (
              <button key={r.region} type="button" onClick={() => setQuery((current) => ({ ...current, region: r.region === 'Unknown' ? '' : r.region }))} className={`flex w-full items-center justify-between rounded-xl border px-3 py-3 text-left transition hover:bg-white/10 ${idx < 3 ? 'border-emerald-400/15 bg-emerald-500/8' : 'border-white/10 bg-white/5'}`}>
                <div>
                  <div className="font-medium text-white">{r.region}</div>
                  <div className="text-xs text-slate-400">{r.stock_count} tracked names</div>
                </div>
                <div className="text-right">
                  <div className="text-cyan-300">{r.avg_score}</div>
                  <div className="text-[11px] uppercase tracking-[0.16em] text-slate-500">Load</div>
                </div>
              </button>
            ))}
          </div>
        </div>
      </section>
    </div>
  )
}

function InstitutionalCalendarPanel({ calendar }) {
  return (
    <div className="panel overflow-hidden">
      <SectionHeader title="Market Calendar & News Watch" right={<span className="rounded-full border border-cyan-400/20 bg-cyan-500/10 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-cyan-200">Institutional View</span>} />
      <div className="p-4 space-y-3">
        {(calendar?.items || []).map((item, idx) => {
          const CardTag = item.url ? 'a' : 'div'
          const props = item.url ? { href: item.url, target: '_blank', rel: 'noreferrer' } : {}
          return (
            <CardTag key={idx} {...props} className="grid grid-cols-[96px_1fr] gap-4 rounded-2xl border border-white/10 bg-[linear-gradient(180deg,rgba(11,16,24,0.95),rgba(9,14,22,0.9))] p-4 transition hover:border-cyan-400/25 hover:bg-white/[0.06]">
              <div className="rounded-2xl border border-white/10 bg-[#0d1723] p-3 text-center">
                <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Date</div>
                <div className="mt-2 text-sm font-semibold text-white">{item.date}</div>
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-300">{item.category}</span>
                  {item.source && <span className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{item.source}</span>}
                </div>
                <div className="mt-2 flex items-center gap-2 font-semibold text-white">{item.title}{item.url && <ExternalLink size={14} className="text-cyan-300" />}</div>
                <div className="mt-1 text-sm leading-6 text-slate-400">{item.detail}</div>
              </div>
            </CardTag>
          )
        })}
        {!calendar?.items?.length && <div className="text-slate-400">No calendar intelligence loaded yet.</div>}
      </div>
    </div>
  )
}

function WatchlistPage({ watchlistRows, selectedTicker, setSelectedTicker, toggleWatchlist, review, calendar }) {
  const summaryRows = review?.summary
    ? [
        ['Current Price', review.summary.current_price != null ? formatMoney(review.summary.current_price) : '—'],
        ['Market Cap', formatMarketCap(review.summary.market_cap)],
        ['Opportunity Score', review.summary.opportunity_score != null ? Number(review.summary.opportunity_score).toFixed(1) : '—'],
        ['Signal', displaySignal(review.summary)],
        ['Valuation Score', review.summary.valuation_score ?? '—'],
        ['Growth Score', review.summary.growth_score ?? '—'],
        ['Momentum Score', review.summary.momentum_score ?? '—'],
        ['Quality Score', review.summary.quality_score ?? '—'],
        ['Policy Score', review.summary.policy_score ?? '—'],
        ['Risk Score', review.summary.risk_score ?? '—'],
      ]
    : []

  return (
    <div className="grid grid-cols-12 gap-5">
      <section className="col-span-7">
        <ScreenerTable title="Watchlist" rows={watchlistRows} selectedTicker={selectedTicker} onSelect={setSelectedTicker} watchlist={watchlistRows.map(r => r.ticker)} onToggleWatchlist={toggleWatchlist} />
      </section>
      <section className="col-span-5 space-y-4">
        <div className="panel overflow-hidden">
          <SectionHeader title="Review" />
          <div className="p-5 space-y-4">
            {review ? <>
              <div className="flex items-center gap-3">
                <TickerLogo ticker={review.ticker} companyName={review.company_name} logoUrl={review.logo_url} size={28} />
                <div>
                  <div className="text-xl font-bold text-white">{review.company_name}</div>
                  <div className="text-sm text-slate-400">{review.ticker} • {review.summary?.country || 'Unknown'} • {review.summary?.sector || 'Unknown'}</div>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3 text-sm">
                {summaryRows.map(([label, value]) => (
                  <div key={label} className="rounded-xl border border-white/10 bg-white/5 p-3">
                    <div className="text-slate-400">{label}</div>
                    <div className={`mt-1 font-semibold ${label === 'Signal' ? signalTextClass(String(value)) : 'text-white'}`}>{value}</div>
                  </div>
                ))}
              </div>
              <div className="grid grid-cols-2 gap-3">
                <a className="flex items-center justify-between rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-cyan-300 hover:bg-white/10" href={review.links?.company_profile} target="_blank" rel="noreferrer"><span>Company Profile</span><ExternalLink size={15} /></a>
                <a className="flex items-center justify-between rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-cyan-300 hover:bg-white/10" href={review.links?.wikipedia} target="_blank" rel="noreferrer"><span>Wikipedia / History</span><ExternalLink size={15} /></a>
                <a className="flex items-center justify-between rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-cyan-300 hover:bg-white/10" href={review.links?.news} target="_blank" rel="noreferrer"><span>Fundamental News</span><ExternalLink size={15} /></a>
                <a className="flex items-center justify-between rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-cyan-300 hover:bg-white/10" href={review.links?.statistics} target="_blank" rel="noreferrer"><span>Investing Statistics</span><ExternalLink size={15} /></a>
              </div>
            </> : <div className="text-slate-400">Select a watchlist stock to review.</div>}
          </div>
        </div>
        <InstitutionalCalendarPanel calendar={calendar} />
      </section>
    </div>
  )
}

function CompareWatchlistPanel({ watchlistRows, selectedTicker, setSelectedTicker }) {
  return (
    <div className="panel overflow-hidden">
      <SectionHeader title="Watchlist Compare" right={<span className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-[11px] uppercase tracking-[0.18em] text-slate-400">Quick select</span>} />
      <div className="max-h-[980px] space-y-3 overflow-auto p-4">
        {watchlistRows.map((row) => {
          const active = row.ticker === selectedTicker
          return (
            <button
              key={row.ticker}
              type="button"
              onClick={() => setSelectedTicker(row.ticker)}
              className={`w-full rounded-2xl border p-4 text-left transition ${active ? 'border-cyan-400/25 bg-cyan-500/10' : 'border-white/10 bg-white/5 hover:bg-white/10'}`}
            >
              <div className="flex items-start gap-3">
                <TickerLogo ticker={row.ticker} companyName={row.company_name} logoUrl={row.logo_url} size={24} />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-3">
                    <div className="truncate font-semibold text-white">{row.ticker}</div>
                    <div className="text-sm font-semibold text-cyan-300">{row.opportunity_score != null ? Number(row.opportunity_score).toFixed(1) : '—'}</div>
                  </div>
                  <div className="mt-1 truncate text-sm text-slate-400">{row.company_name}</div>
                  <div className="mt-2 flex items-center justify-between gap-3 text-xs text-slate-400">
                    <span>{row.current_price != null ? `Price ${Number(row.current_price).toFixed(2)}` : 'Price —'}</span>
                    <span className={`rounded-full border px-2 py-0.5 ${signalClassName(displaySignal(row))}`}>{displaySignal(row)}</span>
                  </div>
                </div>
              </div>
            </button>
          )
        })}
        {!watchlistRows.length && <div className="text-sm text-slate-400">Add stocks to the watchlist to enable comparison from this workspace.</div>}
      </div>
    </div>
  )
}

function StockAnalysisPage({ detail, watchlistRows, selectedTicker, setSelectedTicker }) {
  return (
    <div className="grid grid-cols-12 gap-5 items-start">
      <section className="col-span-9">
        <DeepDivePanel detail={detail} />
      </section>
      <section className="col-span-3">
        <CompareWatchlistPanel watchlistRows={watchlistRows} selectedTicker={selectedTicker} setSelectedTicker={setSelectedTicker} />
      </section>
    </div>
  )
}

function SectorsPage({ sectors, selectedSector, setSelectedSector, sectorStocks, selectedTicker, setSelectedTicker, watchlist, toggleWatchlist }) {
  const visibleSectors = (sectors.sectors || []).filter((s) => {
    const name = String(s.sector || '').trim().toLowerCase()
    return name && name !== 'unknown'
  })
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-12 gap-5">
        <section className="col-span-7 panel overflow-hidden">
          <SectionHeader title="Sector Intelligence" />
          <div className="grid grid-cols-2 gap-4 p-4">
            {visibleSectors.slice(0, 20).map((s) => (
              <button key={s.sector} onClick={() => setSelectedSector((current) => current === s.sector ? '' : s.sector)} className={`rounded-xl border p-4 text-left ${selectedSector === s.sector ? 'border-cyan-400/25 bg-cyan-500/10' : 'border-white/10 bg-white/5 hover:bg-white/10'}`}>
                <div className="text-lg font-semibold text-white">{s.sector || 'Unknown'}</div>
                <div className="mt-1 text-sm text-slate-400">{s.stock_count} names • {s.countries} countries • Avg score {s.avg_score}</div>
              </button>
            ))}
          </div>
        </section>
        <section className="col-span-5">
          {selectedSector ? (
            <ScreenerTable
              title={`${selectedSector} Screener`}
              rows={sectorStocks}
              selectedTicker={selectedTicker}
              onSelect={setSelectedTicker}
              watchlist={watchlist}
              onToggleWatchlist={toggleWatchlist}
              maxHeight="620px"
            />
          ) : (
            <div className="panel overflow-hidden">
              <SectionHeader title="Sector Screener" />
              <div className="p-4 text-slate-400">Click a sector group to load its stock screener and move candidates directly into the watchlist.</div>
            </div>
          )}
        </section>
      </div>
      <div className="panel overflow-hidden">
        <SectionHeader title="Regional Opportunity View" right={<span className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Regional map</span>} />
        <div className="grid grid-cols-4 gap-3 p-4">
          {(sectors.regions || []).map((r) => (
            <button key={r.region} type="button" className="rounded-xl border border-white/10 bg-white/5 p-3 text-left transition hover:bg-white/10">
              <div className="font-semibold text-white">{r.region}</div>
              <div className="text-sm text-slate-400">{r.stock_count} stocks</div>
              <div className="mt-1 text-cyan-300">Avg score {r.avg_score}</div>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

function AlertsPage({ watchlistRows, alertsData, onCreateAlert, onDeleteAlert, onUpdateAlert }) {
  const defaultTicker = watchlistRows[0]?.ticker || ''
  const [form, setForm] = useState({ ticker: defaultTicker, condition: 'price_above', threshold: '', email: '', note: '' })
  const [editingId, setEditingId] = useState(null)

  useEffect(() => {
    setForm((current) => (current.ticker ? current : { ...current, ticker: defaultTicker }))
  }, [defaultTicker])

  const resetForm = () => {
    setForm({ ticker: '', condition: 'price_above', threshold: '', email: '', note: '' })
    setEditingId(null)
  }

  const submit = async () => {
    if (!form.ticker || !form.threshold || !form.email) return
    const payload = { ...form, ticker: form.ticker.toUpperCase(), threshold: Number(form.threshold) }
    if (editingId) await onUpdateAlert(editingId, payload)
    else await onCreateAlert(payload)
    resetForm()
  }

  const labelMap = {
    price_above: 'Price Above',
    price_below: 'Price Below',
    score_above: 'Opportunity Score Above',
    rsi_overbought: 'RSI Overbought',
  }

  return (
    <div className="grid grid-cols-12 gap-5">
      <section className="col-span-5 panel overflow-hidden">
        <SectionHeader title={editingId ? 'Edit Alert' : 'Create Alert'} />
        <div className="p-5 space-y-4">
          <div className="rounded-xl border border-cyan-400/15 bg-cyan-500/8 px-3 py-3 text-sm text-slate-300">Alert creation is restricted to watchlist names for cleaner monitoring and better signal discipline.</div>
          <SearchableTickerField id="watchlist-alerts" rows={watchlistRows} value={form.ticker} onChange={(ticker) => setForm({ ...form, ticker })} placeholder="Search watchlist ticker" />
          <select className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" value={form.condition} onChange={e => setForm({ ...form, condition: e.target.value })}>
            <option value="price_above">Price Above</option>
            <option value="price_below">Price Below</option>
            <option value="score_above">Opportunity Score Above</option>
            <option value="rsi_overbought">RSI Overbought</option>
          </select>
          <input className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Threshold" value={form.threshold} onChange={e => setForm({ ...form, threshold: e.target.value })} />
          <input className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Email for reminder" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} />
          <textarea className="min-h-[100px] w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Optional note" value={form.note} onChange={e => setForm({ ...form, note: e.target.value })} />
          <div className="flex items-center gap-3">
            <button className="rounded-xl bg-cyan-500 px-4 py-3 font-semibold text-slate-950" onClick={submit}>{editingId ? 'Update Alert' : 'Create Alert'}</button>
            {editingId && <button className="rounded-xl border border-white/10 px-4 py-3 text-slate-300 hover:bg-white/10" onClick={resetForm}>Cancel</button>}
          </div>
        </div>
      </section>
      <section className="col-span-7 space-y-5">
        <div className="panel overflow-hidden">
          <SectionHeader title="Active Alert Rules" />
          <div className="p-4 space-y-3">
            {(alertsData.rules || []).map(rule => (
              <div key={rule.id} className="flex items-center justify-between gap-4 rounded-xl border border-white/10 bg-white/5 p-3">
                <div>
                  <div className="font-semibold text-white">{rule.ticker} • {labelMap[rule.condition] || rule.condition} • {rule.threshold}</div>
                  <div className="text-sm text-slate-400">{rule.email} • {rule.note || 'No note'}</div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    className="rounded-lg border border-white/10 px-3 py-2 text-sm text-cyan-200 hover:bg-white/10"
                    onClick={() => { setForm({ ticker: rule.ticker, condition: rule.condition, threshold: String(rule.threshold ?? ''), email: rule.email || '', note: rule.note || '' }); setEditingId(rule.id) }}
                  >
                    <span className="flex items-center gap-2"><Edit3 size={14} /> Edit</span>
                  </button>
                  <button className="rounded-lg border border-white/10 px-3 py-2 text-sm text-rose-300 hover:bg-white/10" onClick={() => onDeleteAlert(rule.id)}><span className="flex items-center gap-2"><Trash2 size={14} /> Delete</span></button>
                </div>
              </div>
            ))}
            {!alertsData.rules?.length && <div className="text-slate-400">No active rules yet.</div>}
          </div>
        </div>
        <div className="panel overflow-hidden">
          <SectionHeader title="Triggered Alerts" />
          <div className="p-4 space-y-3">
            {(alertsData.items || []).map((a, idx) => (
              <div key={idx} className="rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="text-white font-semibold">{a.ticker} • {a.alert_type || 'Alert'}</div>
                <div className="text-sm text-slate-400">{a.message || 'No message'} • {a.triggered_at || ''}</div>
              </div>
            ))}
            {!alertsData.items?.length && <div className="text-slate-400">No triggered alerts in the log yet.</div>}
          </div>
        </div>
      </section>
    </div>
  )
}

function ResearchPage({ selectedTicker, setSelectedTicker, watchlistRows, notes, onSaveNote, onDeleteNote, onUpdateNote }) {
  const [form, setForm] = useState({ ticker: selectedTicker || watchlistRows[0]?.ticker || '', title: '', content: '', tags: '' })
  const [editingId, setEditingId] = useState(null)

  useEffect(() => {
    if (selectedTicker) setForm((current) => ({ ...current, ticker: selectedTicker }))
  }, [selectedTicker])

  const resetForm = (keepTicker = true) => {
    setForm({ ticker: keepTicker ? (form.ticker || selectedTicker || '') : '', title: '', content: '', tags: '' })
    setEditingId(null)
  }

  const submit = async () => {
    if (!form.ticker || !form.title || !form.content) return
    const payload = { ...form, ticker: form.ticker.toUpperCase() }
    if (editingId) await onUpdateNote(editingId, payload)
    else await onSaveNote(payload)
    resetForm(true)
  }

  return (
    <div className="grid grid-cols-12 gap-5">
      <section className="col-span-5 panel overflow-hidden">
        <SectionHeader title="Research Workspace" />
        <div className="p-5 space-y-4">
          <div className="text-sm text-slate-400">Capture thesis notes, catalysts, risk flags, valuation observations and follow-up tasks for watchlist names inside a disciplined analyst workflow.</div>
          <SearchableTickerField
            id="watchlist-research"
            rows={watchlistRows}
            value={form.ticker}
            onChange={(ticker) => {
              setForm((current) => ({ ...current, ticker }))
              setSelectedTicker(ticker)
            }}
            placeholder="Search watchlist ticker"
          />
          <input className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Note title" value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} />
          <input className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Tags (comma separated)" value={form.tags} onChange={e => setForm({ ...form, tags: e.target.value })} />
          <textarea className="min-h-[220px] w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Write research note..." value={form.content} onChange={e => setForm({ ...form, content: e.target.value })} />
          <div className="flex items-center gap-3">
            <button className="rounded-xl bg-cyan-500 px-4 py-3 font-semibold text-slate-950" onClick={submit}>{editingId ? 'Update Note' : 'Save Note'}</button>
            {editingId && <button className="rounded-xl border border-white/10 px-4 py-3 text-slate-300 hover:bg-white/10" onClick={() => resetForm(true)}>Cancel</button>}
          </div>
        </div>
      </section>
      <section className="col-span-7 panel overflow-hidden">
        <SectionHeader title="Saved Research Notes" />
        <div className="max-h-[760px] space-y-3 overflow-auto p-4">
          {notes.map(note => (
            <div key={note.id} className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="text-lg font-semibold text-white">{note.title || 'Untitled note'}</div>
                  <div className="text-xs uppercase tracking-[0.2em] text-slate-500">{note.ticker} • {note.note_date}</div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    className="rounded-lg border border-white/10 px-3 py-2 text-sm text-cyan-200 hover:bg-white/10"
                    onClick={() => {
                      setEditingId(note.id)
                      setForm({ ticker: note.ticker, title: note.title || '', content: note.content || '', tags: note.tags || '' })
                      setSelectedTicker(note.ticker)
                    }}
                  >
                    <span className="flex items-center gap-2"><Edit3 size={14} /> Edit</span>
                  </button>
                  <button className="rounded-lg border border-white/10 px-3 py-2 text-sm text-rose-300 hover:bg-white/10" onClick={() => onDeleteNote(note.id)}><span className="flex items-center gap-2"><Trash2 size={14} /> Delete</span></button>
                </div>
              </div>
              <div className="mt-3 whitespace-pre-wrap text-sm text-slate-300">{note.content}</div>
              {note.tags && <div className="mt-3 text-xs text-cyan-300">Tags: {note.tags}</div>}
            </div>
          ))}
          {!notes.length && <div className="text-slate-400">No notes saved yet.</div>}
        </div>
      </section>
    </div>
  )
}

export default function DashboardPage() {
  const [collapsed, setCollapsed] = useState(false)
  const [page, setPage] = useState('overview')
  const [appReady, setAppReady] = useState(false)
  const [overview, setOverview] = useState(null)
  const [stocks, setStocks] = useState([])
  const [filters, setFilters] = useState({ countries: [], regions: [], development_classes: [], sectors: [] })
  const [query, setQuery] = useState({ search: '', country: '', region: '', development_class: '', sector: '', min_score: 55 })
  const [selectedTicker, setSelectedTicker] = useState('')
  const [detail, setDetail] = useState(null)
  const [sectors, setSectors] = useState({ sectors: [], regions: [] })
  const [alertsData, setAlertsData] = useState({ items: [], rules: [] })
  const [calendar, setCalendar] = useState({ items: [] })
  const [portfolio, setPortfolio] = useState({ summary: {}, holdings: [], transactions: [], allocation: { sector: [], country: [], asset_class: [] } })
  const [watchlistRows, setWatchlistRows] = useState([])
  const [review, setReview] = useState(null)
  const [selectedSector, setSelectedSector] = useState('')
  const [sectorStocks, setSectorStocks] = useState([])
  const [notes, setNotes] = useState([])
  const [loadingStocks, setLoadingStocks] = useState(false)
  const [history, setHistory] = useState({ items: [], summary: { event_types: [] } })
  const [historyFilters, setHistoryFilters] = useState({ event_type: '', ticker: '', action: '', page_source: '' })

  const watchlist = useMemo(() => watchlistRows.map(r => r.ticker), [watchlistRows])

  const refreshCore = async () => {
    const [ov, flt, sec, al, cal, pf] = await Promise.all([fetchOverview(), fetchFilters(), fetchSectors(), fetchAlerts(), fetchCalendar(), fetchPortfolio()])
    setOverview(ov)
    setFilters(flt)
    setSectors(sec)
    setAlertsData(al)
    setCalendar(cal)
    setPortfolio(pf)
  }

  const refreshWatchlist = async () => {
    const data = await fetchWatchlist()
    setWatchlistRows(data.items || [])
  }

  const refreshHistory = async (params = historyFilters) => {
    const clean = { ...params }
    Object.keys(clean).forEach((k) => { if (!clean[k]) delete clean[k] })
    const data = await fetchHistory(clean)
    setHistory(data)
  }

  useEffect(() => {
    Promise.all([refreshCore(), refreshWatchlist(), refreshHistory({})]).finally(() => setTimeout(() => setAppReady(true), 800))
  }, [])

  useEffect(() => {
    const timer = setTimeout(async () => {
      setLoadingStocks(true)
      try {
        const params = { ...query }
        Object.keys(params).forEach(k => { if (params[k] === '') delete params[k] })
        const data = await fetchStocks(params)
        setStocks(data.items || [])
        if ((!selectedTicker || !(data.items || []).find(x => x.ticker === selectedTicker)) && data.items?.length) setSelectedTicker(data.items[0].ticker)
      } finally {
        setLoadingStocks(false)
      }
    }, 250)
    return () => clearTimeout(timer)
  }, [query])

  useEffect(() => {
    if (selectedTicker) {
      fetchStockDetail(selectedTicker).then(setDetail)
      fetchReview(selectedTicker).then(setReview)
    }
  }, [selectedTicker])

  useEffect(() => {
    if (page === 'research') {
      fetchResearchNotes(selectedTicker || undefined).then(d => setNotes(d.items || []))
    }
  }, [page, selectedTicker])

  useEffect(() => {
    if (selectedSector) fetchSectorStocks(selectedSector).then(d => setSectorStocks(d.items || []))
  }, [selectedSector])

  useEffect(() => {
    refreshHistory(historyFilters)
  }, [historyFilters])

  const toggleWatchlist = async (ticker) => {
    if (watchlist.includes(ticker)) await removeWatchlist(ticker)
    else await addWatchlist(ticker)
    await refreshWatchlist()
    await refreshHistory()
    if (selectedTicker) fetchReview(selectedTicker).then(setReview)
  }

  const handleCreateAlert = async (payload) => {
    await createAlertRule(payload)
    const al = await fetchAlerts()
    setAlertsData(al)
    await refreshHistory()
  }

  const handleUpdateAlert = async (id, payload) => {
    await updateAlertRule(id, payload)
    const al = await fetchAlerts()
    setAlertsData(al)
    await refreshHistory()
  }

  const handleDeleteAlert = async (id) => {
    await deleteAlertRule(id)
    const al = await fetchAlerts()
    setAlertsData(al)
    await refreshHistory()
  }

  const handleSaveNote = async (payload) => {
    if (!payload.ticker) return
    setSelectedTicker(payload.ticker)
    await createResearchNote(payload)
    const d = await fetchResearchNotes(payload.ticker)
    setNotes(d.items || [])
    await refreshHistory()
  }

  const handleUpdateNote = async (id, payload) => {
    setSelectedTicker(payload.ticker)
    await updateResearchNote(id, payload)
    const d = await fetchResearchNotes(payload.ticker)
    setNotes(d.items || [])
    await refreshHistory()
  }

  const handleDeleteNote = async (id) => {
    await deleteResearchNote(id)
    const d = await fetchResearchNotes(selectedTicker || undefined)
    setNotes(d.items || [])
    await refreshHistory()
  }

  const handleCreateTrade = async (payload) => {
    await createPortfolioTrade(payload)
    const pf = await fetchPortfolio()
    setPortfolio(pf)
    await refreshHistory()
  }

  const handleUpdateTrade = async (id, payload) => {
    await updatePortfolioTrade(id, payload)
    const pf = await fetchPortfolio()
    setPortfolio(pf)
    await refreshHistory()
  }

  const handleDeleteTrade = async (id) => {
    await deletePortfolioTrade(id)
    const pf = await fetchPortfolio()
    setPortfolio(pf)
    await refreshHistory()
  }

  return (
    <div className="min-h-screen bg-obsidian-bg text-obsidian-text">
      {!appReady && <LoadingSplash />}
      <Header page={page} />
      <div className="flex min-h-[calc(100vh-112px)]">
        <Sidebar collapsed={collapsed} setCollapsed={setCollapsed} currentPage={page} onNavigate={setPage} />
        <main className="flex-1 overflow-hidden px-5 py-5">
          <div className="mx-auto flex max-w-[1920px] flex-col gap-5">
            {page === 'overview' && <OverviewPage overview={overview} filters={filters} query={query} setQuery={setQuery} stocks={stocks} selectedTicker={selectedTicker} setSelectedTicker={setSelectedTicker} detail={detail} watchlist={watchlist} toggleWatchlist={toggleWatchlist} loadingStocks={loadingStocks} />}
            {page === 'screener' && <WatchlistPage watchlistRows={watchlistRows} selectedTicker={selectedTicker} setSelectedTicker={setSelectedTicker} toggleWatchlist={toggleWatchlist} review={review} calendar={calendar} />}
            {page === 'deepdive' && <StockAnalysisPage detail={detail} watchlistRows={watchlistRows} selectedTicker={selectedTicker} setSelectedTicker={setSelectedTicker} />}
            {page === 'sectors' && <SectorsPage sectors={sectors} selectedSector={selectedSector} setSelectedSector={setSelectedSector} sectorStocks={sectorStocks} selectedTicker={selectedTicker} setSelectedTicker={setSelectedTicker} watchlist={watchlist} toggleWatchlist={toggleWatchlist} />}
            {page === 'portfolio' && <PortfolioPage portfolio={portfolio} watchlistRows={watchlistRows} stocks={stocks} onCreateTrade={handleCreateTrade} onUpdateTrade={handleUpdateTrade} onDeleteTrade={handleDeleteTrade} />}
            {page === 'alerts' && <AlertsPage watchlistRows={watchlistRows} alertsData={alertsData} onCreateAlert={handleCreateAlert} onUpdateAlert={handleUpdateAlert} onDeleteAlert={handleDeleteAlert} />}
            {page === 'research' && <ResearchPage selectedTicker={selectedTicker} setSelectedTicker={setSelectedTicker} watchlistRows={watchlistRows} notes={notes} onSaveNote={handleSaveNote} onUpdateNote={handleUpdateNote} onDeleteNote={handleDeleteNote} />}
            {page === 'history' && <HistoryPage history={history} filters={historyFilters} setFilters={setHistoryFilters} />}
          </div>
        </main>
      </div>
    </div>
  )
}
