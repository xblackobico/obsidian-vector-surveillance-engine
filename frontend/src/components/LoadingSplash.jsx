export default function LoadingSplash() {
  return (
    <div className="fixed inset-0 z-[100] flex flex-col items-center justify-center bg-[#03060b]">
      <img src="/shield-logo.png" alt="Obsidian Vector" className="h-40 w-40 animate-pulse object-contain drop-shadow-[0_0_54px_rgba(59,130,246,0.24)]" />
      <div className="mt-7 text-3xl font-extrabold tracking-wide text-white">OBSIDIAN VECTOR</div>
      <div className="mt-2 text-sm uppercase tracking-[0.42em] text-slate-400">Surveillance Engine</div>
      <div className="mt-8 text-sm text-slate-500">Loading market intelligence workspace...</div>
    </div>
  )
}
