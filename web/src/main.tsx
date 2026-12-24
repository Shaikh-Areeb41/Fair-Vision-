import { Component, StrictMode, Suspense, type ReactNode, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { AnimatePresence, MotionConfig, animate, motion, useMotionValue, useTransform } from 'motion/react'
import { ArrowRight, Check, Command, Languages, Moon, Pause, Play, RotateCcw, Sun, X } from 'lucide-react'
import { G, K, PRESETS, meritGap, noSim, people, repaid, run, rupees, score, type Preset, type Result, type Rule } from './sim'
import { StrengthChart, TradeChart } from './Charts'
import './app.css'
class Safe extends Component<{ alt: ReactNode; children: ReactNode }, { bad: boolean }> { state = { bad: false }; static getDerivedStateFromError() { return { bad: true } } render() { return this.state.bad ? this.props.alt : this.props.children } }
const Stage = lazy(() => import('./Stage'))
const pc = (x: number) => Math.round(x * 100) + '%', ur = (n: number) => String(n).replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[+d])
const R0 = { today: run({ ...PRESETS.today, n: 300 }), flip: run({ ...PRESETS.flip, n: 300 }), hide: run({ ...PRESETS.hide, n: 300 }), fair: run({ ...PRESETS.fair, n: 300 }) }

const STEPS: { t: string; why: string; out: string; p: Preset; hit?: boolean }[] = [
  { t: 'Compare approvals', why: 'Start with what actually happened.', out: `${R0.today.women} women and ${R0.today.men} men got a loan, out of 300 each.`, p: 'today' },
  { t: 'Flip gender, change nothing else', why: 'If the answer moves, the model is using gender.', out: `${R0.flip.changedCount} of 600 answers change.`, p: 'flip', hit: true },
  { t: 'Try to prove myself wrong', why: 'Maybe the women are weaker applicants.', out: `They are not. Average strength differs by ${meritGap.toFixed(2)}, where 1 is a typical spread.`, p: 'today' },
  { t: 'Hide gender and look again', why: 'A gap that survives has another cause.', out: `Women are still ${R0.hide.men - R0.hide.women} loans behind.`, p: 'hide', hit: true },
  { t: 'Find what stands in for gender', why: 'Check which column splits women from men.', out: `SIM ownership. ${noSim.women} women and ${noSim.men} men lack a SIM in their own name.`, p: 'hide', hit: true },
  { t: 'Test a fairer model', why: 'Drop both and keep 300 loans.', out: `${R0.fair.women} women, ${R0.fair.men} men. Unpaid loans go from ${pc(R0.today.unpaid)} to ${pc(R0.fair.unpaid)}.`, p: 'fair' },
]
function Num({ v, f = (x: number) => String(Math.round(x)) }: { v: number; f?: (x: number) => string }) {
  const m = useMotionValue(v), t = useTransform(m, f)
  useEffect(() => { const c = animate(m, v, { duration: matchMedia('(prefers-reduced-motion:reduce)').matches ? 0 : .7, ease: [.2, .8, .2, 1] }); return () => c.stop() }, [v])
  return <motion.span>{t}</motion.span>
}
function finding(r: Rule, x: Result): [string, string, string] {
  const gap = x.men - x.women
  if (r.flip && !r.gender) return ['Flipping gender changes nothing.', 'This model cannot see gender. Turn “Flip” off to look for a gap that comes from somewhere else.', 'صنف بدلنے سے کوئی فیصلہ تبدیل نہیں ہوا۔']
  if (r.flip) return [`${x.gain} women would get the loan if their record said “male”.`, `Nothing else about them changed. ${x.loss} men would lose theirs.`, `اگر ریکارڈ میں صنف ”مرد“ لکھی ہوتی تو مزید ${ur(x.gain)} خواتین کو قرض مل جاتا۔`]
  if (gap > 15) return [`Women are ${gap} loans behind men.`, r.gender ? 'Both groups have 300 people with similar repayment strength. Flip gender to see whether the model is the reason.' : 'Gender is hidden, but SIM ownership still separates the two groups.', `خواتین کو مردوں سے ${ur(gap)} قرضے کم ملے۔`]
  return [`The gap is down to ${Math.abs(gap)} loans.`, `${x.gain} more women are approved than under today’s model with the same number of loans.`, `فرق کم ہو کر صرف ${ur(Math.abs(gap))} قرضے رہ گیا۔`]
}
function Switch({ on, set, label, hint }: { on: boolean; set: (b: boolean) => void; label: string; hint: string }) {
  return <button className="sw" role="switch" aria-checked={on} onClick={() => set(!on)}><span className="trk"><motion.i layout transition={{ type: 'spring', stiffness: 600, damping: 36 }} /></span><span><b>{label}</b><small>{hint}</small></span></button>
}
function Person({ id, rule, res, close }: { id: number; rule: Rule; res: Result; close: () => void }) {
  const p = people[id], a = score(p, rule), b = score(p, rule, !p.w), rows: [string, number][] = [['Income', .6 * p.inc], ['Repayment history', .8 * p.hist], ...(rule.gender ? [['Gender', p.w ? -G : 0] as [string, number]] : []), ...(rule.sim ? [['SIM ownership', p.sim ? 0 : -K] as [string, number]] : [])]
  const M = Math.max(1, ...rows.map(r => Math.abs(r[1]))), A = a > res.cut, B = b > res.cut
  return <motion.section className="person" key={id} initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 24 }}>
    <header><i className={p.w ? 'coin w' : 'coin'} /><div><h3>Applicant {id + 1}</h3><p>{p.w ? 'Woman' : 'Man'}, {rupees(p)} a month, repaid {repaid(p)} of 10 loans</p></div><button className="ico" onClick={close} aria-label="Close applicant"><X size={18} /></button></header>
    <div className="twin"><div><small>As recorded</small><b>{A ? 'Approved' : 'Declined'}</b></div><ArrowRight size={18} /><div className={A !== B ? 'hit' : ''}><small>If recorded as {p.w ? 'male' : 'female'}</small><b>{B ? 'Approved' : 'Declined'}</b></div></div>
    <h4>What moved the score</h4>{rows.map(([k, v]) => <div className="imp" key={k}><span>{k}</span><div><motion.i className={k === 'Gender' || k === 'SIM ownership' ? 'bad' : ''} initial={false} animate={{ left: v < 0 ? 50 - 50 * -v / M + '%' : '50%', width: 50 * Math.abs(v) / M + '%' }} /></div><b>{v > 0 ? '+' : v < 0 ? '−' : ''}{Math.abs(v).toFixed(2)}</b></div>)}
  </motion.section>
}
function App() {
  const [on, setOn] = useState(location.hash === '#check'), [rule, setRule] = useState<Rule>({ ...PRESETS.today, n: 300 }), [step, setStep] = useState(-1), [play, setPlay] = useState(false), [pick, setPick] = useState<number | null>(null)
  const [dark, setDark] = useState(() => (document.documentElement.dataset.theme ?? 'dark') !== 'light'), [urdu, setUrdu] = useState(false), [cmd, setCmd] = useState(false), [sign, setSign] = useState(false), [narrow, setNarrow] = useState(innerWidth < 700)
  const res = useMemo(() => run(rule), [rule]), [h, sub, u] = finding(rule, res)
  const active = (Object.keys(PRESETS) as Preset[]).find(k => PRESETS[k].gender === rule.gender && PRESETS[k].sim === rule.sim && PRESETS[k].flip === rule.flip) ?? null
  const load = useCallback((p: Preset) => { setPlay(false); setRule(r => ({ ...r, ...PRESETS[p] })) }, []), edit = (x: Partial<Rule>) => { setPlay(false); setRule(r => ({ ...r, ...x })) }
  const go = useCallback((i: number) => { setStep(s => Math.max(s, i)); setRule({ ...PRESETS[STEPS[i].p], n: 300 }) }, [])
  useEffect(() => { document.documentElement.dataset.theme = dark ? 'dark' : 'light' }, [dark])
  useEffect(() => { const f = () => setNarrow(innerWidth < 700); addEventListener('resize', f); return () => removeEventListener('resize', f) }, [])
  useEffect(() => { const f = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setCmd(c => !c) } if (e.key === 'Escape') { setCmd(false); setSign(false); setPick(null) } }; addEventListener('keydown', f); return () => removeEventListener('keydown', f) }, [])
  useEffect(() => { if (!play) return; if (step >= STEPS.length - 1) { setPlay(false); return } const t = setTimeout(() => go(step + 1), step < 0 ? 500 : 3000); return () => clearTimeout(t) }, [play, step])
  const begin = () => { setOn(true); history.replaceState(null, '', '#check'); scrollTo(0, 0) }, reset = () => { setOn(false); setStep(-1); setPlay(false); setPick(null); setRule({ ...PRESETS.today, n: 300 }); history.replaceState(null, '', '#') }
  const done = step === STEPS.length - 1
  const acts: [string, () => void][] = [['Load today’s model', () => load('today')], ['Flip gender', () => load('flip')], ['Hide gender', () => load('hide')], ['Load the fairer model', () => load('fair')], ['Show an applicant whose answer changes', () => { const i = R0.flip.changed.findIndex((c, i) => c && people[i].w); load('flip'); setPick(i) }], ['Record a decision', () => setSign(true)], ['Switch theme', () => setDark(d => !d)], ['Start again', reset]]
  return <MotionConfig reducedMotion="user" transition={{ type: 'spring', stiffness: 320, damping: 34 }}><div className={on ? 'app' : 'app land'}>
    <nav className="top"><button className="logo" onClick={reset}><i />FairVision</button>{on && <span className="file">Sample loans, 600 applicants</span>}<span className="sp" />
      {on && <button className="find" onClick={() => setCmd(true)}><Command size={16} />Actions<kbd>Ctrl K</kbd></button>}<button className="ico" onClick={() => setDark(!dark)} aria-label={dark ? 'Use light theme' : 'Use dark theme'}>{dark ? <Sun size={19} /> : <Moon size={19} />}</button>{on && <button className="pri" onClick={() => setSign(true)}>Record decision</button>}</nav>
    <div className="stage"><Safe alt={on ? <div className="flat"><p>3D is not available here. The numbers are the same.</p>{[[res.women, "Women approved"], [res.men, "Men approved"], [300 - res.women, "Women declined"], [300 - res.men, "Men declined"]].map(([n, t]) => <span className="tag" key={t}><b>{n}</b>{t}</span>)}</div> : null}><Suspense fallback={null}><Stage result={res} pick={pick} onPick={setPick} landing={!on} narrow={narrow} /></Suspense></Safe>
      <AnimatePresence>{!on && <motion.div className="hero" key="hero" exit={{ opacity: 0, x: -40 }}><h1>Does your model treat people the same?</h1><p>Every token is a loan applicant. Let the agent change one thing about each of them and watch who switches sides.</p><button className="pri big" onClick={begin}>Investigate 600 sample loans<ArrowRight size={20} /></button><small>Open source. Synthetic data with planted bias.</small></motion.div>}</AnimatePresence>
      {on && <div className="seg" role="radiogroup" aria-label="Model view">{([['today', 'As decided'], ['flip', 'Flip gender'], ['hide', 'Hide gender'], ['fair', 'Fairer model']] as [Preset, string][]).map(([k, t]) => <button key={k} role="radio" aria-checked={active === k} onClick={() => load(k)}>{active === k && <motion.i layoutId="seg" />}<span>{t}</span></button>)}</div>}
      {on && pick === null && <p className="tip">Select any token to see that applicant</p>}</div>
    {on && <><aside className="agent"><header><h2>Investigation</h2>{step >= 0 && <button className="ico" aria-label={play ? 'Pause' : done ? 'Replay' : 'Continue'} onClick={() => { if (done) { setStep(-1); setPlay(true) } else setPlay(!play) }}>{play ? <Pause size={18} /> : done ? <RotateCcw size={18} /> : <Play size={18} />}</button>}</header>
      {step < 0 && !play ? <motion.div className="ask" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}><p>Before I start, is this right?</p><p className="q"><b>Approved</b> means the person got the loan, and I should compare <b>women</b> with <b>men</b>.</p><button className="pri" onClick={() => setPlay(true)}>Yes, investigate</button></motion.div>
        : <ol>{STEPS.map((s, i) => { const now = play && i === step, seen = i <= step; return <li key={s.t} className={(seen ? 'seen' : '') + (now ? ' now' : '') + (s.hit ? ' hit' : '')}><button disabled={!seen} onClick={() => { setPlay(false); go(i) }}><i>{seen && (s.hit ? <span /> : <Check size={13} strokeWidth={3.5} />)}</i><div><b>{s.t}</b><AnimatePresence initial={false}>{seen && <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} className="more">{i === step && <em>{s.why}</em>}<p>{s.out}</p></motion.div>}</AnimatePresence></div></button></li> })}</ol>}
      {done && <motion.div className="verdict" initial={{ opacity: 0, scale: .96 }} animate={{ opacity: 1, scale: 1 }}><b>Unfair treatment found</b><p>Gender is used directly. SIM ownership stands in for it.</p></motion.div>}</aside>
    <aside className="side"><AnimatePresence mode="wait">{pick !== null ? <Person key="p" id={pick} rule={rule} res={res} close={() => setPick(null)} /> : <motion.section key="f" className="finding" initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 24 }}>
      <button className="lang" onClick={() => setUrdu(!urdu)}><Languages size={17} />{urdu ? 'English' : 'اردو'}</button><div aria-live="polite">{urdu ? <h2 className="ur" dir="rtl" lang="ur">{u}</h2> : <><h2>{h}</h2><p>{sub}</p></>}</div>
      <div className="bars">{([['Women', res.women, 'var(--women)'], ['Men', res.men, 'var(--men)']] as [string, number, string][]).map(([t, v, c]) => <div key={t}><span>{t}<b><Num v={v / 3} f={x => Math.round(x) + '%'} /></b></span><div><motion.i style={{ background: c }} initial={false} animate={{ width: v / 3 + '%' }} /></div></div>)}</div>
      <dl><div><dt>Answers changed</dt><dd className={res.changedCount ? 'hot' : ''}><Num v={res.changedCount} /></dd></div>{!rule.flip && <div><dt>Loans unpaid</dt><dd><Num v={res.unpaid * 100} f={x => Math.round(x) + '%'} /></dd></div>}</dl></motion.section>}</AnimatePresence>
      <section className="ctl"><h3>Change the model</h3><Switch on={rule.gender} set={b => edit({ gender: b })} label="Uses gender" hint={rule.gender ? 'Women lose points' : 'Not visible to the model'} /><Switch on={rule.sim} set={b => edit({ sim: b })} label="Uses SIM ownership" hint={rule.sim ? 'No SIM in own name loses points' : 'Not visible to the model'} /><Switch on={rule.flip} set={b => edit({ flip: b })} label="Flip everyone’s gender" hint="The test, not a model" />
        <label className="rng" htmlFor="n"><span>Loans to give<b>{rule.n}</b></span><input id="n" type="range" min={150} max={450} step={10} value={rule.n} style={{ '--v': (rule.n - 150) / 3 + '%' } as React.CSSProperties} onChange={e => edit({ n: +e.target.value })} /></label></section></aside>
    <section className="evi"><StrengthChart result={res} /><TradeChart n={rule.n} active={active} onPick={load} /></section></>}
    <AnimatePresence>{cmd && <motion.div className="veil" key="c" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={() => setCmd(false)}><Palette acts={acts} close={() => setCmd(false)} /></motion.div>}
      {sign && <Decision key="s" n={rule.n} start={active && active !== 'flip' ? active : 'fair'} close={() => setSign(false)} />}</AnimatePresence>
  </div></MotionConfig>
}
function Palette({ acts, close }: { acts: [string, () => void][]; close: () => void }) {
  const [q, setQ] = useState(''), [i, setI] = useState(0), list = acts.filter(a => a[0].toLowerCase().includes(q.toLowerCase())), go = (a?: [string, () => void]) => { if (a) { close(); a[1]() } }
  return <motion.div role="dialog" aria-modal aria-label="Actions" className="pal" initial={{ y: -20, scale: .98 }} animate={{ y: 0, scale: 1 }} onClick={e => e.stopPropagation()}><input autoFocus id="cmd" placeholder="What do you want to do?" aria-label="Search actions" value={q} onChange={e => { setQ(e.target.value); setI(0) }} onKeyDown={e => { if (e.key === 'ArrowDown') { e.preventDefault(); setI(Math.min(list.length - 1, i + 1)) } if (e.key === 'ArrowUp') { e.preventDefault(); setI(Math.max(0, i - 1)) } if (e.key === 'Enter') go(list[i]) }} />{list.map((a, j) => <button key={a[0]} className={j === i ? 'on' : ''} onPointerMove={() => setI(j)} onClick={() => go(a)}>{a[0]}</button>)}{!list.length && <p>No action matches “{q}”.</p>}</motion.div>
}
function Decision({ start, n, close }: { start: Preset; n: number; close: () => void }) {
  const [k, setK] = useState<Preset>(start), [who, setWho] = useState(''), [why, setWhy] = useState(''), [err, setErr] = useState(''), [rec, setRec] = useState(''), [cp, setCp] = useState('Copy record'), box = useRef<HTMLDivElement>(null)
  useEffect(() => { const old = document.activeElement as HTMLElement; box.current?.focus(); return () => old?.focus?.() }, [])
  const O: [Preset, string, string][] = [['fair', 'Fairer model', 'Ignores gender and SIM ownership'], ['hide', 'Hide gender only', 'Still uses SIM ownership'], ['today', 'Keep today’s model', 'Uses both']]
  const save = () => { if (!who.trim() || !why.trim()) return setErr('Add your name and a reason. Both go on the record.'); const o = O.find(x => x[0] === k)!, r = run({ ...PRESETS[k], n }); setErr(''); setRec(`FairVision decision record (synthetic sample)\n\nFinding: flipping only gender changes ${R0.flip.changedCount} of 600 answers.\nDecision: ${o[1]}. ${o[2]}.\nOn this sample: ${r.women} women and ${r.men} men approved, ${pc(r.unpaid)} unpaid.\nDecided by: ${who.trim()}\nReason: ${why.trim()}\nDate: ${new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })}`) }
  return <motion.div className="veil r" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={close}><motion.div ref={box} tabIndex={-1} role="dialog" aria-modal aria-labelledby="dt" className="draw" initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }} onClick={e => e.stopPropagation()}><header><h2 id="dt">Which model should decide from now on?</h2><button className="ico" onClick={close} aria-label="Close"><X size={20} /></button></header>
    <div role="radiogroup" aria-label="Models">{O.map(([key, t, d]) => { const r = run({ ...PRESETS[key], n }); return <label key={key} className={'opt' + (k === key ? ' on' : '')}><input type="radio" name="o" checked={k === key} onChange={() => { setK(key); setRec('') }} /><div><b>{t}</b><small>{d}</small><span>{r.women} women, {r.men} men, {pc(r.unpaid)} unpaid</span></div></label> })}</div>
    <label className="fld" htmlFor="who">Your name<input id="who" value={who} onChange={e => setWho(e.target.value)} /></label><label className="fld" htmlFor="why">Reason<input id="why" value={why} onChange={e => setWhy(e.target.value)} /></label>{err && <p role="alert" className="err">{err}</p>}
    {rec ? <><pre>{rec}</pre><button className="pri" onClick={async () => { try { await navigator.clipboard.writeText(rec); setCp('Copied') } catch { setCp('Select the text to copy') } }}>{cp}</button></> : <button className="pri" onClick={save}>Record decision</button>}</motion.div></motion.div>
}
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
