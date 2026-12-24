import { useEffect, useRef, useState } from 'react'
import { ArrowRight, Upload } from 'lucide-react'
import { api, ApiError, type FileOut, type Recent } from './api'
import { useT } from './i18n'
import Notice from './Notice'

export default function Landing({ onFile, open }: { onFile: (f: FileOut) => void; open: (id: string) => void }) {
  const t = useT(), input = useRef<HTMLInputElement>(null)
  const [recent, setRecent] = useState<Recent[]>([]), [busy, setBusy] = useState(false), [error, setError] = useState<ApiError | null>(null), [over, setOver] = useState(false)
  const load = async (get: () => Promise<FileOut>) => { setBusy(true); setError(null); try { onFile(await get()) } catch (e) { setError(e as ApiError) } finally { setBusy(false) } }
  const take = (file?: File) => { if (file) load(() => api.upload(file)) }
  useEffect(() => { api.recent().then(setRecent).catch(e => setError(e)) }, [])
  useEffect(() => {
    const drag = (e: DragEvent) => { e.preventDefault(); setOver(e.type === 'dragover') }
    const drop = (e: DragEvent) => { e.preventDefault(); setOver(false); take(e.dataTransfer?.files[0]) }
    addEventListener('dragover', drag); addEventListener('dragleave', drag); addEventListener('drop', drop)
    return () => { removeEventListener('dragover', drag); removeEventListener('dragleave', drag); removeEventListener('drop', drop) }
  }, [])
  return <main className={'stage landing' + (over ? ' over' : '')}><div className="hero">
    <h1>{t('question')}</h1><p>{t('lead')}</p>
    <div className="actions"><button className="pri big" disabled={busy} onClick={() => load(api.sample)}>{busy ? t('working') : t('trySample')}<ArrowRight size={20} /></button>
      <button className="second" disabled={busy} onClick={() => input.current?.click()}><Upload size={18} />{t('chooseCsv')}</button></div>
    <input ref={input} type="file" accept=".csv" hidden onChange={e => { take(e.target.files?.[0]); e.target.value = '' }} />
    <small>{over ? t('drop') : t('synthetic')}</small>
    {error && <Notice code={error.code} detail={error.code === 'group_value' ? error.message : undefined} />}
    {recent.length > 0 && <section className="recent"><h2>{t('recent')}</h2><ul>{recent.slice(0, 5).map(r => <li key={r.id}><button onClick={() => open(r.id)}><span dir="auto">{r.file_name}</span><small>{r.created.slice(0, 10)}{r.verdict ? ' · ' + t(r.verdict.startsWith('unfair') ? 'unfair' : r.verdict.startsWith('no meaningful') ? 'nogap' : 'unsure') : ''}</small></button></li>)}</ul></section>}
  </div></main>
}
