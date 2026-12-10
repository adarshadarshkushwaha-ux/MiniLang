import Icon from './Icons'

export default function DebugBar({ dbg, onStep, onBack, onOver, onContinue, onStop }) {
  const cur = dbg.trace[dbg.index]
  const atEnd = dbg.index >= dbg.trace.length - 1
  return (
    <div className="flex flex-wrap items-center gap-2 px-3 py-1.5 border-b border-line bg-warn/10">
      <span className="text-[13px] font-medium">Debugging</span>
      <button className="btn" onClick={onBack} disabled={dbg.index === 0} title="Step back"><Icon name="back" /> Back</button>
      <button className="btn" onClick={onStep} disabled={atEnd} title="Execute one instruction"><Icon name="step" /> Step</button>
      <button className="btn" onClick={onOver} disabled={atEnd} title="Run to the next source line"><Icon name="over" /> Next line</button>
      <button className="btn" onClick={onContinue} disabled={atEnd} title="Run to the end"><Icon name="cont" /> Continue</button>
      <button className="btn" onClick={onStop}><Icon name="stop" /> Stop</button>
      <span className="code text-mute ml-auto truncate">
        step {dbg.index + 1}/{dbg.trace.length}{dbg.truncated ? '+' : ''} &nbsp; {cur.fn}:{cur.line || '-'} &nbsp; {cur.instr}
      </span>
    </div>
  )
}
