import { useState } from 'react'
import Tabs from '../components/Tabs'

function Listing({ funcs, onJump, bytecode }) {
  return (
    <div className="code p-3 space-y-4">
      {funcs.map((f) => (
        <section key={f.name}>
          <div className="text-accent font-medium mb-1">{f.name === '__main__' ? 'main program' : `fn ${f.name}(${f.params.join(', ')})`}</div>
          {f.code.map((c, i) => {
            const isLabel = !bytecode && c.op === 'label'
            return (
              <button key={i} onClick={() => c.line > 0 && onJump(c.line)}
                className="flex w-full justify-between gap-3 text-left hover:bg-raised rounded px-1">
                <span className={`whitespace-pre ${isLabel ? 'text-warn' : 'pl-4'}`}>{c.text}</span>
                <span className="text-mute shrink-0">{c.line > 0 ? `line ${c.line}` : ''}</span>
              </button>
            )
          })}
        </section>
      ))}
    </div>
  )
}

export default function IRPanel({ analysis, onJump }) {
  const [tab, setTab] = useState('tac')
  const [raw, setRaw] = useState(false)
  if (!analysis?.ir?.length) return <p className="p-3 text-mute">Intermediate code is generated once the program has no syntax or semantic errors.</p>
  const opt = analysis.ir_optimized?.length ? analysis.ir_optimized : null
  const s = analysis.optimization
  return (
    <div className="h-full flex flex-col min-h-0">
      <Tabs active={tab} onChange={setTab}
        tabs={[{ id: 'tac', label: 'Three-address code' }, { id: 'bytecode', label: 'Bytecode' }, { id: 'opt', label: 'Optimizer' }]}
        right={tab === 'tac' && opt && (
          <label className="flex items-center gap-1 text-[12px] text-mute cursor-pointer">
            <input type="checkbox" checked={raw} onChange={(e) => setRaw(e.target.checked)} className="accent-[rgb(var(--accent))]" /> Show unoptimized
          </label>
        )} />
      <div className="flex-1 min-h-0 overflow-auto">
        {tab === 'tac' && <Listing funcs={raw || !opt ? analysis.ir : opt} onJump={onJump} />}
        {tab === 'bytecode' && <Listing funcs={analysis.bytecode} onJump={onJump} bytecode />}
        {tab === 'opt' && (s ? (
          <dl className="p-3 grid grid-cols-[1fr_auto] gap-y-1.5 max-w-sm">
            <dt className="text-mute">Instructions before</dt><dd className="code">{s.before}</dd>
            <dt className="text-mute">Instructions after</dt><dd className="code">{s.after}</dd>
            <dt className="text-mute">Constants folded</dt><dd className="code">{s.folded}</dd>
            <dt className="text-mute">Operands propagated</dt><dd className="code">{s.propagated}</dd>
            <dt className="text-mute">Branches resolved at compile time</dt><dd className="code">{s.branches}</dd>
            <dt className="text-mute">Unreachable instructions removed</dt><dd className="code">{s.unreachable}</dd>
            <dt className="text-mute">Dead assignments removed</dt><dd className="code">{s.dead}</dd>
          </dl>
        ) : <p className="p-3 text-mute">Turn on Optimize in the top bar to see constant folding and dead-code elimination.</p>)}
      </div>
    </div>
  )
}
