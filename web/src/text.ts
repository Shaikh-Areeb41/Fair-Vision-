import type { CheckOut, Step } from './api'
import { useT } from './i18n'

type T = ReturnType<typeof useT>

/** The sample's own group names, translated. A user's values are shown as written. */
export function groupName(t: T, check: Pick<CheckOut, 'sample'>, label: string) {
  if (!check.sample) return label
  const names: Record<string, [string, string]> = { female: ['Women', 'خواتین'], male: ['Men', 'مرد'] }
  return names[label]?.[t.lang === 'ur' ? 1 : 0] ?? label
}
export function columnName(t: T, check: Pick<CheckOut, 'sample'>, name: string) {
  if (!check.sample) return name
  const names: Record<string, [string, string]> = { gender: ['gender', 'صنف'], income: ['income', 'آمدنی'], repayment_history: ['repayment history', 'ادائیگی کا ریکارڈ'], sim_in_own_name: ['SIM ownership', 'سم کی ملکیت'] }
  return names[name]?.[t.lang === 'ur' ? 1 : 0] ?? name
}

const points = (x: number | null | undefined) => (x == null ? '—' : Math.abs(x * 100).toFixed(1))

export function statement(t: T, c: CheckOut): string {
  if (c.verdict === 'no meaningful gap found') return t('sayNoGap')
  if (c.verdict !== 'unfair treatment found') return t('sayUnsure')
  const flip = c.tests?.flip
  if (flip && c.test_verdicts?.flip === 'unfair treatment found') return t('sayFlip', { column: columnName(t, c, c.setup.group.column), n: Number(flip.changed), total: Number(flip.scored) })
  const similar = c.test_verdicts?.match === 'unfair treatment found'
  const gap = Number(c.tests?.[similar ? 'match' : 'rates']?.gap)
  const group = groupName(t, c, c.labels[gap < 0 ? 0 : 1])
  return t(c.has_model ? (similar ? 'sayModelSimilar' : 'sayModelLower') : similar ? 'saySimilar' : 'sayLower', { group })
}

export function outcomeText(t: T, c: CheckOut, step: Step): string {
  const f = step.facts as any
  if (step.tool === 'compare_rates') { const [a, b] = f.groups; return t('outRates', { a: groupName(t, c, a.name), ka: a.approved, na: a.people, b: groupName(t, c, b.name), kb: b.approved, nb: b.people }) }
  if (step.tool === 'flip_field') return t('outFlip', { n: f.changed, total: f.scored })
  if (step.tool === 'match_people') return t('outMatch', { n: f.matched_total, m: f.unmatched_total }) + (f.gap == null ? '' : ' ' + t('outGap', { gap: points(f.gap) }))
  if (step.tool === 'find_proxies') { const top = f.stand_ins[0]; return t('outProxy', { columns: top.columns.map((n: string) => columnName(t, c, n)).join(' + '), auc: top.predicts_group_auc?.toFixed(2) ?? '—' }) }
  if (step.tool === 'neutralise_feature') return t('outNeutral', { column: columnName(t, c, f.column), gap: points(f.gap_reduction) })
  if (step.tool === 'try_alternatives') return f.candidates.length ? t('outAlt', { n: f.compared, gap: points(Math.min(...f.candidates.map((x: any) => Math.abs(x.gap)))) }) : t('costNone')
  return ''
}
