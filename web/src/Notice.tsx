import { known, useT } from './i18n'

export default function Notice({ code, detail }: { code: string; detail?: string }) {
  const t = useT(), title = known(code) ? code : 'failed', body = `${title}Body`
  return <div className="notice" role="alert"><b>{t(title)}</b>{known(body) && <p>{t(body)}</p>}{detail && <p dir="auto" className="soft">{detail}</p>}</div>
}
