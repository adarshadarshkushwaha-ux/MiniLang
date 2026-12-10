import { useState } from 'react'
import Icon from './Icons'

export default function Sidebar({ samples, saved, activeName, onPickSample, onPickSaved, onDeleteSaved, onNew }) {
  const [query, setQuery] = useState('')
  const filter = (entry) => entry.name.toLowerCase().includes(query.trim().toLowerCase())
  const visibleSamples = samples.filter(filter)
  const visibleSaved = saved.filter(filter)

  return (
    <nav id="explorer" className="explorer card" aria-label="File explorer">
      <div className="section-title"><Icon name="folder" /><h2>Explorer</h2>
        <button className="small-action" onClick={onNew} title="New program" aria-label="New program"><Icon name="plus" /></button>
      </div>
      <label className="file-search"><Icon name="search" size={14} />
        <input aria-label="Find a program" placeholder="Find a program…" value={query} onChange={(e) => setQuery(e.target.value)} />
      </label>
      <div className="file-groups">
        <h3>My programs <span>{saved.length}</span></h3>
        {visibleSaved.length === 0 && <p className="rail-note">{query ? 'No matches.' : 'Save your first program to find it here.'}</p>}
        {visibleSaved.map((p) => (
          <div key={p.id} className={`file-row ${activeName === p.name ? 'selected' : ''}`}>
            <button className="file-open" onClick={() => onPickSaved(p.id)}><Icon name="file" /><span>{p.name}</span></button>
            <button className="delete-file" onClick={() => onDeleteSaved(p)} aria-label={`Delete ${p.name}`}><Icon name="trash" size={13} /></button>
          </div>
        ))}
        <h3>Samples <span>{samples.length}</span></h3>
        {visibleSamples.map((s) => (
          <button key={s.id} className={`file-row sample ${activeName === s.name ? 'selected' : ''}`} onClick={() => onPickSample(s.id)} title={s.description || s.name}>
            <Icon name="code" size={14} /><span>{s.name}</span>
          </button>
        ))}
        {!visibleSamples.length && <p className="rail-note">{query ? 'No matches.' : 'No samples available.'}</p>}
      </div>
    </nav>
  )
}
