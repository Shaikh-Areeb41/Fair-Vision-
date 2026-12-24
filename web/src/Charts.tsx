import { useEffect, useRef, useState } from 'react'
import { useT } from './i18n'
import type { CheckOut, ViewOut } from './api'

const pc = (x: number) => Math.round(x * 100) + '%'
function useWidth() {
  const r = useRef<HTMLDivElement>(null), [w, set] = useState(0)
  useEffect(() => { const o = new ResizeObserver(e => set(e[0].contentRect.width)); if (r.current) o.observe(r.current); return () => o.disconnect() }, [])
  return [r, w] as const
}

export function StrengthChart({ strength, names, column }: { strength: NonNullable<ViewOut['strength']>; names: [string, string]; column: string }) {
  const t = useT(), [ref, W] = useWidth(), [hov, setHov] = useState<number | null>(null), H = 214, L = 50, B = 32, T = 12
  const n = strength.bands.length, X = (i: number) => L + 14 + (W - L - 30) * i / Math.max(1, n - 1), Y = (v: number) => T + (H - T - B) * (1 - v)
  const sets = (['a', 'b'] as const).map((s, j) => ({ name: names[j], c: j ? 'var(--men)' : 'var(--women)', d: strength.bands.map((band, i) => ({ i, v: band[s] })).filter(p => p.v) as { i: number; v: number[] }[] }))
  return <figure className="chart"><figcaption><h3>{t('strengthTitle', { column })}</h3><p>{hov === null ? t('strengthLead') : <><b>{t('band', { n: hov + 1 })}</b>: {sets.map(s => `${s.name} ${s.d.find(p => p.i === hov) ? pc(s.d.find(p => p.i === hov)!.v[0]) : '—'}`).join(', ')}</>}</p></figcaption>
    <div ref={ref} dir="ltr">{W > 0 && <svg width={W} height={H} role="img" aria-label={sets.map(s => `${s.name}: ${s.d.map(p => pc(p.v[0])).join(', ')}`).join('. ')} onPointerLeave={() => setHov(null)} onPointerMove={e => { const x = e.clientX - e.currentTarget.getBoundingClientRect().left; setHov(Math.max(0, Math.min(n - 1, Math.round((x - X(0)) / Math.max(1, X(1) - X(0)))))) }}>
      {[0, .5, 1].map(v => <g key={v}><line x1={L} x2={W} y1={Y(v)} y2={Y(v)} className="grid" /><text x={L - 8} y={Y(v) + 5} textAnchor="end">{pc(v)}</text></g>)}
      {hov !== null && <line x1={X(hov)} x2={X(hov)} y1={T} y2={H - B} className="cursor" />}
      {sets.map(s => s.d.length > 0 && <g key={s.name}><path fill={s.c} opacity={.2} d={'M' + s.d.map(p => `${X(p.i)},${Y(p.v[2])}`).join('L') + 'L' + [...s.d].reverse().map(p => `${X(p.i)},${Y(p.v[1])}`).join('L') + 'Z'} />
        <path fill="none" stroke={s.c} strokeWidth={3.5} strokeLinejoin="round" strokeLinecap="round" d={'M' + s.d.map(p => `${X(p.i)},${Y(p.v[0])}`).join('L')} /></g>)}
      <text x={X(0) - 14} y={H - 6}>{t('lowest')}</text><text x={W - 2} y={H - 6} textAnchor="end">{t('highest')}</text></svg>}</div>
    <div className="key"><span><i style={{ background: 'var(--women)' }} />{names[0]}</span><span><i style={{ background: 'var(--men)' }} />{names[1]}</span></div></figure>
}

/** A list, not a scatter: labels cannot overlap and every option is a plain button. */
export function CostChart({ check, active, onPick, name }: { check: CheckOut; active: string; onPick: (view: string) => void; name: (candidate: string) => string }) {
  const t = useT(), list = check.candidates ?? []
  const worst = (c: (typeof list)[number]) => (check.repayment ? c.unpaid_high ?? 0 : 1 - c.agreement)
  const maxGap = Math.max(.01, ...list.map(c => Math.abs(c.gap))), maxCost = Math.max(.01, ...list.map(worst))
  return <figure className="chart"><figcaption><h3>{t('costTitle')}</h3><p>{list.length ? t(check.repayment ? 'costUnpaid' : 'costAgree') : t('costNone')}</p></figcaption>
    <div className="cost">{list.map((c, i) => <button key={c.name} aria-pressed={active === `candidate:${i}`} onClick={() => onPick(`candidate:${i}`)}>
      <b>{name(c.name)}</b>
      <span className="meter"><i style={{ width: 100 * Math.abs(c.gap) / maxGap + '%' }} /></span><small>{t('outGap', { gap: Math.abs(c.gap * 100).toFixed(1) })}</small>
      <span className="meter range" dir="ltr"><i style={check.repayment ? { marginInlineStart: 100 * (c.unpaid_low ?? 0) / maxCost + '%', width: Math.max(2, 100 * ((c.unpaid_high ?? 0) - (c.unpaid_low ?? 0)) / maxCost) + '%' } : { width: 100 * (1 - c.agreement) / maxCost + '%' }} /></span>
      <small>{check.repayment ? t('unpaid', { a: pc(c.unpaid_low ?? 0), b: pc(c.unpaid_high ?? 0) }) : t('differs', { a: pc(1 - c.agreement) })}</small></button>)}</div></figure>
}
