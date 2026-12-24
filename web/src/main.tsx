import { StrictMode, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { MotionConfig } from 'motion/react'
import { Command, Languages, Moon, Sun } from 'lucide-react'
import '@fontsource/familjen-grotesk/400.css'
import '@fontsource/familjen-grotesk/500.css'
import '@fontsource/familjen-grotesk/600.css'
import '@fontsource/familjen-grotesk/700.css'
import '@fontsource/noto-nastaliq-urdu/400.css'
import '@fontsource/noto-nastaliq-urdu/700.css'
import './app.css'
import { LangContext, translate, type Lang } from './i18n'
import type { FileOut } from './api'
import Landing from './Landing'
import Setup from './Setup'
import Workspace from './Workspace'

const idFrom = () => location.pathname.match(/^\/check\/([0-9a-f-]+)$/)?.[1] ?? null

function App() {
  const [id, setId] = useState(idFrom), [file, setFile] = useState<FileOut | null>(null)
  const [dark, setDark] = useState(() => localStorage.getItem('theme') !== 'light'), [lang, setLang] = useState<Lang>(() => (localStorage.getItem('lang') === 'ur' ? 'ur' : 'en'))
  const actions = useRef<{ openMenu: () => void; record: () => void } | null>(null)
  const t = (k: Parameters<typeof translate>[1]) => translate(lang, k)
  const go = (next: string | null) => { history.pushState(null, '', next ? `/check/${next}` : '/'); setFile(null); setId(next); scrollTo(0, 0) }
  useEffect(() => { document.documentElement.dataset.theme = dark ? 'dark' : 'light'; localStorage.setItem('theme', dark ? 'dark' : 'light') }, [dark])
  useEffect(() => { document.documentElement.lang = lang; document.documentElement.dir = lang === 'ur' ? 'rtl' : 'ltr'; localStorage.setItem('lang', lang) }, [lang])
  useEffect(() => { const f = () => { setFile(null); setId(idFrom()) }; addEventListener('popstate', f); return () => removeEventListener('popstate', f) }, [])
  useEffect(() => { const f = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k' && idFrom()) { e.preventDefault(); actions.current?.openMenu() } }; addEventListener('keydown', f); return () => removeEventListener('keydown', f) }, [])
  return <LangContext.Provider value={lang}><MotionConfig reducedMotion="user"><div className={id ? 'app work' : 'app'}>
    <nav className="top"><button className="logo" onClick={() => go(null)}><i />FairVision</button><span className="sp" />
      {id && <button className="find actions-button" onClick={() => actions.current?.openMenu()}><Command size={16} /><span>{t('actions')}</span><kbd>Ctrl K</kbd></button>}
      <button className="find tongue" onClick={() => setLang(lang === 'ur' ? 'en' : 'ur')} lang={lang === 'ur' ? 'en' : 'ur'}><Languages size={17} />{lang === 'ur' ? 'English' : 'اردو'}</button>
      <button className="ico" onClick={() => setDark(!dark)} aria-label={t('theme')}>{dark ? <Sun size={19} /> : <Moon size={19} />}</button>
      {id && <button className="pri" onClick={() => actions.current?.record()}>{t('record')}</button>}</nav>
    {id ? <Workspace key={id} id={id} reset={() => go(null)} shell={a => (actions.current = a)} />
      : file ? <Setup file={file} cancel={() => setFile(null)} started={go} /> : <Landing onFile={setFile} open={go} />}
  </div></MotionConfig></LangContext.Provider>
}
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
