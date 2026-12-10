export default function Tabs({ tabs, active, onChange, right }) {
  return (
    <div className="flex items-center border-b border-line bg-panel" role="tablist">
      <div className="flex flex-1 min-w-0 overflow-x-auto">
        {tabs.map((t) => (
          <button key={t.id} role="tab" aria-selected={active === t.id} onClick={() => onChange(t.id)}
            className={`px-3 py-2 text-[13px] whitespace-nowrap border-b-2 -mb-px transition-colors ${
              active === t.id ? 'border-accent text-ink' : 'border-transparent text-mute hover:text-ink'}`}>
            {t.label}
            {t.badge > 0 && (
              <span className={`ml-1.5 rounded-full px-1.5 text-[11px] ${t.badgeTone === 'bad' ? 'bg-bad/20 text-bad' : 'bg-warn/20 text-warn'}`}>{t.badge}</span>
            )}
          </button>
        ))}
      </div>
      {right && <div className="px-2 flex items-center gap-1">{right}</div>}
    </div>
  )
}
