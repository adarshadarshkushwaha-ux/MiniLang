export default function StatusBar({ engine, busy, dbg, execution, analysis, apiError, optimize }) {
  const errors = (analysis?.diagnostics || []).filter((d) => d.severity === 'error').length
  const warnings = (analysis?.diagnostics || []).filter((d) => d.severity === 'warning').length
  let status = 'Ready'
  if (busy === 'run') status = 'Running...'
  else if (busy === 'debug') status = 'Recording trace...'
  else if (dbg) status = `Debugging: step ${dbg.index + 1} of ${dbg.trace.length}`
  else if (execution) status = execution.error ? `Stopped: ${execution.error.code}` : 'Finished'
  return (
    <footer className="flex flex-wrap items-center gap-x-4 gap-y-0.5 px-3 py-1 border-t border-line bg-panel text-[12px] text-mute">
      <span className={apiError ? 'text-bad' : ''}>{apiError || status}</span>
      <span>{engine === 'vm' ? 'Bytecode VM' : 'Tree-walking interpreter'}{optimize ? ', optimized' : ''}</span>
      {execution && <span>Executed in {execution.time_ms} ms, {execution.steps.toLocaleString()} steps</span>}
      <span className="ml-auto">{errors} errors, {warnings} warnings</span>
    </footer>
  )
}
