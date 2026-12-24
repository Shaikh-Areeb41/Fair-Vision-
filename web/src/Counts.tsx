import { useState } from 'react'
import { motion } from 'motion/react'
import { groups, type Key } from './groups'
import { people, type Result } from './sim'

const NAMES: Record<Key, string> = { wa: 'Women', ma: 'Men', wd: 'Women', md: 'Men' }
const OUTCOMES = [['Approved', ['wa', 'ma']], ['Declined', ['wd', 'md']]] as const

export default function Counts({ result, pick, onPick }: { result: Result; pick: number | null; onPick: (i: number) => void }) {
  const [open, setOpen] = useState<Key>('wd')
  const all = groups(people, result), by = Object.fromEntries(all.map(g => [g.key, g])) as Record<Key, (typeof all)[number]>
  const shown = by[open], outcome = open[1] === 'a' ? 'approved' : 'declined'
  return <div className="counts">
    <div className="outcomes" aria-live="polite">{OUTCOMES.map(([title, keys]) => <section key={title}><h2>{title}</h2>
      {keys.map(k => { const g = by[k], total = g.ids.length; return <button key={k} className="row" aria-pressed={open === k} onClick={() => setOpen(k)}>
        <span>{NAMES[k]}<b>{total}</b></span>
        <span className="track"><motion.i className={k[0]} initial={false} animate={{ width: (total - g.changed) / 3 + '%' }} /><motion.i className="chg" initial={false} animate={{ width: g.changed / 3 + '%' }} /></span>
        <small>{g.changed ? <em>{g.changed} changed answer</em> : 'None changed'}</small></button> })}</section>)}</div>
    <div className="list"><h3>{NAMES[open]} {outcome}: select an applicant</h3>
      <div>{shown.ids.map(i => <button key={i} className={result.changed[i] ? 'chg' : ''} aria-pressed={pick === i} aria-label={`Applicant ${i + 1}${result.changed[i] ? ', answer changed' : ''}`} onClick={() => onPick(i)}>{i + 1}</button>)}</div></div>
  </div>
}
