import { useCallback, useEffect, useState } from 'react'
import { api, clearToken, getToken } from './api'
import { currentMonth } from './format'
import TxForm from './components/TxForm'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Movimientos from './pages/Movimientos'
import Presupuestos from './pages/Presupuestos'
import Deudas from './pages/Deudas'
import Ahorro from './pages/Ahorro'

const TABS = [
  { id: 'inicio', label: 'Inicio', icon: '🏡' },
  { id: 'movs', label: 'Movs', icon: '🧾' },
  { id: 'presup', label: 'Presup.', icon: '📊' },
  { id: 'deudas', label: 'Deudas', icon: '💳' },
  { id: 'ahorro', label: 'Ahorro', icon: '🌱' },
]

export default function App() {
  const [authed, setAuthed] = useState(!!getToken())
  const [tab, setTab] = useState('inicio')
  const [debtSection, setDebtSection] = useState('proximos')
  const [month, setMonth] = useState(currentMonth())
  const [categories, setCategories] = useState([])
  const [txModal, setTxModal] = useState(null) // {tx} | {tx:null} para nuevo
  const [refreshKey, setRefreshKey] = useState(0)

  const loadCategories = useCallback(() => {
    api('/api/categories').then(setCategories).catch(() => {})
  }, [])

  useEffect(() => {
    if (authed) loadCategories()
  }, [authed, loadCategories])

  useEffect(() => {
    const onLogout = () => setAuthed(false)
    window.addEventListener('lana-logout', onLogout)
    return () => window.removeEventListener('lana-logout', onLogout)
  }, [])

  if (!authed) return <Login onLogin={() => setAuthed(true)} />

  const logout = () => {
    clearToken()
    setAuthed(false)
  }

  const onSavedTx = () => {
    setTxModal(null)
    setRefreshKey((k) => k + 1)
  }

  return (
    <div className="shell">
      <div className="header">
        <div className="brand">
          Lana<small>tus finanzas, claras</small>
        </div>
        <button className="logout" onClick={logout}>salir</button>
      </div>

      {tab === 'inicio' && (
        <Dashboard
          month={month} setMonth={setMonth} refreshKey={refreshKey} onEditTx={(tx) => setTxModal({ tx })}
          onOpenUpcoming={() => { setDebtSection('proximos'); setTab('deudas') }}
        />
      )}
      {tab === 'movs' && (
        <Movimientos month={month} setMonth={setMonth} refreshKey={refreshKey} onEditTx={(tx) => setTxModal({ tx })} />
      )}
      {tab === 'presup' && (
        <Presupuestos month={month} setMonth={setMonth} categories={categories} refreshKey={refreshKey} />
      )}
      {tab === 'deudas' && (
        <Deudas refreshKey={refreshKey} categories={categories} section={debtSection} setSection={setDebtSection} />
      )}
      {tab === 'ahorro' && <Ahorro refreshKey={refreshKey} />}

      <nav className="bottomnav">
        <div className="bottomnav-inner">
          {TABS.slice(0, 2).map((t) => (
            <button key={t.id} className={`navbtn ${tab === t.id ? 'active' : ''}`} onClick={() => setTab(t.id)}>
              <span className="ico">{t.icon}</span>
              {t.label}
            </button>
          ))}
          <button className="fab" onClick={() => setTxModal({ tx: null })} aria-label="Registrar movimiento">+</button>
          {TABS.slice(2, 4).map((t) => (
            <button key={t.id} className={`navbtn ${tab === t.id ? 'active' : ''}`} onClick={() => setTab(t.id)}>
              <span className="ico">{t.icon}</span>
              {t.label}
            </button>
          ))}
          <button className={`navbtn ${tab === 'ahorro' ? 'active' : ''}`} onClick={() => setTab('ahorro')}>
            <span className="ico">🌱</span>
            Ahorro
          </button>
        </div>
      </nav>

      {txModal && (
        <TxForm
          categories={categories}
          tx={txModal.tx}
          onClose={() => setTxModal(null)}
          onSaved={onSavedTx}
        />
      )}
    </div>
  )
}
