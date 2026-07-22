import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { fmt, fmt0 } from '../format'
import { Bar, Modal } from '../components/ui'

const ICONS = ['🎯', '🛟', '✈️', '🏠', '🚗', '💻', '🎓', '💍', '🏖', '🐣']

function GoalForm({ goal, onClose, onSaved }) {
  const [name, setName] = useState(goal?.name || '')
  const [target, setTarget] = useState(goal ? String(goal.target_amount) : '')
  const [icon, setIcon] = useState(goal?.icon || '🎯')
  const [error, setError] = useState('')

  const save = async () => {
    const value = parseFloat(target)
    if (!name.trim()) return setError('Ponle nombre a tu meta')
    if (!value || value <= 0) return setError('Ponle una meta de monto')
    const body = { name: name.trim(), target_amount: value, icon }
    try {
      if (goal) await api(`/api/goals/${goal.id}`, { method: 'PUT', body })
      else await api('/api/goals', { method: 'POST', body })
      onSaved()
    } catch (e) {
      setError(e.message)
    }
  }

  const remove = async () => {
    if (!confirm(`¿Borrar la meta "${goal.name}"?`)) return
    await api(`/api/goals/${goal.id}`, { method: 'DELETE' })
    onSaved()
  }

  return (
    <Modal title={goal ? 'Editar meta' : 'Nueva meta'} onClose={onClose}>
      <div className="field">
        <label>¿Para qué estás ahorrando?</label>
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Fondo de emergencia, viaje…" />
      </div>
      <div className="field">
        <label>Meta</label>
        <input className="input num" type="text" inputMode="decimal" value={target} onChange={(e) => setTarget(e.target.value.replace(/[^0-9.]/g, ''))} placeholder="$0" />
      </div>
      <div className="field">
        <label>Ícono</label>
        <div className="chips">
          {ICONS.map((i) => (
            <button key={i} className={`chip ${icon === i ? 'active' : ''}`} onClick={() => setIcon(i)}>{i}</button>
          ))}
        </div>
      </div>
      {error && <p className="coral small mb8">{error}</p>}
      <button className="btn" onClick={save}>{goal ? 'Guardar' : 'Crear meta'}</button>
      {goal && <button className="btn danger mt8" onClick={remove}>Borrar meta</button>}
    </Modal>
  )
}

function ContribForm({ goal, onClose, onSaved }) {
  const [amount, setAmount] = useState('')
  const [error, setError] = useState('')

  const save = async () => {
    const value = parseFloat(amount)
    if (!value || value <= 0) return setError('Ponle un monto válido')
    try {
      const updated = await api(`/api/goals/${goal.id}/contributions`, { method: 'POST', body: { amount: value } })
      if (updated.saved >= updated.target_amount) alert(`🎉 ¡Completaste "${goal.name}"!`)
      onSaved()
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <Modal title={`Aportar a ${goal.icon} ${goal.name}`} onClose={onClose}>
      <p className="small muted mb8">
        Llevas <b className="num mint">{fmt(goal.saved)}</b> de <b className="num">{fmt(goal.target_amount)}</b>
      </p>
      <input
        className="amount-input"
        type="text"
        inputMode="decimal"
        placeholder="$0"
        autoFocus
        value={amount}
        onChange={(e) => setAmount(e.target.value.replace(/[^0-9.]/g, ''))}
      />
      {error && <p className="coral small mb8 mt8">{error}</p>}
      <button className="btn mt14" onClick={save}>Aportar</button>
    </Modal>
  )
}

export default function Ahorro({ refreshKey }) {
  const [goals, setGoals] = useState(null)
  const [modal, setModal] = useState(null) // {type:'form'|'contrib', goal}
  const [tick, setTick] = useState(0)

  const load = useCallback(() => {
    api('/api/goals').then(setGoals).catch(() => {})
  }, [])

  useEffect(load, [load, refreshKey, tick])

  if (!goals) return <span className="spin" />

  const totalSaved = goals.reduce((s, g) => s + g.saved, 0)
  const totalTarget = goals.reduce((s, g) => s + g.target_amount, 0)
  const saved = () => { setModal(null); setTick((t) => t + 1) }

  return (
    <>
      <div className="card hero" style={{ padding: '18px 16px' }}>
        <div className="label">Ahorrado en tus metas</div>
        <div className="amount num pos" style={{ fontSize: 34, marginBottom: 6 }}>{fmt(totalSaved)}</div>
        {totalTarget > 0 && <Bar value={totalSaved} max={totalTarget} />}
      </div>

      {goals.length === 0 && (
        <div className="empty card">
          <div className="big">🌱</div>
          Aún no tienes metas de ahorro. Empieza con un fondo de emergencia: 3 meses de tus gastos.
        </div>
      )}

      {goals.map((g) => {
        const pct = g.target_amount > 0 ? Math.min(100, Math.round((g.saved / g.target_amount) * 100)) : 0
        const done = g.saved >= g.target_amount
        return (
          <div key={g.id} className="card">
            <div className="flex between mb8">
              <span style={{ fontWeight: 700 }}>{g.icon} {g.name}</span>
              {done ? <span className="badge mint">¡Completa!</span> : <span className="muted small num">{pct}%</span>}
            </div>
            <Bar value={g.saved} max={g.target_amount} color="" />
            <div className="flex between small muted" style={{ marginTop: 6 }}>
              <span className="num">{fmt0(g.saved)} / {fmt0(g.target_amount)}</span>
              {!done && <span className="num">faltan {fmt0(g.target_amount - g.saved)}</span>}
            </div>
            <div className="flex gap8 mt14">
              <button className="btn small" onClick={() => setModal({ type: 'contrib', goal: g })}>Aportar</button>
              <button className="btn ghost small" onClick={() => setModal({ type: 'form', goal: g })}>Editar</button>
            </div>
          </div>
        )
      })}

      <button className="btn ghost" onClick={() => setModal({ type: 'form', goal: null })}>
        + Nueva meta
      </button>

      {modal?.type === 'form' && <GoalForm goal={modal.goal} onClose={() => setModal(null)} onSaved={saved} />}
      {modal?.type === 'contrib' && <ContribForm goal={modal.goal} onClose={() => setModal(null)} onSaved={saved} />}
    </>
  )
}
