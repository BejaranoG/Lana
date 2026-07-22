import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { todayISO } from '../format'
import { Modal } from './ui'

/**
 * Captura rápida de gasto/ingreso. Si recibe `tx`, edita (y permite borrar).
 * Flujo pensado para tres taps: monto → categoría → guardar.
 */
export default function TxForm({ categories, tx, onClose, onSaved }) {
  const [kind, setKind] = useState(tx?.kind || 'expense')
  const [amount, setAmount] = useState(tx ? String(tx.amount) : '')
  const [categoryId, setCategoryId] = useState(tx?.category_id ?? null)
  const [note, setNote] = useState(tx?.note || '')
  const [date, setDate] = useState(tx?.date || todayISO())
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const amountRef = useRef(null)

  useEffect(() => {
    amountRef.current?.focus()
  }, [])

  const cats = categories.filter((c) => c.kind === kind)

  const save = async () => {
    const value = parseFloat(amount)
    if (!value || value <= 0) return setError('Ponle un monto válido')
    setBusy(true)
    setError('')
    try {
      const body = { kind, amount: value, category_id: categoryId, note, date }
      if (tx) await api(`/api/transactions/${tx.id}`, { method: 'PUT', body })
      else await api('/api/transactions', { method: 'POST', body })
      onSaved()
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!confirm('¿Borrar este movimiento?')) return
    setBusy(true)
    try {
      await api(`/api/transactions/${tx.id}`, { method: 'DELETE' })
      onSaved()
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <Modal title={tx ? 'Editar movimiento' : 'Registrar'} onClose={onClose}>
      <div className="seg" style={{ marginBottom: 14 }}>
        <button
          className={kind === 'expense' ? 'active expense' : ''}
          onClick={() => { setKind('expense'); setCategoryId(null) }}
        >
          Gasto
        </button>
        <button
          className={kind === 'income' ? 'active income' : ''}
          onClick={() => { setKind('income'); setCategoryId(null) }}
        >
          Ingreso
        </button>
      </div>

      <input
        ref={amountRef}
        className="amount-input"
        type="text"
        inputMode="decimal"
        placeholder="$0"
        value={amount}
        onChange={(e) => setAmount(e.target.value.replace(/[^0-9.]/g, ''))}
      />

      <div className="field mt14">
        <label>Categoría</label>
        <div className="chips">
          {cats.map((c) => (
            <button
              key={c.id}
              className={`chip ${categoryId === c.id ? 'active' : ''}`}
              onClick={() => setCategoryId(categoryId === c.id ? null : c.id)}
            >
              <span>{c.icon}</span> {c.name}
            </button>
          ))}
        </div>
      </div>

      <div className="row2">
        <div className="field">
          <label>Nota (opcional)</label>
          <input className="input" value={note} onChange={(e) => setNote(e.target.value)} placeholder="¿En qué fue?" />
        </div>
        <div className="field">
          <label>Fecha</label>
          <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </div>
      </div>

      {error && <p className="coral small mb8">{error}</p>}

      <button className="btn" disabled={busy} onClick={save}>
        {tx ? 'Guardar cambios' : kind === 'expense' ? 'Registrar gasto' : 'Registrar ingreso'}
      </button>
      {tx && (
        <button className="btn danger mt8" disabled={busy} onClick={remove}>
          Borrar
        </button>
      )}
    </Modal>
  )
}
