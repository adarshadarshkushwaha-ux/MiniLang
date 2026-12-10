import Icon from '../components/Icons'

const STAGE = { lexer: 'Lexical', parser: 'Syntax', semantic: 'Semantic', runtime: 'Runtime' }

export default function ProblemsPanel({ diagnostics, onJump }) {
  if (!diagnostics.length) {
    return <p className="p-3 text-mute">No problems found. Syntax and semantic checks run as you type.</p>
  }
  return (
    <ul className="h-full overflow-auto m-0 p-0 list-none">
      {diagnostics.map((d, i) => (
        <li key={i}>
          <button onClick={() => d.line > 0 && onJump(d.line)}
            className="w-full flex items-start gap-2 px-3 py-1.5 text-left hover:bg-raised border-b border-line/50">
            <span className={d.severity === 'error' ? 'text-bad mt-0.5' : 'text-warn mt-0.5'}>
              <Icon name={d.severity === 'error' ? 'error' : 'warn'} />
            </span>
            <span className="flex-1 min-w-0">
              <span className="block">{d.message}</span>
              <span className="block text-[12px] text-mute">{STAGE[d.stage] || d.stage} error {d.code}, line {d.line}, column {d.col}</span>
            </span>
          </button>
        </li>
      ))}
    </ul>
  )
}
