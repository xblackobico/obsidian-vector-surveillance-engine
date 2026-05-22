import React from 'react'
import Plot from 'react-plotly.js'
import TickerLogo from './TickerLogo'
import { displaySignal } from '../utils/signalUtils'

function sma(values, period) {
  return values.map((_, i) => {
    if (i + 1 < period) return null
    const window = values.slice(i + 1 - period, i + 1)
    return window.reduce((a, b) => a + b, 0) / period
  })
}
function std(values, period) {
  return values.map((_, i) => {
    if (i + 1 < period) return null
    const window = values.slice(i + 1 - period, i + 1)
    const avg = window.reduce((a, b) => a + b, 0) / period
    return Math.sqrt(window.reduce((acc, x) => acc + (x - avg) ** 2, 0) / period)
  })
}
function ema(values, period) {
  const k = 2 / (period + 1); const out = []; let prev = null
  for (let i = 0; i < values.length; i += 1) {
    const v = values[i]
    if (v == null) { out.push(null); continue }
    prev = prev == null ? v : v * k + prev * (1 - k)
    out.push(prev)
  }
  return out
}
function rsi(values, period = 14) {
  if (values.length < period + 1) return values.map(() => null)
  let gains = 0; let losses = 0
  for (let i = 1; i <= period; i += 1) {
    const diff = values[i] - values[i - 1]
    if (diff >= 0) gains += diff
    else losses += Math.abs(diff)
  }
  let avgGain = gains / period; let avgLoss = losses / period
  const result = Array(period).fill(null)
  let rs = avgLoss === 0 ? 100 : avgGain / avgLoss
  result.push(100 - 100 / (1 + rs))
  for (let i = period + 1; i < values.length; i += 1) {
    const diff = values[i] - values[i - 1]
    const gain = diff > 0 ? diff : 0
    const loss = diff < 0 ? -diff : 0
    avgGain = (avgGain * (period - 1) + gain) / period
    avgLoss = (avgLoss * (period - 1) + loss) / period
    rs = avgLoss === 0 ? 100 : avgGain / avgLoss
    result.push(100 - 100 / (1 + rs))
  }
  while (result.length < values.length) result.unshift(null)
  return result.slice(-values.length)
}
function macd(values) {
  const ema12 = ema(values, 12), ema26 = ema(values, 26)
  const line = values.map((_, i) => (ema12[i] != null && ema26[i] != null ? ema12[i] - ema26[i] : null))
  const signal = ema(line.map(v => v ?? 0), 9)
  return { line, signal, hist: line.map((v, i) => (v != null ? v - signal[i] : null)) }
}
function filterRange(prices, range) {
  if (!prices?.length) return []
  if (range === 'MAX') return prices
  const now = new Date(prices[prices.length - 1].date)
  const daysMap = { '1D': 1, '5D': 5, '1M': 31, '3M': 92, '6M': 183, '1Y': 366, '5Y': 1827 }
  const cutoff = new Date(now); cutoff.setDate(cutoff.getDate() - (daysMap[range] || 366))
  return prices.filter(p => new Date(p.date) >= cutoff)
}
const rangeButtons = ['1D', '5D', '1M', '3M', '6M', '1Y', '5Y', 'MAX']
const displayMetric = (label, value, fallbackText = '—') => label === 'Signal' ? (value || fallbackText) : (value == null || value === '' || Number.isNaN(Number(value)) ? fallbackText : (typeof value === 'string' ? value : Number(value).toFixed(2)))

export default function DeepDivePanel({ detail, compact = false }) {
  const [range, setRange] = React.useState('1Y')
  const [fullscreen, setFullscreen] = React.useState(false)
  const prices = filterRange(detail?.prices || [], range)
  const score = detail?.score || {}
  const profile = detail?.profile || {}
  const forecastSummary = detail?.forecast_summary || {}
  const forecast30 = (detail?.forecast || []).find((item) => Number(item.horizon_days) === 30) || detail?.forecast?.[0] || null
  const forecastStatus = forecast30?.forecast_status || forecastSummary?.status || null
  const forecastReason = forecast30?.status_reason || forecastSummary?.reason || null
  const forecastConfidence = forecast30?.confidence ?? score?.forecast_confidence ?? null
  const forecastBase = forecast30?.price_base ?? forecastSummary?.['30d_base'] ?? null
  const forecastBull = forecast30?.price_bull ?? forecastSummary?.['30d_bull'] ?? null
  const forecastBear = forecast30?.price_bear ?? forecastSummary?.['30d_bear'] ?? null
  const closes = prices.map(p => Number(p.close)), highs = prices.map(p => Number(p.high)), lows = prices.map(p => Number(p.low)), opens = prices.map(p => Number(p.open)), volumes = prices.map(p => Number(p.volume || 0)), dates = prices.map(p => p.date)
  const ma20 = sma(closes, 20), ma50 = sma(closes, 50), sd20 = std(closes, 20)
  const bbUpper = ma20.map((v, i) => (v != null && sd20[i] != null ? v + 2 * sd20[i] : null)), bbLower = ma20.map((v, i) => (v != null && sd20[i] != null ? v - 2 * sd20[i] : null))
  const rsi14 = rsi(closes, 14); const { line: macdLine, signal: macdSignal, hist: macdHist } = macd(closes)
  const signalText = displaySignal({ ...score, forecast_base_30: forecastBase, forecast_current_30: forecast30?.current_price ?? (closes.length ? closes[closes.length - 1] : null), forecast_confidence_30: forecastConfidence })
  const signalClass = signalText.includes('BUY') ? 'text-emerald-300' : signalText.includes('SELL') ? 'text-rose-300' : 'text-amber-300'
  const forecastTone = forecastStatus === 'modeled' ? 'text-emerald-200 border-emerald-400/20 bg-emerald-500/10' : forecastStatus === 'fallback' ? 'text-amber-200 border-amber-400/20 bg-amber-500/10' : 'text-slate-300 border-white/10 bg-white/5'

  return (
    <div className={`${fullscreen ? 'fixed inset-4 z-50' : ''} panel overflow-hidden`}>
      <div className="relative">
        <div className="border-b border-white/10 bg-black px-5 py-3 text-base font-bold text-white flex items-center justify-between"><span>Stock Analysis</span><button className="rounded-lg border border-white/10 px-3 py-1 text-xs text-slate-300 hover:bg-white/10" onClick={() => setFullscreen(v => !v)}>{fullscreen ? 'Exit Fullscreen' : 'Fullscreen'}</button></div>
        <div className="p-5">
          <div className="mb-4 flex flex-wrap items-start justify-between gap-4">
            <div className="flex items-center gap-3"><TickerLogo ticker={profile.ticker} companyName={profile.company_name} logoUrl={profile.logo_url} size={32} /><div><div className="text-[2rem] font-extrabold leading-tight text-white">{profile.company_name || profile.ticker || 'Select a stock'}</div><div className="mt-1 text-sm text-slate-400">{profile.country || 'Unknown'} • {profile.sector || 'Unknown'} • {profile.exchange || '—'}</div><div className={`mt-2 text-sm font-semibold ${signalClass}`}>{signalText}</div></div></div>
            <div className="rounded-2xl border border-cyan-400/20 bg-cyan-400/10 px-5 py-4 text-right"><div className="text-xs uppercase tracking-[0.22em] text-slate-400">Opportunity Score</div><div className="mt-1 text-4xl font-bold text-cyan-300">{score.opportunity_score ? Number(score.opportunity_score).toFixed(1) : '—'}</div></div>
          </div>
          <div className={`mb-4 rounded-2xl border px-4 py-3 text-sm ${forecastTone}`}><div className="flex items-center justify-between gap-4"><div><div className="font-semibold uppercase tracking-[0.18em]">Forecast status: {forecastStatus || 'unavailable'}</div><div className="mt-1 text-slate-300">{forecastReason || (forecastStatus === 'modeled' ? 'Model forecast is current for the latest 30-day horizon.' : 'The system is using reduced-confidence logic until a full model forecast is available.')}</div></div>{detail?.forecast_summary?.as_of && <div className="text-xs uppercase tracking-[0.18em] text-slate-400">As of {detail.forecast_summary.as_of}</div>}</div></div>
          <div className="mb-4 flex flex-wrap items-center gap-2">{rangeButtons.map(btn => <button key={btn} onClick={() => setRange(btn)} className={`rounded-xl border px-3 py-2 text-sm font-semibold ${range === btn ? 'border-cyan-400/30 bg-cyan-400/15 text-cyan-200' : 'border-white/10 bg-white/5 text-slate-300 hover:bg-white/10'}`}>{btn}</button>)}</div>
          <Plot data={[{x:dates,open:opens,high:highs,low:lows,close:closes,type:'candlestick',name:'OHLC',xaxis:'x',yaxis:'y',increasing:{line:{color:'#10b981'}},decreasing:{line:{color:'#ef4444'}},hovertemplate:'<b>%{x}</b><br>Open %{open}<br>High %{high}<br>Low %{low}<br>Close %{close}<extra></extra>'},{x:dates,y:ma20,type:'scatter',mode:'lines',line:{color:'#38bdf8',width:1.5},name:'MA20',xaxis:'x',yaxis:'y'},{x:dates,y:ma50,type:'scatter',mode:'lines',line:{color:'#f59e0b',width:1.5},name:'MA50',xaxis:'x',yaxis:'y'},{x:dates,y:bbUpper,type:'scatter',mode:'lines',line:{color:'#64748b',width:1,dash:'dot'},name:'BB Upper',xaxis:'x',yaxis:'y'},{x:dates,y:bbLower,type:'scatter',mode:'lines',line:{color:'#64748b',width:1,dash:'dot'},name:'BB Lower',xaxis:'x',yaxis:'y'},{x:dates,y:volumes,type:'bar',name:'Volume',xaxis:'x2',yaxis:'y2',marker:{color:'#334155'},hovertemplate:'Volume %{y}<extra></extra>'},{x:dates,y:rsi14,type:'scatter',mode:'lines',line:{color:'#a78bfa',width:1.5},name:'RSI 14',xaxis:'x3',yaxis:'y3'},{x:dates,y:macdHist,type:'bar',marker:{color:macdHist.map(v => (v >= 0 ? '#0ea5e9' : '#f97316'))},name:'Histogram',xaxis:'x4',yaxis:'y4'},{x:dates,y:macdLine,type:'scatter',mode:'lines',line:{color:'#22d3ee',width:1.5},name:'MACD',xaxis:'x4',yaxis:'y4'},{x:dates,y:macdSignal,type:'scatter',mode:'lines',line:{color:'#f59e0b',width:1.3},name:'Signal',xaxis:'x4',yaxis:'y4'}]} layout={{autosize:true,paper_bgcolor:'#0b1017',plot_bgcolor:'#0b1017',margin:{l:50,r:18,t:10,b:30},font:{color:'#e5e7eb',family:'Inter, Arial, sans-serif'},showlegend:true,legend:{orientation:'h',y:1.06,x:0},dragmode:'pan',xaxis:{domain:[0,1],anchor:'y',rangeslider:{visible:false},showgrid:true,gridcolor:'#1f2937',showspikes:true,spikemode:'across',spikecolor:'#475569'},yaxis:{domain:[0.48,1],showgrid:true,gridcolor:'#1f2937',fixedrange:false},xaxis2:{domain:[0,1],anchor:'y2',matches:'x',showticklabels:false,showgrid:true,gridcolor:'#1f2937'},yaxis2:{domain:[0.34,0.46],showgrid:true,gridcolor:'#1f2937',title:'Vol'},xaxis3:{domain:[0,1],anchor:'y3',matches:'x',showticklabels:false,showgrid:true,gridcolor:'#1f2937'},yaxis3:{domain:[0.18,0.30],range:[0,100],showgrid:true,gridcolor:'#1f2937',title:'RSI'},xaxis4:{domain:[0,1],anchor:'y4',showgrid:true,gridcolor:'#1f2937'},yaxis4:{domain:[0,0.14],showgrid:true,gridcolor:'#1f2937',title:'MACD'},shapes:[{type:'line',xref:'paper',x0:0,x1:1,yref:'y3',y0:70,y1:70,line:{color:'#475569',dash:'dot'}},{type:'line',xref:'paper',x0:0,x1:1,yref:'y3',y0:30,y1:30,line:{color:'#475569',dash:'dot'}}]}} config={{responsive:true,displaylogo:false,modeBarButtonsToAdd:['drawline','drawopenpath','drawrect','eraseshape'],modeBarButtonsToRemove:['lasso2d','select2d'],scrollZoom:true}} style={{width:'100%',height:fullscreen ? '88vh' : (compact ? '420px' : '760px')}} />
          <div className="mt-4 grid grid-cols-4 gap-3 text-sm">{[['Valuation', score.valuation_score], ['Growth', score.growth_score], ['Momentum', score.momentum_score], ['Quality', score.quality_score], ['Policy', score.policy_score], ['Risk', score.risk_score], ['Forecast Confidence', forecastConfidence, forecastStatus ? String(forecastStatus).toUpperCase() : '—'], ['Current Price', prices.length ? closes[closes.length - 1] : null], ['30D Base', forecastBase, forecastStatus === 'skipped_insufficient_data' ? 'Insufficient data' : '—'], ['30D Bull', forecastBull, '—'], ['30D Bear', forecastBear, '—'], ['Signal', signalText]].map(([label, value, fallbackText]) => <div key={label} className="rounded-xl border border-white/10 bg-white/5 p-3"><div className="text-slate-400">{label}</div><div className={`mt-1 text-lg font-semibold ${label === 'Signal' ? signalClass : 'text-white'}`}>{displayMetric(label, value, fallbackText)}</div></div>)}</div>
        </div>
      </div>
    </div>
  )
}
