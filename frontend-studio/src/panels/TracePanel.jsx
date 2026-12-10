import { useEffect, useRef } from 'react'

export default function TracePanel({ dbg, onSelect }) {
  const activeRef = useRef(null)
  useEffect(() => { activeRef.current?.scrollIntoView({ block: 'nearest' }) }, [dbg?.index])
  if (!dbg) return <p className="p-3 text-mute">Press Debug to record an execution trace. Every executed instruction is listed here and you can click one to jump to it.</p>
  return (
    <div className="h-full overflow-auto code">
      {dbg.trace.map((t, i) => (
        <button key={i} ref={i === dbg.index ? activeRef : null} onClick={() => onSelect(i)}
          className={`flex w-full gap-3 px-3 py-0.5 text-left hover:bg-raised ${i === dbg.index ? 'bg-warn/15' : ''}`}>
          <span className="w-10 shrink-0 text-right text-mute">{i + 1}</span>
          <span className="w-16 shrink-0 text-accent truncate">{t.fn}</span>
          <span className="flex-1 whitespace-pre truncate">{t.instr}</span>
          <span className="w-24 shrink-0 text-ok truncate text-right">{t.result ?? ''}</span>
        </button>
      ))}
      {dbg.truncated && <p className="px-3 py-2 text-mute">Trace limited to {dbg.trace.length} instructions. The program itself ran to completion.</p>}
    </div>
  )
}
