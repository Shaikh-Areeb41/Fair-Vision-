import { useEffect, useState, type ReactNode } from 'react'
import { api, ApiError, type FileOut, type ModelIn, type Preview, type SetupIn } from './api'
import { useT } from './i18n'
import Notice from './Notice'

const YES = ['approved', 'yes', '1', 'true', 'accepted', 'hired', 'منظور', 'ہاں']

/** A first guess the user can see and change. Nothing runs until they say yes. */
function guess(file: FileOut): SetupIn {
  if (file.suggested) return file.suggested
  const col = (name: string) => file.columns.find(c => c.name === name)!
  const outcome = file.outcome_candidates[0] ?? file.columns[0].name
  const group = file.protected_candidates.find(n => n !== outcome) ?? file.columns.find(c => c.name !== outcome && c.values.length === 2)?.name ?? file.columns.find(c => c.name !== outcome)!.name
  const values = col(group).values, positive = col(outcome).values.find(v => YES.includes(v.toLowerCase())) ?? col(outcome).values[0]
  return { outcome, positive, negative: col(outcome).values.find(v => v !== positive) ?? null, group: { column: group, a: values[0] ?? '', b: values[1] ?? '', cutoff: col(group).numeric && values.length > 2 ? 30 : null, merge: {} }, legitimate: [], other: [], repaid: null, repaid_yes: 'yes', margin: .05 }
}

function Pick({ label, value, options, set }: { label: string; value: string; options: string[]; set: (v: string) => void }) {
  return <label className="fld">{label}<select value={value} onChange={e => set(e.target.value)}>{options.map(o => <option key={o}>{o}</option>)}</select></label>
}

export default function Setup({ file, cancel, started }: { file: FileOut; cancel: () => void; started: (id: string) => void }) {
  const t = useT()
  const [s, set] = useState<SetupIn>(() => guess(file)), [model, setModel] = useState<ModelIn>({ kind: file.sample ? 'sample' : 'none' }), [preview, setPreview] = useState<Preview | null>(null), [consent, setConsent] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState<ApiError | null>(null)
  useEffect(() => { api.preview(file.file_id).then(setPreview).catch(() => {}) }, [file.file_id])
  const names = file.columns.map(c => c.name), col = (n: string) => file.columns.find(c => c.name === n)!
  const groupCol = col(s.group.column), outValues = col(s.outcome).values, numericRule = s.group.cutoff != null
  const setGroup = (column: string) => { const c = col(column); set({ ...s, group: { column, a: c.values[0] ?? '', b: c.values[1] ?? '', cutoff: c.numeric && c.values.length > 2 ? 30 : null, merge: {} } }) }
  const free = names.filter(n => n !== s.outcome && n !== s.group.column && n !== s.repaid)
  const toggle = (key: 'legitimate' | 'other', n: string) => { const off = key === 'legitimate' ? 'other' : 'legitimate', has = s[key]?.includes(n); set({ ...s, [key]: has ? s[key]!.filter(x => x !== n) : [...(s[key] ?? []), n], [off]: (s[off] ?? []).filter(x => x !== n) }) }
  // Spellings that differ only by case are offered for merging.
  const twins = groupCol.values.filter(v => [s.group.a, s.group.b].some(x => x !== v && x.toLowerCase() === v.toLowerCase()))
  const go = async () => {
    setBusy(true); setError(null)
    try { started((await api.start({ file_id: file.file_id, setup: s, model, consent })).id) } catch (e) { setError(e as ApiError); setBusy(false) }
  }
  const boxes = (key: 'legitimate' | 'other', label: string): ReactNode => <fieldset><legend>{label}</legend>{free.map(n => <label key={n} className="chk"><input type="checkbox" checked={s[key]?.includes(n) ?? false} onChange={() => toggle(key, n)} /><span dir="auto">{n}</span></label>)}</fieldset>
  return <main className="setup"><form className="ask" onSubmit={e => { e.preventDefault(); go() }}>
    <p>{t('before')}</p><p className="soft" dir="auto">{file.name} · {file.rows}{file.dropped_rows ? ` (−${file.dropped_rows})` : ''}</p>
    <div className="pair"><Pick label={t('outcomeColumn')} value={s.outcome} options={names} set={outcome => set({ ...s, outcome, positive: col(outcome).values[0], negative: col(outcome).values[1] ?? null })} />
      <Pick label={t('positive')} value={s.positive} options={outValues} set={positive => set({ ...s, positive, negative: outValues.find(v => v !== positive) ?? null })} />
      {outValues.length > 2 && <Pick label={t('negative')} value={s.negative ?? ''} options={outValues.filter(v => v !== s.positive)} set={negative => set({ ...s, negative })} />}</div>
    <div className="pair"><Pick label={t('compareColumn')} value={s.group.column} options={names.filter(n => n !== s.outcome)} set={setGroup} />
      {numericRule ? <label className="fld">{t('cutoff')}<input type="number" value={s.group.cutoff!} onChange={e => set({ ...s, group: { ...s.group, cutoff: Number(e.target.value) } })} /></label>
        : <><Pick label={t('groupA')} value={s.group.a ?? ''} options={groupCol.values} set={a => set({ ...s, group: { ...s.group, a, merge: {} } })} /><Pick label={t('groupB')} value={s.group.b ?? ''} options={groupCol.values} set={b => set({ ...s, group: { ...s.group, b, merge: {} } })} /></>}</div>
    <div className="pair"><label className="fld">{t('repaidColumn')}<select value={s.repaid ?? ''} onChange={e => { const repaid = e.target.value || null; set({ ...s, repaid, repaid_yes: repaid ? col(repaid).values[0] : 'yes', legitimate: s.legitimate?.filter(x => x !== repaid), other: s.other?.filter(x => x !== repaid) }) }}><option value="">{t('notGiven')}</option>{names.filter(n => n !== s.outcome && n !== s.group.column).map(n => <option key={n}>{n}</option>)}</select></label>
      {s.repaid && <Pick label={t('repaidYes')} value={s.repaid_yes ?? ''} options={col(s.repaid).values} set={repaid_yes => set({ ...s, repaid_yes })} />}</div>
    {twins.length > 0 && <label className="chk"><input type="checkbox" checked={Object.keys(s.group.merge ?? {}).length > 0} onChange={e => set({ ...s, group: { ...s.group, merge: e.target.checked ? Object.fromEntries(twins.map(v => [v, [s.group.a!, s.group.b!].find(x => x.toLowerCase() === v.toLowerCase())!])) : {} } })} /><span>{t('merge')}: <bdi>{twins.join(', ')}</bdi></span></label>}
    <div className="pair">{boxes('legitimate', t('legit'))}{boxes('other', t('others'))}</div>
    <div className="pair"><label className="fld">{t('modelTitle')}<select value={model.kind} onChange={e => setModel({ kind: e.target.value as ModelIn['kind'], url: model.url })}><option value="none">{t('modelNone')}</option>{file.sample && <option value="sample">{t('modelSample')}</option>}<option value="url">{t('modelUrl')}</option></select></label>
      {model.kind === 'url' && <label className="fld">URL<input dir="ltr" value={model.url ?? ''} placeholder="http://localhost:9000/score" onChange={e => setModel({ kind: 'url', url: e.target.value })} /></label>}
      <label className="fld">{t('margin')}<input type="number" min={1} max={50} value={Math.round((s.margin ?? .05) * 100)} onChange={e => set({ ...s, margin: Number(e.target.value) / 100 })} /></label></div>
    {preview?.hosted && <><pre dir="ltr">{preview.preview}</pre><label className="chk"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /><span>{t('consent', { name: preview.model ?? '' })}</span></label></>}
    {error && <Notice code={error.code} detail={error.message} />}
    <div className="actions"><button className="pri" disabled={busy}>{busy ? t('working') : t('yes')}</button><button type="button" className="second" onClick={cancel}>{t('cancel')}</button></div>
  </form></main>
}
