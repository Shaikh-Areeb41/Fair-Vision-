import { useEffect, useMemo, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { ArrowRight, Check, ChevronLeft, ChevronRight, Pause, Play, Square, X } from 'lucide-react'
import { api, ApiError, type CheckOut, type PersonOut, type Step, type View, type ViewOut } from './api'
import { known, reasonText, useT } from './i18n'
import { columnName, groupName, outcomeText, statement } from './text'
import { CostChart, StrengthChart } from './Charts'
import Counts from './Counts'
import Notice from './Notice'
import { Decide, Palette, type Act } from './Dialogs'

const BASE: View = { name: 'past', gender: true, sim: true, flip: false, loans: 300 }

export default function Workspace({ id, reset, shell }: { id: string; reset: () => void; shell: (actions: { openMenu: () => void; record: () => void }) => void }) {
  const t = useT()
  const [check, setCheck] = useState<CheckOut | null>(null), [steps, setSteps] = useState<Step[]>([]), [at, setAt] = useState<number | null>(null)
  const [view, setView] = useState<View>(BASE), [data, setData] = useState<ViewOut | null>(null), [pick, setPick] = useState<number | null>(null)
  const [playing, setPlaying] = useState(false), [error, setError] = useState<ApiError | null>(null), [menu, setMenu] = useState(false), [sign, setSign] = useState(false)
  const fail = (e: ApiError) => setError(e)
  const running = check?.status === 'running'

  useEffect(() => {
    let close = () => {}
    api.get(id).then(c => {
      setCheck(c)
      if (c.sample && c.has_model) setView(v => ({ ...v, name: 'sample' }))
      setSteps([])
      close = api.events(id, s => setSteps(x => [...x, s]), () => api.get(id).then(setCheck).catch(fail))
    }).catch(fail)
    return () => close()
  }, [id])
  const ready = !!check && !running
  useEffect(() => {
    // Views are computed once the check has finished.
    if (!ready) return
    let live = true
    api.view(id, view).then(d => { if (live) { setData(d); setError(null) } }).catch(e => live && fail(e))
    return () => { live = false }
  }, [id, view, ready])
  useEffect(() => { shell({ openMenu: () => setMenu(m => !m), record: () => setSign(true) }) }, [])
  useEffect(() => { const f = (e: KeyboardEvent) => { if (e.key === 'Escape') { setMenu(false); setSign(false); setPick(null) } }; addEventListener('keydown', f); return () => removeEventListener('keydown', f) }, [])

  const advance = useRef(() => {})
  useEffect(() => { if (!playing) return; const timer = setInterval(() => advance.current(), 2500); return () => clearInterval(timer) }, [playing])
  const names = useMemo(() => check ? [groupName(t, check, check.labels[0]), groupName(t, check, check.labels[1])] as [string, string] : ['', ''] as [string, string], [check, t.lang])
  if (!check) return <main className="setup">{error ? <><Notice code={error.code} /><button className="pri" onClick={reset}>{t('restart')}</button></> : <p>{t('working')}</p>}</main>

  const column = columnName(t, check, check.setup.group.column), sample = check.sample && check.has_model
  const show = (p: Partial<View>) => { setPick(null); setView(v => ({ ...v, flip: false, ...p })) }
  const modelName = sample ? 'sample' : check.has_model ? 'model' : 'past'
  const views: [string, string, Partial<View>][] = sample
    ? [['today', t('past'), { name: 'sample', gender: true, sim: true }], ['flip', t('flip', { column }), { name: 'sample', gender: true, sim: true, flip: true }],
       ['hide', t('hide', { column }), { name: 'sample', gender: false, sim: true }], ['fair', t('fairer'), { name: 'sample', gender: false, sim: false }]]
    : [['past', t('past'), { name: 'past' }], ...(check.has_model ? [['model', t('asModel'), { name: 'model' }], ['flip', t('flip', { column }), { name: 'flip' }]] as [string, string, Partial<View>][] : [])]
  const isOn = (p: Partial<View>) => view.name === p.name && (view.name !== 'sample' || (view.gender === p.gender && view.sim === p.sim && view.flip === !!p.flip))
  const best = (check.candidates ?? []).reduce((b, c, i, l) => (Math.abs(c.gap) < Math.abs(l[b].gap) ? i : b), 0)
  const toStep = (i: number) => {
    setAt(i)
    const tool = steps[i].tool
    if (tool === 'flip_field') show(sample ? { name: 'sample', gender: true, sim: true, flip: true } : { name: 'flip' })
    else if (tool === 'try_alternatives' && check.candidates?.length) show({ name: `candidate:${best}` })
    else show({ name: modelName, gender: true, sim: true })
  }
  const goTo = (i: number) => { setPlaying(false); toStep(i) }
  // Replay walks back through the steps that really ran, at a reading pace.
  const play = () => { if (at === null || at >= steps.length - 1) toStep(0); setPlaying(true) }
  const candidate = (name: string) => name.replace('All allowed features', t.lang === 'ur' ? 'تمام اجازت شدہ کالم' : name).replace(/^Without any stand-in$/, t.lang === 'ur' ? 'کسی متبادل نشانی کے بغیر' : name)
    .replace(/^Without (.+)$/, (_, c) => t('hide', { column: columnName(t, check, c) })).replace('Retrained under a fairness constraint', t.lang === 'ur' ? 'انصاف کی شرط کے ساتھ دوبارہ تربیت' : name)
  const counts = data && (['a', 'b'] as const).map(s => ({ k: data.side.filter((x, i) => x === s && data.ok[i]).length, n: data.side.filter((x, i) => x === s && data.ok[i] !== null).length }))
  const changed = data ? data.changed.filter(Boolean).length : 0
  const small = Object.values(check.tests ?? {}).some(x => Number(x.smallest_group) < 30)
  const explained = check.verdict === 'not enough data' && check.test_verdicts?.rates === 'unfair treatment found'
  const verdictKey = check.verdict?.startsWith('unfair') ? 'unfair' : check.verdict?.startsWith('no meaningful') ? 'nogap' : 'unsure'
  const acts: Act[] = [...views.map(([, label, p]) => [label, () => show(p)] as Act), ...(check.candidates ?? []).map((c, i) => [candidate(c.name), () => show({ name: `candidate:${i}` })] as Act),
    ...(check.status === 'finished' ? [[t('record'), () => setSign(true)] as Act] : []), [t('restart'), reset], [t('remove'), () => { if (confirm(t('confirmRemove'))) api.remove(id).then(reset).catch(fail) }]]
  const current = at ?? steps.length - 1
  advance.current = () => { if (current >= steps.length - 1) setPlaying(false); else toStep(current + 1) }

  return <>
    <div className="stage">
      <div className="seg" role="radiogroup" aria-label={t('views')}>{views.map(([k, label, p]) => <button key={k} role="radio" aria-checked={isOn(p)} disabled={!ready} onClick={() => show(p)}><span>{label}</span></button>)}</div>
      {error && <Notice code={error.code} detail={error.message} />}
      {data ? <Counts view={data} names={names} pick={pick} onPick={setPick} /> : <p className="wait" aria-live="polite">{t('running')}</p>}
    </div>
    <aside className="agent"><header><h2>{t('investigation')}</h2>
      {running ? <button className="second" onClick={() => api.stop(id).catch(fail)}><Square size={14} />{t('stop')}</button>
        : steps.length > 1 && <span><button className="ico" aria-label={t(playing ? 'pause' : at === null || at >= steps.length - 1 ? 'replay' : 'resume')} onClick={() => (playing ? setPlaying(false) : play())}>{playing ? <Pause size={16} /> : <Play size={16} />}</button><button className="ico flipx" aria-label={t('previous')} disabled={current <= 0} onClick={() => goTo(current - 1)}><ChevronLeft size={18} /></button><button className="ico flipx" aria-label={t('next')} disabled={current >= steps.length - 1} onClick={() => goTo(current + 1)}><ChevronRight size={18} /></button></span>}</header>
      <ol aria-live="polite">{steps.map((s, i) => <li key={i} className={'seen' + (i === at ? ' now' : '') + (s.tool === 'flip_field' && Number((s.facts as any).changed) > 0 ? ' hit' : '')}><button disabled={running} aria-current={i === at ? 'step' : undefined} onClick={() => goTo(i)}><i>{s.tool === 'flip_field' && Number((s.facts as any).changed) > 0 ? <span /> : <Check size={13} strokeWidth={3.5} />}</i>
        <div className="more"><b>{known(`step${s.tool}`) ? t(`step${s.tool}` as 'stepflip_field') : s.tool}</b><em dir="auto">{reasonText(t.lang, s.reason)}</em><p>{outcomeText(t, check, s)}</p>{s.added_by_fairvision && <small>{t('added')}</small>}</div></button></li>)}</ol>
      {running && <p className="wait">{t('running')}</p>}
      {check.status === 'stopped' && <Notice code="stopped" />}
      {check.status === 'failed' && <Notice code="failed" detail={check.error ?? undefined} />}
      {check.status === 'finished' && <motion.div className={'verdict ' + verdictKey} initial={{ opacity: 0 }} animate={{ opacity: 1 }}><b>{t(verdictKey)}</b><p>{statement(t, check)}</p>
        {small && <p>{t('small')}</p>}{explained && <p>{t('explained')}</p>}</motion.div>}
      {check.agent_unavailable && <p className="soft">{t('noAgent')}</p>}
      {check.explanation_source === 'language model' && <details><summary>{t('notes')}</summary><p dir="auto">{check.explanation}</p></details>}
    </aside>
    <aside className="side"><AnimatePresence mode="wait">{pick !== null ? <Person key="p" id={id} row={pick} view={view} check={check} close={() => setPick(null)} /> : <motion.section key="f" className="finding" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
      <div aria-live="polite"><h2>{check.status === 'finished' ? statement(t, check) : running ? t('running') : t(check.status === 'stopped' ? 'stopped' : 'failed')}</h2>
        {counts && <p>{t('showing', { a: names[0], ka: counts[0].k, na: counts[0].n, b: names[1], kb: counts[1].k, nb: counts[1].n })}{changed > 0 && ' ' + t('changedAll', { n: changed })}{data?.held_out && ' ' + t('heldOut', { n: data.rows.length })}</p>}</div>
      {counts && <div className="bars">{counts.map((c, i) => <div key={i}><span>{names[i]}<b>{c.n ? Math.round(100 * c.k / c.n) + '%' : '—'}</b></span><div><motion.i style={{ background: i ? 'var(--men)' : 'var(--women)' }} initial={false} animate={{ width: (c.n ? 100 * c.k / c.n : 0) + '%' }} /></div></div>)}</div>}
    </motion.section>}</AnimatePresence>
      <section className="ctl"><h3>{t('changeModel')}</h3>{sample ? <>
        <Switch on={view.gender} set={gender => show({ name: 'sample', gender, flip: view.flip })} label={t('usesGender')} />
        <Switch on={view.sim} set={sim => show({ name: 'sample', sim, flip: view.flip })} label={t('usesSim')} />
        <Switch on={view.flip} set={flip => show({ name: 'sample', flip })} label={t('flipAll')} />
        <label className="rng" htmlFor="n"><span>{t('loans')}<b>{view.loans}</b></span><input id="n" type="range" min={150} max={450} step={10} value={view.loans} style={{ '--v': (view.loans - 150) / 3 + '%' } as React.CSSProperties} onChange={e => setView(v => ({ ...v, loans: +e.target.value }))} /></label>
      </> : <p className="soft">{t(check.has_model ? 'yourModel' : 'decisionsOnly')}</p>}</section></aside>
    <section className="evi">{data?.strength && <StrengthChart strength={data.strength} names={names} column={columnName(t, check, data.strength.column)} />}
      {check.status === 'finished' && <CostChart check={check} active={view.name} onPick={name => show({ name })} name={candidate} />}</section>
    {menu && <Palette acts={acts} close={() => setMenu(false)} />}
    {sign && check.status === 'finished' && <Decide check={check} name={candidate} close={() => setSign(false)} />}
  </>
}

function Switch({ on, set, label }: { on: boolean; set: (b: boolean) => void; label: string }) {
  return <button className="sw" role="switch" aria-checked={on} onClick={() => set(!on)}><span className="trk"><motion.i layout transition={{ type: 'spring', stiffness: 600, damping: 36 }} /></span><b>{label}</b></button>
}

function Person({ id, row, view, check, close }: { id: string; row: number; view: View; check: CheckOut; close: () => void }) {
  const t = useT(), [p, setP] = useState<PersonOut | null>(null)
  useEffect(() => { api.person(id, row, view).then(setP).catch(() => close()) }, [id, row, view])
  const answer = (v: boolean | null | undefined) => (v == null ? t('unknown') : t(v ? 'approved' : 'declined'))
  const column = columnName(t, check, check.setup.group.column)
  return <motion.section className="person" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
    <header><div><h3>{t('applicant', { n: row + 1 })}</h3></div><button className="ico" onClick={close} aria-label={t('close')}><X size={18} /></button></header>
    {p && <><div className="twin"><div><small>{t(p.answer == null ? 'recorded' : 'answer')}</small><b>{answer(p.answer ?? p.recorded)}</b></div>
      {p.flipped != null && <><ArrowRight size={18} className="flipx" /><div className={p.flipped !== p.answer ? 'hit' : ''}><small>{t('flipped', { column })}</small><b>{answer(p.flipped)}</b></div></>}</div>
      <h4>{t('values')}</h4><dl className="vals">{Object.entries(p.values).map(([k, v]) => <div key={k}><dt>{columnName(t, check, k)}</dt><dd dir="auto">{v || t('unknown')}</dd></div>)}<div><dt>{t('recorded')}</dt><dd>{answer(p.recorded)}</dd></div></dl>
      {check.has_model && <p className="soft">{t('noWhy')}</p>}</>}
  </motion.section>
}
