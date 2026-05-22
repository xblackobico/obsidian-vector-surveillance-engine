function forecastStats(row = {}) {
  const current = Number(row.forecast_current_30 ?? row.current_price ?? 0)
  const base = Number(row.forecast_base_30 ?? row.price_base ?? 0)
  const confidence = Number(row.forecast_confidence_30 ?? row.forecast_confidence ?? row.confidence ?? 0)
  const upside = current > 0 && base > 0 ? ((base / current) - 1) * 100 : null
  return { current, base, confidence, upside }
}

export function qualifiesStrongBuy(row = {}) {
  const score = Number(row.opportunity_score ?? 0)
  const valuation = Number(row.valuation_score ?? 0)
  const growth = Number(row.growth_score ?? 0)
  const momentum = Number(row.momentum_score ?? 0)
  const quality = Number(row.quality_score ?? 0)
  const risk = Number(row.risk_score ?? 0)
  const { confidence, upside } = forecastStats(row)
  if (score < 60 || risk < 40) return false
  return (momentum >= 60 && upside != null && upside >= 4 && confidence >= 68) || (quality >= 80 && growth >= 75) || (valuation >= 75 && momentum >= 63)
}

export function deriveSignal(row = {}) {
  const score = Number(row.opportunity_score ?? 0)
  const momentum = Number(row.momentum_score ?? 0)
  const risk = Number(row.risk_score ?? 0)
  const quality = Number(row.quality_score ?? 0)
  const { upside } = forecastStats(row)
  if (qualifiesStrongBuy(row)) return 'STRONG BUY'
  if (score >= 57 && momentum >= 54 && risk >= 30 && (upside == null || upside >= -1 || quality >= 70)) return 'BUY'
  if (score >= 45) return 'HOLD'
  return 'WATCH'
}

export function displaySignal(row = {}) {
  const raw = String(row.signal || '').trim().toUpperCase()
  if (qualifiesStrongBuy(row)) return 'STRONG BUY'
  if (raw === 'BUY') return 'BUY'
  if (raw === 'HOLD' || raw === 'WATCH' || !raw || raw === 'STRONG BUY') return deriveSignal(row)
  return raw
}

export function signalClassName(signal) {
  const s = String(signal || '').toUpperCase()
  if (s.includes('STRONG BUY')) return 'border-emerald-300/40 bg-emerald-400/15 text-emerald-100'
  if (s === 'BUY') return 'border-emerald-400/30 bg-emerald-400/10 text-emerald-200'
  if (s.includes('HOLD')) return 'border-amber-400/30 bg-amber-400/10 text-amber-200'
  if (s.includes('SELL') || s.includes('TRIM') || s.includes('DEFEND')) return 'border-rose-400/30 bg-rose-400/10 text-rose-200'
  return 'border-cyan-500/30 bg-cyan-500/10 text-cyan-200'
}

export function signalTextClass(signal) {
  const s = String(signal || '').toUpperCase()
  if (s.includes('STRONG BUY') || s === 'BUY' || s.includes('ACCUMULATE') || s.includes('ADD ON STRENGTH')) return 'text-emerald-200'
  if (s.includes('HOLD') || s.includes('MONITOR')) return 'text-amber-200'
  if (s.includes('SELL') || s.includes('TRIM') || s.includes('DEFEND')) return 'text-rose-200'
  return 'text-cyan-200'
}
