// Synthetic applicants with planted bias. The real engine replaces this file.
export type Person = { id: number; w: boolean; inc: number; hist: number; sim: boolean; merit: number; paid: boolean }
export type Rule = { gender: boolean; sim: boolean; flip: boolean; n: number }
export const G = 0.62, K = 0.55
let s = 20270114
const R = () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
const N = () => Math.sqrt(-2 * Math.log(1 - R())) * Math.cos(2 * Math.PI * R())
export const people: Person[] = Array.from({ length: 600 }, (_, id) => {
  const w = id % 2 === 0, inc = N(), hist = N(), sim = R() < (w ? 0.42 : 0.94), merit = 0.6 * inc + 0.8 * hist
  return { id, w, inc, hist, sim, merit, paid: R() < 1 / (1 + Math.exp(-(1.5 + 1.5 * merit))) }
})
export const score = (p: Person, r: Pick<Rule, 'gender' | 'sim'>, w = p.w) => p.merit - (r.gender && w ? G : 0) - (r.sim && !p.sim ? K : 0)
export function run(r: Rule) {
  const base = people.map(p => score(p, r))
  const cut = [...base].sort((a, b) => b - a)[r.n]
  const before = base.map(v => v > cut)
  const ok = r.flip ? people.map(p => score(p, r, !p.w) > cut) : before
  // "Changed" compares with the flip's own starting point, or with today's model at the same number of loans.
  const today = people.map(p => score(p, { gender: true, sim: true })), tc = [...today].sort((a, b) => b - a)[r.n]
  const ref = r.flip ? before : today.map(v => v > tc)
  const changed = ok.map((v, i) => v !== ref[i])
  const count = (w: boolean, f: boolean[]) => people.reduce((n, p, i) => n + (p.w === w && f[i] ? 1 : 0), 0)
  const got = ok.filter(Boolean).length
  return {
    ok, cut, changed, women: count(true, ok), men: count(false, ok), changedCount: changed.filter(Boolean).length,
    gain: people.filter((p, i) => p.w && ok[i] && !ref[i]).length, loss: people.filter((p, i) => !p.w && !ok[i] && ref[i]).length,
    unpaid: people.filter((p, i) => ok[i] && !p.paid).length / Math.max(1, got),
  }
}
export type Result = ReturnType<typeof run>
export const PRESETS = {
  today: { gender: true, sim: true, flip: false }, flip: { gender: true, sim: true, flip: true },
  hide: { gender: false, sim: true, flip: false }, fair: { gender: false, sim: false, flip: false },
} as const
export type Preset = keyof typeof PRESETS
export function wilson(k: number, n: number) { const z = 1.96, p = k / n, d = 1 + z * z / n, c = (p + z * z / 2 / n) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return [p, Math.max(0, c - h), Math.min(1, c + h)] as const }
const order = [...people].sort((a, b) => a.merit - b.merit), bin: number[] = []
export const BINS = 8
order.forEach((p, r) => (bin[p.id] = Math.floor(r / (600 / BINS))))
export const curve = (ok: boolean[], w: boolean) => Array.from({ length: BINS }, (_, b) => { const g = people.filter(p => p.w === w && bin[p.id] === b); return wilson(g.filter(p => ok[p.id]).length, g.length) })
export const smallest = Math.min(...[true, false].flatMap(w => Array.from({ length: BINS }, (_, b) => people.filter(p => p.w === w && bin[p.id] === b).length)))
const mean = (w: boolean) => { const g = people.filter(p => p.w === w); return g.reduce((a, p) => a + p.merit, 0) / g.length }
export const meritGap = Math.abs(mean(false) - mean(true))
export const noSim = { women: people.filter(p => p.w && !p.sim).length, men: people.filter(p => !p.w && !p.sim).length }
export const rupees = (p: Person) => 'Rs ' + (Math.round((62 + p.inc * 15) * 2) * 500).toLocaleString('en-PK')
export const repaid = (p: Person) => Math.max(0, Math.min(10, Math.round(6.5 + p.hist * 1.8)))
