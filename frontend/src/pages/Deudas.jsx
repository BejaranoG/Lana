import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { fmt, fmt0, monthsLabel, payoffDate } from '../format'
import { Bar, Modal } from '../components/ui'
import CreditPayForm from '../components/CreditPayForm'
import Tarjetas, { CardForm, MsiForm, StatementForm } from './Tarjetas'
import Prestamos, { LoanForm } from './Prestamos'
import Proximos from './Proximos'

const SECTIONS = [
  ['proximos', 'Próximos'],
  ['tarjetas', 'Tarjetas'],
  ['prestamos', 'Préstamos'],
  ['plan', 'Plan'],
]
const KIND_ICON = { debt: '⚖️', card: '💳', msi: '🛍', loan: '🏦' }

function DebtForm({ debt, onClose, onSaved }) {
  const [form, setForm] = useState({
    name: debt?.name || '',
    balance: debt ? String(debt.balance) : '',
    rate_annual: debt ? String(debt.rate_annual) : '',
    min_payment: debt ? String(debt.min_payment) : '',
  })
  const [error, setError] = useState('')
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const save = async () => {
    if (!form.name.trim()) return setError('Ponle nombre a la deuda')
    const body = {
      name: form.name.trim(),
      balance: parseFloat(form.balance) || 0,
      rate_annual: parseFloat(form.rate_annual) || 0,
      min_payment: parseFloat(form.min_payment) || 0,
    }
    try {
      if (debt) await api(`/api/debts/${debt.id}`, { method: 'PUT', body })
      else await api('/api/debts', { method: 'POST', body })
      onSaved()
    } catch (e) {
      setError(e.message)
    }
  }

  const remove = async () => {
    if (!confirm(`¿Borrar "${debt.name}" y su historial de pagos?`)) return
    await api(`/api/debts/${debt.id}`, { method: 'DELETE' })
    onSaved()
  }

  return (
    <Modal title={debt ? 'Editar deuda' : 'Nueva deuda'} onClose={onClose}>
      <div className="field">
        <label>Nombre</label>
        <input className="input" value={form.name} onChange={set('name')} placeholder="TDC, préstamo, coche…" />
      </div>
      <div className="field">
        <label>Saldo actual</label>
        <input className="input num" type="text" inputMode="decimal" value={form.balance} onChange={set('balance')} placeholder="$0" />
      </div>
      <div className="row2">
        <div className="field">
          <label>Tasa anual (%)</label>
          <input className="input num" type="text" inputMode="decimal" value={form.rate_annual} onChange={set('rate_annual')} placeholder="p. ej. 45" />
        </div>
        <div className="field">
          <label>Pago mínimo mensual</label>
          <input className="input num" type="text" inputMode="decimal" value={form.min_payment} onChange={set('min_payment')} placeholder="$0" />
        </div>
      </div>
      {error && <p className="coral small mb8">{error}</p>}
      <button className="btn" onClick={save}>{debt ? 'Guardar' : 'Agregar deuda'}</button>
      {debt && <button className="btn danger mt8" onClick={remove}>Borrar deuda</button>}
    </Modal>
  )
}

function PaymentForm({ debt, onClose, onSaved }) {
  const [amount, setAmount] = useState('')
  const [note, setNote] = useState('')
  const [error, setError] = useState('')

  const save = async () => {
    const value = parseFloat(amount)
    if (!value || value <= 0) return setError('Ponle un monto válido')
    try {
      const updated = await api(`/api/debts/${debt.id}/payments`, { method: 'POST', body: { amount: value, note } })
      if (updated.balance === 0) alert(`🎉 ¡Liquidaste "${debt.name}"! Una deuda menos.`)
      onSaved()
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <Modal title={`Abonar a ${debt.name}`} onClose={onClose}>
      <p className="small muted mb8">Saldo actual: <b className="num">{fmt(debt.balance)}</b></p>
      <input
        className="amount-input"
        type="text"
        inputMode="decimal"
        placeholder="$0"
        autoFocus
        value={amount}
        onChange={(e) => setAmount(e.target.value.replace(/[^0-9.]/g, ''))}
      />
      <div className="field mt14">
        <label>Nota (opcional)</label>
        <input className="input" value={note} onChange={(e) => setNote(e.target.value)} />
      </div>
      {error && <p className="coral small mb8">{error}</p>}
      <button className="btn" onClick={save}>Registrar pago</button>
    </Modal>
  )
}

function Simulator() {
  const [extra, setExtra] = useState('')
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)

  const run = async () => {
    setBusy(true)
    try {
      const r = await api('/api/debts/simulate', {
        method: 'POST',
        body: { extra_monthly: parseFloat(extra) || 0 },
      })
      setResult(r)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card">
      <div className="card-title">Plan de pago · ¿bola de nieve o avalancha?</div>
      <p className="small muted mb8">
        Incluye tus tarjetas (las MSI al 0%), préstamos y otras deudas. Además de los mínimos y mensualidades,
        ¿cuánto extra le puedes meter al mes?
      </p>
      <div className="flex gap8">
        <input
          className="input num"
          type="text"
          inputMode="decimal"
          placeholder="$0 extra"
          value={extra}
          onChange={(e) => setExtra(e.target.value.replace(/[^0-9.]/g, ''))}
        />
        <button className="btn small" style={{ flex: 'none' }} disabled={busy} onClick={run}>
          Simular
        </button>
      </div>

      {result && (
        <div className="mt14">
          <p className="small muted mb8">Mínimos y mensualidades: <b className="num">{fmt0(result.min_total)}</b>/mes</p>
          {['avalanche', 'snowball'].map((key) => {
            const r = result[key]
            const isRec = result.recommended === key
            const label = key === 'avalanche' ? '🏔 Avalancha (mayor tasa primero)' : '⛄ Bola de nieve (menor saldo primero)'
            return (
              <div
                key={key}
                style={{
                  border: `1px solid ${isRec ? 'var(--mint)' : 'var(--line)'}`,
                  background: isRec ? 'var(--mint-soft)' : 'var(--surface-2)',
                  borderRadius: 14,
                  padding: 12,
                  marginBottom: 10,
                }}
              >
                <div className="flex between mb8">
                  <span style={{ fontWeight: 700, fontSize: 13.5 }}>{label}</span>
                  {isRec && <span className="badge mint">Recomendada</span>}
                </div>
                {!r.feasible && <p className="coral small">{r.warning}</p>}
                {r.feasible && (
                  <>
                    <div className="small">
                      Libre de deudas en <b>{monthsLabel(r.months)}</b> ({payoffDate(r.months)}) ·
                      intereses: <b className="num">{fmt0(r.total_interest)}</b>
                    </div>
                    <div className="small muted mt8">
                      {r.order.map((o, i) => (
                        <div key={o.key}>{i + 1}. {KIND_ICON[o.kind]} {o.name} — liquidada en {payoffDate(o.payoff_month)}</div>
                      ))}
                    </div>
                  </>
                )}
              </div>
            )
          })}
          {result.interest_saved > 0 && (
            <p className="small center">
              La <b className="mint">{result.recommended === 'avalanche' ? 'avalancha' : 'bola de nieve'}</b> te
              ahorra <b className="num mint">{fmt0(result.interest_saved)}</b> en intereses.
            </p>
          )}
          {result.interest_saved === 0 && (
            <p className="small center muted">
              Con tus deudas actuales, ambas estrategias dan el mismo resultado. La bola de nieve suele motivar más
              porque liquidas deudas pequeñas rápido.
            </p>
          )}
        </div>
      )}
    </div>
  )
}

function Plan({ debts, total, setModal }) {
  return (
    <>
      <div className="card hero" style={{ padding: '18px 16px' }}>
        <div className="label">Deuda total (tarjetas, préstamos y otras)</div>
        <div className="amount num neg" style={{ fontSize: 34, marginBottom: 0 }}>{fmt(total)}</div>
      </div>

      {total > 0 && <Simulator />}

      <div className="card-title" style={{ margin: '18px 4px 10px' }}>Otras deudas</div>
      {debts.length === 0 && (
        <p className="small muted mb8" style={{ padding: '0 4px' }}>
          Para lo que no es tarjeta ni préstamo: un préstamo familiar, un adeudo, etc.
        </p>
      )}
      {debts.map((d) => {
        const paid = Math.max(0, d.original_balance - d.balance)
        return (
          <div key={d.id} className="card">
            <div className="flex between mb8">
              <span style={{ fontWeight: 700 }}>{d.name}</span>
              <span className="num" style={{ fontWeight: 700 }}>{fmt(d.balance)}</span>
            </div>
            <Bar value={paid} max={d.original_balance || 1} color="" />
            <div className="flex between small muted" style={{ marginTop: 6 }}>
              <span>{d.rate_annual}% anual · mín. {fmt0(d.min_payment)}</span>
              <span className="num">pagado {fmt0(paid)}</span>
            </div>
            <div className="flex gap8 mt14">
              <button className="btn small" onClick={() => setModal({ type: 'debtpay', debt: d })}>Abonar</button>
              <button className="btn ghost small" onClick={() => setModal({ type: 'form', debt: d })}>Editar</button>
            </div>
          </div>
        )
      })}
      <button className="btn ghost" onClick={() => setModal({ type: 'form', debt: null })}>+ Agregar otra deuda</button>
    </>
  )
}

export default function Deudas({ refreshKey, categories, section, setSection }) {
  const [data, setData] = useState(null)
  const [modal, setModal] = useState(null)
  const [version, setVersion] = useState(0)

  const load = useCallback(() => {
    Promise.all([api('/api/debts'), api('/api/cards'), api('/api/loans'), api('/api/upcoming?days=45')])
      .then(([debts, cards, loans, upcoming]) => setData({ debts, cards, loans, upcoming }))
      .catch(() => {})
  }, [])

  useEffect(load, [load, refreshKey, version])

  if (!data) return <span className="spin" />

  const reload = () => setVersion((v) => v + 1)
  const saved = () => { setModal(null); reload() }
  const close = () => setModal(null)
  const total = [...data.debts, ...data.cards, ...data.loans].reduce((s, d) => s + d.balance, 0)

  return (
    <>
      <div className="seg tabs">
        {SECTIONS.map(([id, label]) => (
          <button key={id} className={section === id ? 'active plain' : ''} onClick={() => setSection(id)}>{label}</button>
        ))}
      </div>

      {section === 'proximos' && <Proximos upcoming={data.upcoming} setModal={setModal} />}
      {section === 'tarjetas' && <Tarjetas cards={data.cards} version={version} setModal={setModal} reload={reload} />}
      {section === 'prestamos' && <Prestamos loans={data.loans} version={version} setModal={setModal} reload={reload} />}
      {section === 'plan' && <Plan debts={data.debts} total={total} setModal={setModal} />}

      {modal?.type === 'pay' && (
        <CreditPayForm target={modal.target} presets={modal.presets} categories={categories} onClose={close} onSaved={saved} />
      )}
      {modal?.type === 'card' && <CardForm card={modal.card} onClose={close} onSaved={saved} />}
      {modal?.type === 'stmt' && <StatementForm card={modal.card} statement={modal.statement} onClose={close} onSaved={saved} />}
      {modal?.type === 'msi' && <MsiForm card={modal.card} plan={modal.plan} onClose={close} onSaved={saved} />}
      {modal?.type === 'loan' && <LoanForm loan={modal.loan} onClose={close} onSaved={saved} />}
      {modal?.type === 'form' && <DebtForm debt={modal.debt} onClose={close} onSaved={saved} />}
      {modal?.type === 'debtpay' && <PaymentForm debt={modal.debt} onClose={close} onSaved={saved} />}
    </>
  )
}
