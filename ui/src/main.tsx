import { createRoot } from 'react-dom/client'
import { App } from './App'
import { getSettings } from './bridge'
import './styles.css'

const settings = await getSettings()
createRoot(document.getElementById('root')!).render(<App settings={settings} />)
