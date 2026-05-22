function faviconFallback(url) {
  if (!url) return null
  try {
    const parsed = new URL(url)
    const domain = decodeURIComponent(parsed.pathname.replace(/^\//, '').trim())
    if (!domain) return null
    return `https://www.google.com/s2/favicons?domain=${encodeURIComponent(domain)}&sz=128`
  } catch {
    return null
  }
}

export default function TickerLogo({ ticker, companyName, logoUrl, size = 24 }) {
  const initials = (companyName || ticker || '?')
    .split(/\s+/)
    .slice(0, 2)
    .map((x) => x[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const fallbackLogo = faviconFallback(logoUrl)

  return (
    <div className="relative" style={{ width: size, height: size }}>
      {logoUrl && (
        <img
          src={logoUrl}
          alt={ticker}
          width={size}
          height={size}
          className="absolute inset-0 rounded-full bg-white object-contain ring-1 ring-white/10"
          onError={(e) => {
            if (fallbackLogo && e.currentTarget.dataset.fallbackTried !== '1') {
              e.currentTarget.dataset.fallbackTried = '1'
              e.currentTarget.src = fallbackLogo
              return
            }
            e.currentTarget.style.display = 'none'
            const fallback = e.currentTarget.parentElement?.querySelector('.fallback-avatar')
            if (fallback) fallback.style.display = 'flex'
          }}
        />
      )}
      <div
        className="fallback-avatar flex items-center justify-center rounded-full bg-cyan-500/15 text-[10px] font-bold text-cyan-200 ring-1 ring-white/10"
        style={{ width: size, height: size, display: logoUrl ? 'none' : 'flex' }}
      >
        {initials}
      </div>
    </div>
  )
}
