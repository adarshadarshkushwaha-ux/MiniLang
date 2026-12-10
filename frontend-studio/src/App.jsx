import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import * as api from './services/api'
import TopBar from './components/TopBar'
import Sidebar from './components/Sidebar'
import StatusBar from './components/StatusBar'
import DebugBar from './components/DebugBar'
import Tabs from './components/Tabs'
import Icon from './components/Icons'
import ConsolePanel from './panels/ConsolePanel'
import ProblemsPanel from './panels/ProblemsPanel'
import TokensPanel from './panels/TokensPanel'
import IRPanel from './panels/IRPanel'
import VariablesPanel from './panels/VariablesPanel'
import TracePanel from './panels/TracePanel'
import ASTView from './visualizer/ASTView'

const CodeEditor = lazy(() => import('./editor/CodeEditor'))

const STARTER = `// Print a greeting for each person.
fn greet(name) {
    return "Hello, " + name + "!";
}

let people = ["Ada", "Alan", "Grace"];
for (let i = 0; i < len(people); i += 1) {
    print(greet(people[i]));
}
`

const store = {
  get: (k, d) => { try { return localStorage.getItem(k) ?? d } catch { return d } },
  set: (k, v) => { try { localStorage.setItem(k, v) } catch { /* storage unavailable */ } },
}

export default function App() {
  const [source, setSource] = useState(() => store.get('minilang.source', STARTER))
  const [baseline, setBaseline] = useState(source)
  const [file, setFile] = useState({ id: null, name: 'untitled.ml' })
  const [theme, setTheme] = useState(() => store.get('minilang.theme', 'dark'))
  const [engine, setEngine] = useState('vm')
  const [optimize, setOptimize] = useState(true)
  const [analysis, setAnalysis] = useState(null)
  const [execution, setExecution] = useState(null)
  const [busy, setBusy] = useState(null)
  const [dbg, setDbg] = useState(null)
  const [samples, setSamples] = useState([])
  const [saved, setSaved] = useState([])
  const [bottomTab, setBottomTab] = useState('console')
  const [rightTab, setRightTab] = useState('ast')
  const [apiError, setApiError] = useState(null)
  const [toast, setToast] = useState(null)
  const [cleared, setCleared] = useState(false)
  const [explorerOpen, setExplorerOpen] = useState(() => window.innerWidth >= 1200)
  const revealRef = useRef(null)
  const reqId = useRef(0)

  const jump = useCallback((line) => revealRef.current?.(line), [])
  const flash = useCallback((msg) => { setToast(msg); setTimeout(() => setToast(null), 2500) }, [])

  // theme + persistence
  useEffect(() => { document.documentElement.dataset.theme = theme; store.set('minilang.theme', theme) }, [theme])
  useEffect(() => { store.set('minilang.source', source) }, [source])

  const refreshSaved = useCallback(() => api.listPrograms().then(setSaved).catch(() => {}), [])
  useEffect(() => {
    api.getSamples().then(setSamples).catch((e) => setApiError(e.message))
    refreshSaved()
  }, [refreshSaved])

  // live analysis (tokens, AST, IR, diagnostics) while typing
  useEffect(() => {
    const id = ++reqId.current
    const t = setTimeout(async () => {
      try {
        const r = await api.compileProgram(source, optimize)
        if (id === reqId.current) { setAnalysis(r); setApiError(null) }
      } catch (e) {
        if (id === reqId.current) setApiError(e.message)
      }
    }, 500)
    return () => clearTimeout(t)
  }, [source, optimize])

  const handleChange = (v) => { setSource(v); if (dbg) setDbg(null) }
  const diagnostics = analysis?.diagnostics || []
  const errorCount = diagnostics.filter((d) => d.severity === 'error').length

  // ---- run / debug ----
  const run = useCallback(async () => {
    if (busy) return
    setBusy('run'); setDbg(null); setCleared(false)
    try {
      const r = await api.runProgram(source, engine, optimize)
      reqId.current++
      setAnalysis(r); setExecution(r.execution); setApiError(null)
      setBottomTab(r.execution ? 'console' : 'problems')
    } catch (e) { setApiError(e.message); setExecution(null) } finally { setBusy(null) }
  }, [busy, source, engine, optimize])

  const startDebug = async () => {
    if (busy) return
    setBusy('debug'); setCleared(false)
    try {
      const r = await api.debugProgram(source, optimize)
      reqId.current++
      setAnalysis(r); setExecution(r.execution); setApiError(null)
      if (r.execution?.trace?.length) {
        setDbg({ trace: r.execution.trace, index: 0, truncated: r.execution.trace_truncated })
        setRightTab('variables'); setBottomTab('console')
      } else {
        setBottomTab(r.execution ? 'console' : 'problems')
      }
    } catch (e) { setApiError(e.message) } finally { setBusy(null) }
  }

  const stepTo = (i) => setDbg((d) => d && { ...d, index: Math.max(0, Math.min(d.trace.length - 1, i)) })
  const stepOverLine = () => {
    const t = dbg.trace
    const { line, stack } = t[dbg.index]
    let i = dbg.index + 1
    while (i < t.length - 1 && (t[i].stack.length > stack.length || t[i].line === line || t[i].line === 0)) i++
    stepTo(i)
  }
  const current = dbg ? dbg.trace[dbg.index] : null

  const consoleText = useMemo(() => {
    if (cleared || !execution) return ''
    if (!dbg) return execution.output
    const lines = execution.output.split('\n')
    return lines.slice(0, current.output_len).map((l) => l + '\n').join('')
  }, [cleared, execution, dbg, current])

  // ---- files ----
  const load = (src, name, id = null) => {
    if (window.innerWidth < 1200) setExplorerOpen(false)
    setSource(src); setBaseline(src); setFile({ id, name }); setDbg(null); setExecution(null); setCleared(false)
  }
  const confirmDiscard = () => source === baseline || window.confirm('Discard unsaved changes?')
  const pickSample = (id) => {
    const s = samples.find((x) => x.id === id)
    if (s && confirmDiscard()) load(s.source, s.name)
  }
  const pickSaved = async (id) => {
    if (!confirmDiscard()) return
    try { const p = await api.getProgram(id); load(p.source, p.name, p.id) } catch (e) { flash(e.message) }
  }
  const deleteSaved = async (p) => {
    if (!window.confirm(`Delete ${p.name}?`)) return
    try {
      await api.deleteProgram(p.id)
      if (file.id === p.id) setFile({ id: null, name: p.name })
      refreshSaved(); flash(`Deleted ${p.name}`)
    } catch (e) { flash(e.message) }
  }
  const save = useCallback(async () => {
    let name = file.name
    if (!file.id) {
      name = window.prompt('Save program as', file.name)
      if (!name) return
      if (!name.includes('.')) name += '.ml'
    }
    try {
      const p = file.id ? await api.updateProgram(file.id, name, source) : await api.saveProgram(name, source)
      setFile({ id: p.id, name: p.name }); setBaseline(source); refreshSaved(); flash(`Saved ${p.name}`)
    } catch (e) { flash(e.message) }
  }, [file, source, refreshSaved, flash])
  const reset = () => {
    if (source !== baseline && !window.confirm('Restore the last loaded or saved version?')) return
    setSource(baseline); setDbg(null); setExecution(null)
  }
  const newFile = () => { if (confirmDiscard()) load('', 'untitled.ml') }

  const bottomTabs = [
    { id: 'console', label: 'Console' },
    { id: 'problems', label: 'Problems', badge: diagnostics.length, badgeTone: errorCount ? 'bad' : 'warn' },
  ]
  const rightTabs = [
    { id: 'ast', label: 'Tree' }, { id: 'tokens', label: 'Tokens' }, { id: 'variables', label: 'Variables' },
    { id: 'ir', label: 'IR' }, { id: 'trace', label: 'Trace' },
  ]

  return (
    <div className="studio">
      <TopBar theme={theme} onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
        explorerOpen={explorerOpen} onToggleExplorer={() => setExplorerOpen(!explorerOpen)} />
      <div className="studio-space">
        <div className="workspace-heading">
          <h1>Compiler playground<span aria-hidden="true">.</span></h1>
          <div className="workspace-actions">
            <button className="btn" onClick={save} title="Save program (Ctrl/Cmd + S)"><Icon name="save" />Save</button>
            <button className="btn" disabled={!!busy || !!dbg} onClick={startDebug}><Icon name="bug" />{busy === 'debug' ? 'Tracing…' : 'Debug'}</button>
            <button className="btn run-button" disabled={!!busy} onClick={run} title="Run (Ctrl/Cmd + Enter)">
              <Icon name="play" size={13} />{busy === 'run' ? 'Running…' : 'Run program'}
            </button>
          </div>
        </div>
        <div className={`workbench ${explorerOpen ? 'with-explorer' : ''}`}>
          {explorerOpen && <Sidebar samples={samples} saved={saved} activeName={file.name}
            onPickSample={pickSample} onPickSaved={pickSaved} onDeleteSaved={deleteSaved} onNew={newFile} />}
          <main className="editor-column">
            <section className="editor-card card" aria-label="Source editor">
              <div className="editor-heading">
                <span className="file-emblem" aria-hidden="true"><Icon name="code" size={18}/></span>
                <h2 title={file.name}>{file.name}</h2>
                {source !== baseline && <span className="edit-dot" title="Unsaved changes" aria-label="Unsaved changes"/>}
                <button className="small-action" onClick={reset} title="Restore the last loaded or saved version" aria-label="Reset program"><Icon name="reset" /></button>
              </div>
            {dbg && (
              <DebugBar dbg={dbg} onStep={() => stepTo(dbg.index + 1)} onBack={() => stepTo(dbg.index - 1)}
                onOver={stepOverLine} onContinue={() => stepTo(dbg.trace.length - 1)} onStop={() => setDbg(null)} />
            )}
            <div className="editor-area">
              <Suspense fallback={<p className="p-3 text-mute" role="status">Opening editor…</p>}>
                <CodeEditor value={source} onChange={handleChange} theme={theme} diagnostics={diagnostics}
                debugLine={current && current.line > 0 ? current.line : null} revealRef={revealRef} onRun={run} onSave={save} />
              </Suspense>
            </div>
            <div className="runtime-settings">
                <label><Icon name="chip" /><span>Engine</span>
                  <select value={engine} onChange={e => setEngine(e.target.value)} disabled={!!dbg}>
                    <option value="vm">Bytecode VM</option><option value="interpreter">Interpreter</option>
                  </select>
                </label>
                <label className="optimize"><input type="checkbox" checked={optimize} onChange={e => setOptimize(e.target.checked)} /><span>Optimize</span></label>
              </div>
            </section>
            <section className="console-card card" aria-label="Program output">
              <Tabs tabs={bottomTabs} active={bottomTab} onChange={setBottomTab} />
              <div className="flex-1 min-h-0">
                {bottomTab === 'console'
                  ? <ConsolePanel text={consoleText} execution={cleared ? null : execution}
                      cleared={cleared} apiError={apiError} atEnd={!dbg || dbg.index >= dbg.trace.length - 1}
                      compileFailed={analysis && analysis.failed_stage} busy={busy} debugging={!!dbg} onClear={() => setCleared(true)} />
                  : <ProblemsPanel diagnostics={diagnostics} onJump={jump} />}
              </div>
            </section>
          </main>

          <aside className="inspector card" aria-label="Compiler inspector">
            <div className="section-title"><span className="inspector-mark"><Icon name="tree" size={18} /></span><h2>Compiler inspector</h2></div>
            <Tabs tabs={rightTabs} active={rightTab} onChange={setRightTab} />
            <div className="flex-1 min-h-0">
              {rightTab === 'ast' && <ASTView ast={analysis?.ast} theme={theme} onJump={jump} />}
              {rightTab === 'tokens' && <TokensPanel tokens={analysis?.tokens} onJump={jump} />}
              {rightTab === 'variables' && <VariablesPanel step={current} finalVars={execution?.variables} />}
              {rightTab === 'ir' && <IRPanel analysis={analysis} onJump={jump} />}
              {rightTab === 'trace' && <TracePanel dbg={dbg} onSelect={stepTo} />}
            </div>
          </aside>
        </div>
      </div>

      <StatusBar engine={engine} busy={busy} dbg={dbg} execution={execution} analysis={analysis} apiError={apiError} optimize={optimize} />
      {toast && <div role="status" className="fixed bottom-10 left-1/2 -translate-x-1/2 rounded bg-raised border border-line px-3 py-2 text-[13px] shadow-lg">{toast}</div>}
    </div>
  )
}
