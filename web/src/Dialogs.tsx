import { useEffect, useRef, useState } from 'react'
import { X } from 'lucide-react'
import { api, ApiError, type CheckOut, type Decision } from './api'
import { useT } from './i18n'
import Notice from './Notice'

export type Act = [string, () => void]

/** The native dialog element traps focus, closes on Escape and returns focus. */
function Modal({ label, className, close, children }: { label: string; className: string; close: () => void; children: React.ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => { const d = ref.current!, old = document.activeElement as HTMLElement; d.showModal(); return () => { d.close(); old?.focus?.() } }, [])
  return <dialog ref={ref} className={className} aria-label={label} onCancel={e => { e.preventDefault(); close() }} onClick={e => e.target === ref.current && close()}>{children}</dialog>
}

export function Palette({ acts, close }: { acts: Act[]; close: () => void }) {
  const t = useT(), [q, setQ] = useState(''), [i, setI] = useState(0), list = acts.filter(a => a[0].toLowerCase().includes(q.toLowerCase()))
  const go = (a?: Act) => { if (a) { close(); a[1]() } }
  return <Modal label={t('actions')} className="pal" close={close}><div><input autoFocus placeholder={t('search')} aria-label={t('search')} value={q} onChange={e => { setQ(e.target.value); setI(0) }} onKeyDown={e => { if (e.key === 'ArrowDown') { e.preventDefault(); setI(Math.min(list.length - 1, i + 1)) } if (e.key === 'ArrowUp') { e.preventDefault(); setI(Math.max(0, i - 1)) } if (e.key === 'Enter') go(list[i]) }} />
    {list.map((a, j) => <button key={a[0]} className={j === i ? 'on' : ''} onPointerMove={() => setI(j)} onClick={() => go(a)}>{a[0]}</button>)}{!list.length && <p>{t('noMatch')}</p>}</div></Modal>
}

export function Decide({ check, name, close }: { check: CheckOut; name: (c: string) => string; close: () => void }) {
  const t = useT(), [view, setView] = useState('past'), [who, setWho] = useState(''), [why, setWhy] = useState(''), [err, setErr] = useState<string>(''), [saved, setSaved] = useState<Decision | null>(check.decision ?? null)
  const options: [string, string][] = [['past', t('keepNow')], ...(check.candidates ?? []).map((c, i) => [`candidate:${i}`, name(c.name)] as [string, string])]
  const save = async () => {
    if (!who.trim() || !why.trim()) return setErr(t('need'))
    try { setSaved(await api.decide(check.id, { view, name: who, reason: why })); setErr('') } catch (e) { setErr((e as ApiError).message) }
  }
  return <Modal label={t('record')} className="draw" close={close}><div><header><h2>{t('which')}</h2><button className="ico" onClick={close} aria-label={t('close')}><X size={20} /></button></header>
    <div role="radiogroup" aria-label={t('which')}>{options.map(([key, label]) => <label key={key} className={'opt' + (view === key ? ' on' : '')}><input type="radio" name="o" checked={view === key} onChange={() => setView(key)} /><b>{label}</b></label>)}</div>
    <label className="fld">{t('yourName')}<input value={who} dir="auto" onChange={e => setWho(e.target.value)} /></label><label className="fld">{t('reason')}<input value={why} dir="auto" onChange={e => setWhy(e.target.value)} /></label>
    {err && <p role="alert" className="err">{err}</p>}
    <button className="pri" onClick={save}>{t('record')}</button>
    {saved && <div className="saved" role="status"><p>{t('saved')} <bdi>{saved.name}</bdi>, {saved.date}</p>
      <a href={`/api/checks/${check.id}/record?format=html`} download>{t('openRecord')}</a><a href={`/api/checks/${check.id}/record?format=json`} download>{t('openJson')}</a></div>}
  </div></Modal>
}
