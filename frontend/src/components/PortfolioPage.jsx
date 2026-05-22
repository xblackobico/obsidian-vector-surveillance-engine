import { useEffect, useMemo, useState } from 'react'
import { AlertTriangle, Pencil, PlusCircle, Trash2 } from 'lucide-react'
import TickerLogo from './TickerLogo'
import { signalClassName } from '../utils/signalUtils'

function SectionHeader({ title, right }) {
  return <div className="flex items-center justify-between border-b border-white/10 bg-black px-5 py-3 text-base font-bold text-white"><span>{title}</span>{right}</div>
}

function SearchableTickerField({ id, rows, value, onChange, placeholder = 'Search ticker' }) {
  return (
    <div className="space-y-2">
      <input list={id} className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white outline-none placeholder:text-slate-500" placeholder={placeholder} value={value} onChange={(e) => onChange(e.target.value.toUpperCase())} />
      <datalist id={id}>{rows.map((row) => <option key={row.ticker} value={row.ticker}>{`${row.ticker} • ${row.company_name}`}</option>)}</datalist>
    </div>
  )
}

const formatMoney = (value) => value == null || Number.isNaN(Number(value)) ? '—' : new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 2 }).format(Number(value))
const formatNumber = (value, decimals = 1) => value == null || Number.isNaN(Number(value)) ? '—' : Number(value).toFixed(decimals)

function MiniAllocationBars({ items = [] }) {
  if (!items.length) return <div className="text-sm text-slate-400">No allocation data yet.</div>
  const top = items[0]?.value || 1
  return <div className="space-y-3">{items.slice(0, 6).map((item) => <div key={item.label}><div className="mb-1 flex items-center justify-between text-sm"><span className="text-slate-300">{item.label}</span><span className="text-cyan-300">{formatMoney(item.value)}</span></div><div className="h-2 rounded-full bg-white/5"><div className="h-2 rounded-full bg-cyan-400/80" style={{ width: `${Math.max(8, (item.value / top) * 100)}%` }} /></div></div>)}</div>
}

export default function PortfolioPage({ portfolio, watchlistRows, stocks, onCreateTrade, onUpdateTrade, onDeleteTrade }) {
  const universeRows = useMemo(() => (watchlistRows.length ? watchlistRows : stocks), [watchlistRows, stocks])
  const emptyForm = useMemo(() => ({ ticker: watchlistRows[0]?.ticker || stocks[0]?.ticker || '', side: 'BUY', shares: '', price: '', fee: '', note: '' }), [watchlistRows, stocks])
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState('')
  const [editingTradeId, setEditingTradeId] = useState(null)

  useEffect(() => {
    if (!form.ticker && universeRows[0]?.ticker) setForm((current) => ({ ...current, ticker: universeRows[0].ticker }))
  }, [form.ticker, universeRows])

  useEffect(() => {
    if (!editingTradeId) setForm((current) => current.ticker ? current : emptyForm)
  }, [editingTradeId, emptyForm])

  const resetForm = () => {
    setEditingTradeId(null)
    setError('')
    setForm({ ...emptyForm })
  }

  const submit = async () => {
    try {
      setError('')
      if (!form.ticker || !form.shares || !form.price) {
        setError('Ticker, shares and price are required.')
        return
      }
      const payload = { ticker: form.ticker, side: form.side, shares: Number(form.shares), price: Number(form.price), fee: Number(form.fee || 0), note: form.note }
      if (editingTradeId) await onUpdateTrade?.(editingTradeId, payload)
      else await onCreateTrade?.(payload)
      resetForm()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Trade could not be recorded. Review the values and try again.')
    }
  }

  const startEdit = (tx) => {
    setEditingTradeId(tx.id)
    setError('')
    setForm({ ticker: tx.ticker || '', side: tx.side || 'BUY', shares: String(tx.shares ?? ''), price: String(tx.price ?? ''), fee: String(tx.fee ?? ''), note: tx.note || '' })
  }

  const summary = portfolio?.summary || {}
  const holdings = portfolio?.holdings || []
  const transactions = portfolio?.transactions || []
  const allocation = portfolio?.allocation || { sector: [], country: [], asset_class: [] }
  const cards = [['Portfolio Value', formatMoney(summary.total_value)], ['Cost Basis', formatMoney(summary.cost_basis)], ['Unrealized P/L', formatMoney(summary.unrealized_pl)], ['Realized P/L', formatMoney(summary.realized_pl)], ['P/L %', summary.unrealized_pl_pct != null ? `${summary.unrealized_pl_pct.toFixed(2)}%` : '—']]

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-5 gap-4">{cards.map(([label, value]) => <div key={label} className="metric-tile rounded-[22px] border border-white/10 p-5"><div className="text-xs uppercase tracking-[0.24em] text-slate-400">{label}</div><div className="mt-2 text-4xl font-bold text-white">{value}</div></div>)}</div>
      {summary.concentration_warning && <div className="rounded-2xl border border-amber-400/20 bg-amber-500/10 px-4 py-3 text-sm text-amber-100"><div className="flex items-center gap-2 font-semibold"><AlertTriangle size={16} /> Concentration watch</div><div className="mt-1 text-amber-50/90">{summary.concentration_warning}</div></div>}
      <div className="grid grid-cols-12 gap-5 items-start">
        <section className="col-span-4 panel overflow-hidden">
          <SectionHeader title={editingTradeId ? 'Edit Portfolio Trade' : 'Add Portfolio Trade'} right={<span className="rounded-full border border-cyan-400/20 bg-cyan-500/10 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-cyan-200">Manual entry</span>} />
          <div className="p-5 space-y-4">
            <div className="rounded-xl border border-cyan-400/15 bg-cyan-500/8 px-3 py-3 text-sm text-slate-300">Use validated tickers from the watchlist or screener universe. SELL orders cannot exceed current holdings.</div>
            <SearchableTickerField id="portfolio-ticker" rows={universeRows} value={form.ticker} onChange={(ticker) => setForm({ ...form, ticker })} placeholder="Search watchlist or screener ticker" />
            <div className="grid grid-cols-2 gap-3"><select className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" value={form.side} onChange={(e) => setForm({ ...form, side: e.target.value })}><option value="BUY">BUY</option><option value="SELL">SELL</option></select><input className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Shares" value={form.shares} onChange={(e) => setForm({ ...form, shares: e.target.value })} /></div>
            <div className="grid grid-cols-2 gap-3"><input className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Trade price" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} /><input className="w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Fees" value={form.fee} onChange={(e) => setForm({ ...form, fee: e.target.value })} /></div>
            <textarea className="min-h-[90px] w-full rounded-xl border border-white/10 bg-[#0f1520] px-3 py-3 text-white" placeholder="Optional note" value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} />
            {error && <div className="rounded-xl border border-rose-400/20 bg-rose-500/10 px-3 py-3 text-sm text-rose-200">{error}</div>}
            <div className="flex items-center gap-3">
              <button className="flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-3 font-semibold text-slate-950" onClick={submit}><PlusCircle size={18} /> {editingTradeId ? 'Update Trade' : 'Record Trade'}</button>
              {editingTradeId && <button className="rounded-xl border border-white/10 px-4 py-3 text-slate-300 hover:bg-white/10" onClick={resetForm}>Cancel</button>}
            </div>
          </div>
        </section>
        <section className="col-span-8 space-y-5">
          <div className="grid grid-cols-2 gap-5">
            <div className="panel overflow-hidden"><SectionHeader title="Priority Queue" right={<span className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{summary.positions_count || 0} positions</span>} /><div className="p-4 space-y-3">{(summary.priority_queue || []).map((item) => <div key={item.ticker} className="rounded-xl border border-white/10 bg-white/5 p-3"><div className="flex items-center justify-between gap-3"><div className="font-semibold text-white">{item.ticker}</div><span className={`rounded-full border px-2 py-0.5 text-xs ${signalClassName(item.action_signal)}`}>{item.action_signal}</span></div><div className="mt-1 text-sm text-slate-400">Score {formatNumber(item.opportunity_score)} • Weight {formatNumber(item.portfolio_weight, 2)}%</div><div className="mt-1 text-sm text-slate-300">P/L {formatMoney(item.unrealized_pl)} • 30D base upside {item.forecast_upside_pct_30 != null ? `${item.forecast_upside_pct_30.toFixed(2)}%` : 'Fallback logic'}</div>{item.action_reason && <div className="mt-2 text-xs text-slate-500">{item.action_reason}</div>}</div>)}{!summary.priority_queue?.length && <div className="text-sm text-slate-400">No holdings yet. Add a trade to start portfolio intelligence.</div>}</div></div>
            <div className="panel overflow-hidden"><SectionHeader title="Allocation" right={<span className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Diversification {summary.diversification_score != null ? `${summary.diversification_score.toFixed(0)}` : '—'}</span>} /><div className="grid grid-cols-3 gap-5 p-4"><div><div className="mb-3 text-xs uppercase tracking-[0.2em] text-slate-500">By sector</div><MiniAllocationBars items={allocation.sector} /></div><div><div className="mb-3 text-xs uppercase tracking-[0.2em] text-slate-500">By country</div><MiniAllocationBars items={allocation.country} /></div><div><div className="mb-3 text-xs uppercase tracking-[0.2em] text-slate-500">By asset class</div><MiniAllocationBars items={allocation.asset_class} /></div></div></div>
          </div>
          <div className="panel overflow-hidden"><SectionHeader title="Holdings" /><div className="max-h-[420px] overflow-auto"><table className="min-w-full text-sm"><thead className="sticky top-0 bg-[#08111b] text-slate-400"><tr>{['Ticker', 'Shares', 'Avg Cost', 'Current', 'Value', 'Unrealized P/L', 'Weight', 'Action'].map((h) => <th key={h} className="px-4 py-3 text-left font-medium">{h}</th>)}</tr></thead><tbody>{holdings.map((item) => <tr key={item.ticker} className="border-t border-white/5"><td className="px-4 py-3"><div className="flex items-center gap-3"><TickerLogo ticker={item.ticker} companyName={item.company_name} logoUrl={item.logo_url} size={22} /><div><div className="font-semibold text-white">{item.ticker}</div><div className="text-xs text-slate-400">{item.company_name}</div></div></div></td><td className="px-4 py-3 text-slate-300">{formatNumber(item.shares, 2)}</td><td className="px-4 py-3 text-slate-300">{formatMoney(item.average_cost)}</td><td className="px-4 py-3 text-slate-300">{formatMoney(item.current_price)}</td><td className="px-4 py-3 text-slate-300">{formatMoney(item.market_value)}</td><td className="px-4 py-3 text-slate-300">{formatMoney(item.unrealized_pl)} ({formatNumber(item.unrealized_pl_pct, 2)}%)</td><td className="px-4 py-3 text-slate-300">{formatNumber(item.portfolio_weight, 2)}%</td><td className="px-4 py-3"><span className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${signalClassName(item.action_signal)}`}>{item.action_signal}</span></td></tr>)}</tbody></table>{!holdings.length && <div className="p-4 text-sm text-slate-400">No holdings yet.</div>}</div></div>
          <div className="panel overflow-hidden"><SectionHeader title="Recent Transactions" /><div className="max-h-[260px] overflow-auto p-4 space-y-3">{transactions.map((tx) => <div key={tx.id} className="rounded-xl border border-white/10 bg-white/5 p-3 text-sm"><div className="flex items-center justify-between gap-3"><div className="font-semibold text-white">{tx.ticker} • {tx.side}</div><div className="flex items-center gap-2"><div className="text-slate-400">{tx.traded_at}</div><button className="rounded-lg border border-white/10 px-2 py-1 text-cyan-200 hover:bg-white/10" onClick={() => startEdit(tx)}><Pencil size={14} /></button><button className="rounded-lg border border-white/10 px-2 py-1 text-rose-300 hover:bg-white/10" onClick={() => onDeleteTrade?.(tx.id)}><Trash2 size={14} /></button></div></div><div className="mt-1 text-slate-300">{formatNumber(tx.shares, 2)} shares @ {formatMoney(tx.price)} • Fee {formatMoney(tx.fee)}</div>{tx.note && <div className="mt-1 text-slate-400">{tx.note}</div>}</div>)}{!transactions.length && <div className="text-sm text-slate-400">No portfolio transactions yet.</div>}</div></div>
        </section>
      </div>
    </div>
  )
}
