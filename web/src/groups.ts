export const KEYS = ['wa', 'ma', 'wd', 'md'] as const
export type Key = (typeof KEYS)[number]

/** The four outcome groups. Applicants whose answer changed come first. */
export function groups(people: readonly { w: boolean }[], result: { ok: boolean[]; changed: boolean[] }) {
  return KEYS.map(key => {
    const ids = people.flatMap((p, i) => (p.w === (key[0] === 'w') && result.ok[i] === (key[1] === 'a') ? [i] : []))
    ids.sort((a, b) => Number(result.changed[b]) - Number(result.changed[a]))
    return { key, ids, changed: ids.filter(i => result.changed[i]).length }
  })
}
