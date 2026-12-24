import { useState } from 'react'
import { motion } from 'motion/react'
import { groups, type Key } from './groups'
import { useT } from './i18n'
import type { ViewOut } from './api'

export default function Counts({ view, names, pick, onPick }: { view: ViewOut; names: [string, string]; pick: number | null; onPick: (row: number) => void }) {
  const t = useT(), [open, setOpen] = useState<Key>('wd'), [shownCount, setShown] = useState(300)
  // Only people with a known group and answer are counted.
  const at = view.rows.map((_, i) => i).filter(i => view.side[i] !== null && view.ok[i] !== null)
  const all = groups(at.map(i => ({ w: view.side[i] === 'a' })), { ok: at.map(i => view.ok[i] as boolean), changed: at.map(i => view.changed[i]) })
  const by = Object.fromEntries(all.map(g => [g.key, g])) as Record<Key, (typeof all)[number]>
  const name = (k: Key) => names[k[0] === 'w' ? 0 : 1], size = (k: Key) => by[k[0] + 'a' as Key].ids.length + by[k[0] + 'd' as Key].ids.length || 1
  const list = by[open].ids, outcome = t(open[1] === 'a' ? 'approved' : 'declined')
  return <div className="counts">
    <div className="outcomes" aria-live="polite">{([['approved', ['wa', 'ma']], ['declined', ['wd', 'md']]] as const).map(([title, keys]) => <section key={title}><h2>{t(title)}</h2>
      {keys.map(k => { const g = by[k], total = g.ids.length; return <button key={k} className="row" aria-pressed={open === k} onClick={() => { setOpen(k); setShown(300) }}>
        <span>{name(k)}<b>{total}</b></span>
        <span className="track"><motion.i className={k[0]} initial={false} animate={{ width: 100 * (total - g.changed) / size(k) + '%' }} /><motion.i className="chg" initial={false} animate={{ width: 100 * g.changed / size(k) + '%' }} /></span>
        <small>{g.changed ? <em>{t('changedN', { n: g.changed })}</em> : t('noneChanged')}</small></button> })}</section>)}</div>
    <div className="list"><h3>{t('selectApplicant', { group: name(open), outcome })}</h3>
      <div>{list.slice(0, shownCount).map(i => { const row = view.rows[at[i]], changed = view.changed[at[i]]; return <button key={row} className={changed ? 'chg' : ''} aria-pressed={pick === row} aria-label={t('applicant', { n: row + 1 })} onClick={() => onPick(row)}>{row + 1}</button> })}
        {list.length > shownCount && <button onClick={() => setShown(shownCount + 300)} aria-label={t('next')}>…</button>}</div></div>
  </div>
}
