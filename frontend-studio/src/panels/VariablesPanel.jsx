function Table({ title, rows }) {
  if (!rows?.length) return null
  return (
    <section className="mb-3">
      <div className="px-3 py-1 text-[12px] text-mute">{title}</div>
      <table className="code w-full border-collapse">
        <tbody>
          {rows.map((v) => (
            <tr key={v.name} className="border-t border-line/50">
              <td className="px-3 py-0.5 text-accent whitespace-nowrap">{v.name}</td>
              <td className="px-2 text-mute">{v.type}</td>
              <td className="px-2 break-all">{v.value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

export default function VariablesPanel({ step, finalVars }) {
  if (step) {
    return (
      <div className="h-full overflow-auto py-2">
        <div className="px-3 pb-2 code text-mute">Call stack: {step.stack.join(' > ')}</div>
        <Table title="Local variables" rows={step.locals} />
        <Table title="Global variables" rows={step.globals} />
        {!step.locals.length && !step.globals.length && <p className="px-3 text-mute">No variables are defined yet at this step.</p>}
      </div>
    )
  }
  if (!finalVars?.length) return <p className="p-3 text-mute">Run the program to see the final values of global variables, or press Debug to inspect them step by step.</p>
  return <div className="h-full overflow-auto py-2"><Table title="Global variables after the last run" rows={finalVars} /></div>
}
