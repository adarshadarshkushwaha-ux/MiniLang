// Tidy-tree layout for the AST: leaves get consecutive slots, parents are centred over their children.
const NODE_W = 132
const NODE_H = 35
const GAP_X = 52
const GAP_Y = 38

const KIND = {
  decl: ['Program', 'FnDecl', 'VarDecl'],
  control: ['Block', 'If', 'While', 'For', 'Try', 'Return', 'Break', 'Continue', 'Throw', 'ExprStmt'],
  leaf: ['Literal', 'Identifier'],
}

export function kindOf(type) {
  return Object.keys(KIND).find((k) => KIND[k].includes(type)) || 'expr'
}

const COLOR = { decl: '--accent', control: '--warn', leaf: '--sky', expr: '--violet' }

export function layoutTree(root) {
  const nodes = []
  const edges = []
  let nextY = 0

  function place(n, depth) {
    const kids = n.children.map((c) => place(c, depth + 1))
    const y = kids.length === 0 ? (nextY += NODE_H + GAP_Y) - (NODE_H + GAP_Y) : (kids[0].y + kids[kids.length - 1].y) / 2
    const c = COLOR[kindOf(n.type)]
    nodes.push({
      id: n.id,
      position: { x: depth * (NODE_W + GAP_X), y },
      targetPosition: 'left', sourcePosition: 'right',
      data: { label: n.label, line: n.line },
      draggable: false,
      style: {
        width: NODE_W, height: NODE_H, display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: '0 6px', borderRadius: 9, textAlign: 'center', overflow: 'hidden',
        border: `1.5px solid rgb(var(${c}))`, background: `color-mix(in srgb, rgb(var(${c})) 13%, rgb(var(--panel)))`, color: 'rgb(var(--ink))',
      },
    })
    kids.forEach((k, i) => edges.push({
      id: `${n.id}-${k.id}`, source: n.id, target: k.id, label: n.children[i].edge, type: 'smoothstep',
    }))
    return { id: n.id, y }
  }

  place(root, 0)
  return { nodes, edges }
}
