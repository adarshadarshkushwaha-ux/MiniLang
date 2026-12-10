const TONE = { keyword: 'text-accent', literal: 'text-warn', identifier: 'text-ink', operator: 'text-ok', punctuation: 'text-mute', eof: 'text-mute' }

export default function TokensPanel({ tokens, onJump }) {
  if (!tokens?.length) return <p className="p-3 text-mute">Tokens appear here once the lexer has run.</p>
  return (
    <div className="h-full overflow-auto">
      <table className="code w-full border-collapse">
        <thead className="sticky top-0 bg-panel text-mute text-left">
          <tr><th className="px-3 py-1 font-medium">Line:Col</th><th className="px-2 font-medium">Type</th><th className="px-2 font-medium">Lexeme</th></tr>
        </thead>
        <tbody>
          {tokens.map((t, i) => (
            <tr key={i} className="cursor-pointer hover:bg-raised" onClick={() => onJump(t.line)}>
              <td className="px-3 text-mute">{t.line}:{t.col}</td>
              <td className={`px-2 ${TONE[t.category]}`}>{t.type}</td>
              <td className="px-2 whitespace-pre">{t.lexeme}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
