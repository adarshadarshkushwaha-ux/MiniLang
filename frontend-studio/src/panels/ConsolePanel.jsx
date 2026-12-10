import Icon from '../components/Icons'

export default function ConsolePanel({ text, execution, compileFailed, busy, onClear, debugging, atEnd, cleared, apiError }) {
  const err = !debugging || atEnd ? execution?.error : null
  const status = busy ? (busy === 'debug' ? 'Recording trace…' : 'Running…') : debugging ? 'Output so far' : execution ? `Finished in ${execution.time_ms} ms` : 'Standard output'
  let empty = 'Run your program to see its output here.'
  if (apiError) empty = apiError
  else if (busy) empty = 'Waiting for the runtime…'
  else if (compileFailed) empty = 'Open Problems to see what needs fixing.'
  else if (cleared) empty = 'Console cleared.'
  else if (debugging) empty = 'No output at this step.'
  else if (execution) empty = 'Your program finished without printing anything.'

  return (
    <div className="console-body">
      <div className="console-meta"><span><Icon name="terminal" size={13} />{status}</span>
        <button onClick={onClear} disabled={!execution && !text} title="Clear console output"><Icon name="eraser" size={13} />Clear</button>
      </div>
      <pre className="console-output" aria-live="polite">{text}{err && <span className="text-bad">{`${err.code} (line ${err.line}, col ${err.col}): ${err.message}\n`}</span>}
        {!text && !err && <span className={apiError ? 'text-bad' : 'text-mute'}>{empty}</span>}
      </pre>
    </div>
  )
}
