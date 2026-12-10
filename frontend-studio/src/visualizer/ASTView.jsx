import { useMemo, useState } from 'react'
import { Background, Controls, MiniMap, ReactFlow } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { layoutTree } from './layout'
import Icon from '../components/Icons'

function crop(node, remaining) {
  return { ...node, children: remaining > 0 ? node.children.map(child => crop(child, remaining - 1)) : [] }
}

export default function ASTView({ ast, theme, onJump }) {
  const [depth, setDepth] = useState('2')
  const graph = useMemo(() => ast && layoutTree(depth === 'all' ? ast : crop(ast, Number(depth))), [ast, depth])
  return (
    <section className="tree-view">
      <div className="tree-tools"><h3>Syntax tree</h3>
        <select value={depth} aria-label="Syntax tree depth" onChange={e => setDepth(e.target.value)}>
          <option value="1">1 level</option><option value="2">2 levels</option><option value="all">Full tree</option>
        </select>
      </div>
      <div className="tree-canvas">
        {graph ? (
          <ReactFlow key={`${depth}-${graph.nodes.length}`} nodes={graph.nodes} edges={graph.edges} colorMode={theme}
            fitView fitViewOptions={{ padding: 0.12, maxZoom: 1 }} minZoom={0.04}
            nodesDraggable={false} nodesConnectable={false} elementsSelectable
            onNodeClick={(_, node) => node.data.line > 0 && onJump(node.data.line)}>
            <Background gap={18} size={1} color="rgb(var(--grid))" />
            <Controls showInteractive={false} />
            {depth === 'all' && <MiniMap pannable zoomable style={{ width: 100, height: 65 }} nodeColor={() => 'rgb(var(--mute))'} />}
          </ReactFlow>
        ) : <div className="tree-empty"><Icon name="tree" size={28}/><p>Your syntax tree appears when the code parses.</p></div>}
      </div>
      <div className="tree-legend" aria-label="Node types">{['Declaration','Control','Value','Expression'].map((label,i) =>
        <span key={label}><i className={`node-color color-${i}`} />{label}</span>
      )}</div>
    </section>
  )
}
