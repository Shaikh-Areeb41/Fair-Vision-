import { useEffect, useRef, useState } from 'react'
import { motion } from 'motion/react'
import { BINS, PRESETS, curve, run, type Preset, type Result } from './sim'
const pc = (x: number) => Math.round(x * 100) + '%'
function useWidth() { const r = useRef<HTMLDivElement>(null), [w, set] = useState(0); useEffect(() => { const o = new ResizeObserver(e => set(e[0].contentRect.width)); if (r.current) o.observe(r.current); return () => o.disconnect() }, []); return [r, w] as const }
const spring = { type: 'spring', stiffness: 170, damping: 26 } as const

export function StrengthChart({ result }: { result: Result }) {
  const [ref, W] = useWidth(), [hov, setHov] = useState<number | null>(null), H = 214, L = 50, B = 32, T = 12
  const X = (i: number) => L + 14 + (W - L - 30) * i / (BINS - 1), Y = (v: number) => T + (H - T - B) * (1 - v)
  const sets = [{ k: 'Women', c: 'var(--women)', d: curve(result.ok, true) }, { k: 'Men', c: 'var(--men)', d: curve(result.ok, false) }]
  return <figure className="chart"><figcaption><h3>Same strength, same answer?</h3><p>{hov === null ? 'Approval rate from the weakest to the strongest applicants. The two lines should overlap.' : <><b>Group {hov + 1} of {BINS}</b>: {sets.map(s => `${s.k.toLowerCase()} ${pc(s.d[hov][0])}`).join(', ')}</>}</p></figcaption>
    <div ref={ref}>{W > 0 && <svg width={W} height={H} role="img" aria-label={sets.map(s => `${s.k}: ${s.d.map(v => pc(v[0])).join(', ')}`).join('. ')} onPointerLeave={() => setHov(null)} onPointerMove={e => { const x = e.clientX - e.currentTarget.getBoundingClientRect().left; setHov(Math.max(0, Math.min(BINS - 1, Math.round((x - X(0)) / (X(1) - X(0)))))) }}>
      {[0, .5, 1].map(v => <g key={v}><line x1={L} x2={W} y1={Y(v)} y2={Y(v)} className="grid" /><text x={L - 8} y={Y(v) + 5} textAnchor="end">{pc(v)}</text></g>)}
      {hov !== null && <line x1={X(hov)} x2={X(hov)} y1={T} y2={H - B} className="cursor" />}
      {sets.map(s => <motion.path key={s.k + 'b'} initial={false} transition={spring} animate={{ d: 'M' + s.d.map((v, i) => `${X(i)},${Y(v[2])}`).join('L') + 'L' + [...s.d].reverse().map((v, i) => `${X(BINS - 1 - i)},${Y(v[1])}`).join('L') + 'Z' }} fill={s.c} opacity={.2} />)}
      {sets.map(s => <motion.path key={s.k} initial={false} transition={spring} animate={{ d: 'M' + s.d.map((v, i) => `${X(i)},${Y(v[0])}`).join('L') }} fill="none" stroke={s.c} strokeWidth={3.5} strokeLinejoin="round" strokeLinecap="round" />)}
      {hov !== null && sets.map(s => <circle key={s.k} cx={X(hov)} cy={Y(s.d[hov][0])} r={6} fill={s.c} stroke="var(--panel)" strokeWidth={2.5} />)}
      <text x={X(0) - 14} y={H - 6}>Weakest</text><text x={W - 2} y={H - 6} textAnchor="end">Strongest</text></svg>}</div>
    <div className="key"><span><i style={{ background: 'var(--women)' }} />Women</span><span><i style={{ background: 'var(--men)' }} />Men</span><span className="soft">Shading: 95% range</span></div></figure>
}
const NAMES: [Preset, string][] = [['today', 'Today’s model'], ['hide', 'Hide gender'], ['fair', 'Fairer model']]
export function TradeChart({ n, active, onPick }: { n: number; active: Preset | null; onPick: (p: Preset) => void }) {
  const [ref, W] = useWidth(), H = 214, L = 48, B = 40, T = 24, R = 24
  const pts = NAMES.map(([k, name]) => { const r = run({ ...PRESETS[k], n }); return { k, name, gap: Math.abs(r.men - r.women) / 3, unpaid: r.unpaid * 100 } })
  const mg = Math.max(12, ...pts.map(p => p.gap)) * 1.12, lo = Math.floor(Math.min(...pts.map(p => p.unpaid))) - 1, hi = Math.ceil(Math.max(...pts.map(p => p.unpaid))) + 1
  const X = (v: number) => L + (W - L - R) * v / mg, Y = (v: number) => T + (H - T - B) * (1 - (v - lo) / (hi - lo))
  return <figure className="chart"><figcaption><h3>What does fairness cost?</h3><p>Left is fairer, lower is safer. Select a model to load it.</p></figcaption>
    <div ref={ref}>{W > 0 && <svg width={W} height={H} role="group" aria-label="Model options">
      {[lo, hi].map(v => <g key={v}><line x1={L} x2={W} y1={Y(v)} y2={Y(v)} className="grid" /><text x={L - 8} y={Y(v) + 5} textAnchor="end">{v}%</text></g>)}
      <text x={L} y={H - 6}>No gap</text><text x={W - 2} y={H - 6} textAnchor="end">Wider gap</text>
      <motion.path initial={false} transition={spring} animate={{ d: 'M' + pts.map(p => `${X(p.gap)},${Y(p.unpaid)}`).join('L') }} className="link" />
      {pts.map(p => { const on = active === p.k, end = X(p.gap) > W * .6, dy = p.k === 'fair' ? 24 : p.k === 'hide' ? -24 : 0; return <motion.g key={p.k} role="button" tabIndex={0} aria-pressed={on} aria-label={`${p.name}: gap ${p.gap.toFixed(0)} points, ${p.unpaid.toFixed(0)}% unpaid`} initial={false} animate={{ x: X(p.gap), y: Y(p.unpaid) }} transition={spring} onClick={() => onPick(p.k)} onKeyDown={e => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), onPick(p.k))} className={'pt' + (on ? ' on' : '')}><circle r={24} fill="transparent" /><circle r={on ? 11 : 8} className="dot" /><text x={end ? -18 : 18} y={-6 + dy} textAnchor={end ? 'end' : 'start'} className="nm">{p.name}</text><text x={end ? -18 : 18} y={12 + dy} textAnchor={end ? 'end' : 'start'}>{p.unpaid.toFixed(0)}% unpaid</text></motion.g> })}</svg>}</div></figure>
}
