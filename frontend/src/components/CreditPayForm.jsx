import { useState } from 'react'
import { api } from '../api'
import { fmt, fmt0, num, onlyNum, todayISO } from '../format'
import { Modal } from './ui'

/**
 * Pago a tarjeta o préstamo. target = { kind: 'card'|'loan', id, name, balance? }
 * presets = [{ label, amount }] para llenar el monto con un tap.
 */
export default function CreditPayForm({ target, presets = [], categories, onClose, onSaved }) {
  const isLoan = target.kind === 'loan'
  const [amount, setAmount] = useState(presets[0]?.amount ? String(presets[0].amount) : '')
  const [date, setDate] = useState(todayISO())
  const [note, setNote] = useState('')
  const [extra, setExtra] = useState(false)
  // En tarjetas, apagado: las compras ya se registraron como gasto al hacerlas.
  const [asTx, setAsTx] = useState(isLoan)
  const [categoryId, setCategoryId] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const save = async () => {
    const value = num(amount)
    if (value <= 0) return setError('Ponle un monto válido')
    setBusy(true)
    try {
      const updated = await api(`/api/${isLoan ? 'loans' : 'cards'}/${target.id}/payments`, {
        method: 'POST',
        body: { amount: value, date, note, is_extra: extra, create_transaction: asTx, category_id: asTx ? categoryId : null },
      })
      if (isLoan && updated.balance === 0) alert(`🎉 ¡Liquidaste "${target.name}"!`)
      onSaved()
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <Modal title={`Pagar ${target.name}`} onClose={onClose}>
      {target.balance != null && (
        <p className="small muted mb8">Saldo actual: <b className="num">{fmt(target.balance)}</b></p>
      )}
      <input className="amount-input" type="text" inputMode="decimal" placeholder="$0" autoFocus
        value={amount} onChange={onlyNum(setAmount)} />
      {presets.length > 0 && (
        <div className="chips mt8" style={{ justifyContent: 'center' }}>
          {presets.map((p) => (
            <button key={p.label} className={`chip ${num(amount) === p.amount ? 'active' : ''}`}
              onClick={() => setAmount(String(p.amount))}>
              {p.label} <span className="num">{fmt0(p.amount)}</span>
            </button>
          ))}
        </div>
      )}

      <div className="row2 mt14">
        <div className="field">
          <label>Fecha</label>
          <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </div>
        <div className="field">
          <label>Nota (opcional)</label>
          <input className="input" value={note} onChange={(e) => setNote(e.target.value)} />
        </div>
      </div>

      {isLoan && (
        <label className="check">
          <input type="checkbox" checked={extra} onChange={(e) => setExtra(e.target.checked)} />
          <span>Abono a capital <span className="muted">(va completo al saldo y no cuenta como mensualidad)</span></span>
        </label>
      )}

      <label className="check">
        <input type="checkbox" checked={asTx} onChange={(e) => setAsTx(e.target.checked)} />
        <span>
          Registrar también como gasto del mes
          {!isLoan && (
            <span className="muted small" style={{ display: 'block' }}>
              Déjalo apagado si ya registraste tus compras con esta tarjeta; si no, se contarían doble.
            </span>
          )}
        </span>
      </label>
      {asTx && (
        <div className="field">
          <label>Categoría del gasto</label>
          <div className="chips">
            {categories.filter((c) => c.kind === 'expense').map((c) => (
              <button key={c.id} className={`chip ${categoryId === c.id ? 'active' : ''}`}
                onClick={() => setCategoryId(categoryId === c.id ? null : c.id)}>
                <span>{c.icon}</span> {c.name}
              </button>
            ))}
          </div>
        </div>
      )}

      {error && <p className="coral small mb8">{error}</p>}
      <button className="btn" disabled={busy} onClick={save}>Registrar pago</button>
    </Modal>
  )
}
