// Thin client for the MiniLang FastAPI backend (proxied at /api in development).
async function request(path, options = {}) {
  let res
  try {
    res = await fetch(`/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch {
    throw new Error('Cannot reach the backend. Start it with: uvicorn main:app --port 8000')
  }
  if (res.status === 204) return null
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = Array.isArray(body.detail) ? body.detail.map((d) => d.msg).join('; ') : body.detail
    throw new Error(detail || `Request failed (${res.status})`)
  }
  return body
}

const post = (path, data) => request(path, { method: 'POST', body: JSON.stringify(data) })

export const compileProgram = (source, optimize) => post('/compile', { source, optimize })
export const runProgram = (source, engine, optimize) => post('/run', { source, engine, optimize })
export const debugProgram = (source, optimize) => post('/debug', { source, optimize })
export const getSamples = () => request('/samples')
export const listPrograms = () => request('/programs')
export const getProgram = (id) => request(`/programs/${id}`)
export const saveProgram = (name, source) => post('/programs', { name, source })
export const updateProgram = (id, name, source) =>
  request(`/programs/${id}`, { method: 'PUT', body: JSON.stringify({ name, source }) })
export const deleteProgram = (id) => request(`/programs/${id}`, { method: 'DELETE' })
