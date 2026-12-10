import { useEffect, useRef, useState } from 'react'
import Editor, { loader } from '@monaco-editor/react'
import * as monaco from 'monaco-editor/editor'
import 'monaco-editor/features/register.all'
import EditorWorker from 'monaco-editor/editor/editor.worker.js?worker'
import { LANG_ID, registerMiniLang } from './minilang'

self.MonacoEnvironment = { getWorker: () => new EditorWorker() }
loader.config({ monaco })

/**
 * Monaco wrapper: MiniLang highlighting, diagnostics as markers, debugger line highlight.
 * `revealRef.current(line)` lets other panels jump to a source line.
 */
export default function CodeEditor({ value, onChange, theme, diagnostics, debugLine, revealRef, onRun, onSave }) {
  const editorRef = useRef(null)
  const monacoRef = useRef(null)
  const decoRef = useRef([])
  const runRef = useRef(onRun)
  const saveRef = useRef(onSave)
  const [ready, setReady] = useState(false)
  runRef.current = onRun
  saveRef.current = onSave

  const handleMount = (editor, monaco) => {
    editorRef.current = editor
    monacoRef.current = monaco
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => runRef.current?.())
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => saveRef.current?.())
    if (revealRef) {
      revealRef.current = (line) => {
        editor.revealLineInCenter(line)
        editor.setPosition({ lineNumber: line, column: 1 })
        editor.focus()
      }
    }
    setReady(true)
  }

  // Diagnostics -> squiggles
  useEffect(() => {
    const monaco = monacoRef.current
    const model = editorRef.current?.getModel()
    if (!ready || !monaco || !model) return
    const markers = (diagnostics || [])
      .filter((d) => d.line > 0 && d.line <= model.getLineCount())
      .map((d) => {
        const col = Math.max(1, d.col)
        const word = model.getWordAtPosition({ lineNumber: d.line, column: col })
        return {
          severity: d.severity === 'error' ? monaco.MarkerSeverity.Error : monaco.MarkerSeverity.Warning,
          message: `${d.code}: ${d.message}`,
          startLineNumber: d.line, startColumn: col,
          endLineNumber: d.line, endColumn: word ? Math.max(word.endColumn, col + 1) : col + 1,
        }
      })
    monaco.editor.setModelMarkers(model, 'minilang', markers)
  }, [diagnostics, ready, value])

  // Debugger current line
  useEffect(() => {
    const editor = editorRef.current
    const monaco = monacoRef.current
    if (!ready || !editor) return
    const next = debugLine
      ? [{ range: new monaco.Range(debugLine, 1, debugLine, 1), options: { isWholeLine: true, className: 'debug-line', glyphMarginClassName: 'debug-glyph' } }]
      : []
    decoRef.current = editor.deltaDecorations(decoRef.current, next)
    if (debugLine) editor.revealLineInCenterIfOutsideViewport(debugLine)
  }, [debugLine, ready])

  return (
    <Editor
      height="100%"
      language={LANG_ID}
      theme={theme === 'dark' ? 'minilang-dark' : 'minilang-light'}
      value={value}
      onChange={(v) => onChange(v ?? '')}
      beforeMount={registerMiniLang}
      onMount={handleMount}
      options={{
        fontFamily: '"JetBrains Mono", ui-monospace, Menlo, monospace',
        fontSize: 14, lineHeight: 24, lineNumbersMinChars: 3, tabSize: 4, insertSpaces: true,
        autoIndent: 'full', formatOnType: true, glyphMargin: true,
        minimap: { enabled: false }, scrollBeyondLastLine: false, automaticLayout: true,
        padding: { top: 18 }, bracketPairColorization: { enabled: true }, renderLineHighlight: 'line',
        smoothScrolling: true, fixedOverflowWidgets: true,
      }}
    />
  )
}
