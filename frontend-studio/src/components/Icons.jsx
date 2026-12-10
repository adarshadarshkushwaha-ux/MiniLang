const PATHS = {
  explorer: ['M2 3h12v10H2zM6 3v10'],
  folder: ['M1.5 4h5l1.5 2h6v7h-12z'],
  plus: ['M8 3v10M3 8h10'],
  code: ['M5.5 4L2 8l3.5 4M10.5 4L14 8l-3.5 4'],
  tree: ['M6 1.5h4v3H6zM1.5 11.5h4v3h-4zM10.5 11.5h4v3h-4zM8 4.5v3.5M3.5 11.5V8h9v3.5'],
  terminal: ['M2.5 4l4 4-4 4M8.5 12h5'],
  search: ['M10.6 10.6l3.4 3.4M12 7a5 5 0 1 1-10 0 5 5 0 0 1 10 0z'],
  chip: ['M4 4h8v8H4zM6 1v3M10 1v3M6 12v3M10 12v3M1 6h3M1 10h3M12 6h3M12 10h3'],
  close: ['M4 4l8 8M12 4l-8 8'],
  book: ['M1 3c3-1 5-1 7 1 2-2 4-2 7-1v10c-3-1-5-1-7 1-2-2-4-2-7-1zM8 4v10'],
  check: ['M2.5 8l3.5 3.5 7.5-8'],
  play: ['M4 3l9 5-9 5z', 'fill'],
  bug: ['M5 6h6v4a3 3 0 0 1-6 0V6zM8 3v3M3 8h2M11 8h2M4 12l1.5-1M12 12l-1.5-1'],
  reset: ['M3 8a5 5 0 1 0 1.5-3.5M3 3v3h3'],
  sun: ['M8 5.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM8 1.5V3M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1 1M11.6 11.6l1 1M3.4 12.6l1-1M11.6 4.4l1-1'],
  moon: ['M13 9.5A5.5 5.5 0 0 1 6.5 3 5.5 5.5 0 1 0 13 9.5z'],
  save: ['M3 2h8l2 2v9H3zM5 2v4h5V2M5 13V9h6v4'],
  trash: ['M3 4h10M6 4V2.5h4V4M4.5 4l.5 9h6l.5-9'],
  step: ['M3 8h8M8 4l4 4-4 4'],
  over: ['M2 11a6 6 0 0 1 12 0M11 8l3 3-3 3'],
  back: ['M13 8H5M8 4L4 8l4 4'],
  stop: ['M4 4h8v8H4z', 'fill'],
  cont: ['M3 3l6 5-6 5zM9 3l5 5-5 5z', 'fill'],
  file: ['M4 2h5l3 3v9H4zM9 2v3h3'],
  error: ['M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM5.5 5.5l5 5M10.5 5.5l-5 5'],
  warn: ['M8 2l6.5 11.5h-13zM8 6.5v3M8 11.5v.5'],
  eraser: ['M3 12l6-8 4 3-5 6H3zM6 15h8'],
}

export default function Icon({ name, size = 15 }) {
  const [d, mode] = PATHS[name] || ['']
  const fill = mode === 'fill'
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden="true"
      fill={fill ? 'currentColor' : 'none'} stroke={fill ? 'none' : 'currentColor'}
      strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d={d} />
    </svg>
  )
}
