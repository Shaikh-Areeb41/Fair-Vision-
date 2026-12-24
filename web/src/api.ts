import type { components } from './api-types'

type S = components['schemas']
export type FileOut = S['FileOut']
export type SetupIn = S['SetupIn']
export type CheckOut = S['CheckOut']
export type Step = S['Step']
export type ViewOut = S['ViewOut']
export type PersonOut = S['PersonOut']
export type Recent = S['Recent']
export type Preview = S['PreviewOut']
export type ModelIn = S['ModelIn']
export type Decision = S['Decision']

export class ApiError extends Error {
  constructor(public code: string, message: string) { super(message) }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try { res = await fetch('/api' + path, init) } catch { throw new ApiError('offline', '') }
  if (res.status === 204) return undefined as T
  const body = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(body?.detail?.code ?? (res.status === 413 ? 'too_large' : 'failed'), body?.detail?.message ?? '')
  return body as T
}

const post = <T,>(path: string, body?: unknown) =>
  call<T>(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body === undefined ? undefined : JSON.stringify(body) })

/** Which answers the screen is showing. */
export type View = { name: string; gender: boolean; sim: boolean; flip: boolean; loans: number }
const query = (v: View) => new URLSearchParams({ name: v.name, gender: String(v.gender), sim: String(v.sim), flip: String(v.flip), loans: String(v.loans) }).toString()

export const api = {
  upload: (file: File) => { const form = new FormData(); form.append('file', file); return call<FileOut>('/files', { method: 'POST', body: form }) },
  sample: () => post<FileOut>('/sample'),
  preview: (id: string) => call<Preview>(`/files/${id}/preview`),
  start: (body: { file_id: string; setup: SetupIn; model: ModelIn; consent: boolean }) => post<{ id: string }>('/checks', body),
  recent: () => call<Recent[]>('/checks'),
  get: (id: string) => call<CheckOut>(`/checks/${id}`),
  stop: (id: string) => post<void>(`/checks/${id}/stop`),
  remove: (id: string) => call<void>(`/checks/${id}`, { method: 'DELETE' }),
  view: (id: string, v: View) => call<ViewOut>(`/checks/${id}/view?${query(v)}`),
  person: (id: string, row: number, v: View) => call<PersonOut>(`/checks/${id}/people/${row}?${query(v)}`),
  decide: (id: string, body: { view: string; name: string; reason: string }) => post<Decision>(`/checks/${id}/decision`, body),
  events(id: string, onStep: (s: Step) => void, onEnd: () => void) {
    const source = new EventSource(`/api/checks/${id}/events`)
    let count = 0, seen = 0
    source.onopen = () => (count = 0)
    source.onmessage = m => {
      const e = JSON.parse(m.data)
      if (e.type === 'end') { source.close(); onEnd() } else if (++count > seen) { seen = count; onStep(e.step) }
    }
    return () => source.close()
  },
}
