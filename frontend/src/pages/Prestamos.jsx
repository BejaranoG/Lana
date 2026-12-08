import { useEffect, useState } from 'react'
import { api } from '../api'
import { fmt, fmt0, monthYear, num, onlyNum, shortDate, todayISO } from '../format'
import { Bar, Modal } from '../components/ui'

export const LOAN_KINDS = {
  personal: 'Personal', automotriz: 'Automotriz', nomina: 'Nómina', hipotecario: 'Hipotecario', otro: 'Otro',
}

export function LoanForm({ loan, onClose, onSaved }) {
  const [f, setF] = useState({
    name: loan?.name || '', institution: loan?.institution || '', kind: loan?.kind || 'personal',
    original_amount: loan ? String(loan.original_amount) : '', balance: loan ? String(loan.balance) : '',
    rate_annual: loan ? String(loan.rate_annual) : '', term_months: loan ? String(loan.term_months) : '',
    payment_amount: loan ? String(loan.payment_amount) : '', frequency: loan?.frequency || 'monthly',
    payment_day: loan ? String(loan.payment_day) : '', start_date: loan?.start_date || todayISO(),
    paid_before: loan ? String(loan.paid_before) : '0',
  })
  const [error, setError] = useState('')
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const setNum = (k) => onlyNum((v) => setF({ ...f, [k]: v }))
  const monthly = f.frequency === 'monthly'

  const save = async () => {
    if (!f.name.trim()) return setError('Ponle nombre al préstamo')
    const term = parseInt(f.term_months, 10)
    const day = parseInt(f.payment_day, 10) || 1
    if (!(term >= 1)) return setError('Pon el plazo en meses')
    if (monthly && !(day >= 1 && day <= 31)) return setError('El día de pago va del 1 al 31')
    const body = {
      ...f, name: f.name.trim(), institution: f.institution.trim(),
      original_amount: num(f.original_amount), balance: num(f.balance), rate_annual: num(f.rate_annual),
      term_months: term, payment_amount: num(f.payment_amount), payment_day: day,
      paid_before: parseInt(f.paid_before, 10) || 0, archived: loan?.archived || false,
    }
    try {
      await api(loan ? `/api/loans/${loan.id}` : '/api/loans', { method: loan ? 'PUT' : 'POST', body })
      onSaved()
    } catch (e) { setError(e.message) }
  }

  const remove = async () => {
    if (!confirm(`¿Borrar "${loan.name}" y su historial de pagos?`)) return
    await api(`/api/loans/${loan.id}`, { method: 'DELETE' })
    onSaved()
  }

  return (
    <Modal title={loan ? 'Editar préstamo' : 'Nuevo préstamo'} onClose={onClose}>
      <div className="row2">
        <div className="field"><label>Nombre</label>
          <input className="input" value={f.name} onChange={set('name')} placeholder="Auto, personal…" /></div>
        <div className="field"><label>Institución</label>
          <input className="input" value={f.institution} onChange={set('institution')} placeholder="Banorte" /></div>
      </div>
      <div className="field"><label>Tipo</label>
        <div className="chips">
          {Object.entries(LOAN_KINDS).map(([k, label]) => (
            <button key={k} className={`chip ${f.kind === k ? 'active' : ''}`} onClick={() => setF({ ...f, kind: k })}>{label}</button>
          ))}
        </div>
      </div>
      <div className="row2">
        <div className="field"><label>Saldo actual</label>
          <input className="input num" inputMode="decimal" value={f.balance} onChange={setNum('balance')} placeholder="$0" /></div>
        <div className="field"><label>Monto original</label>
          <input className="input num" inputMode="decimal" value={f.original_amount} onChange={setNum('original_amount')} placeholder="= saldo" /></div>
      </div>
      <div className="row2">
        <div className="field"><label>Tasa anual (%)</label>
          <input className="input num" inputMode="decimal" value={f.rate_annual} onChange={setNum('rate_annual')} placeholder="p. ej. 14" /></div>
        <div className="field"><label>Plazo (meses)</label>
          <input className="input num" inputMode="numeric" value={f.term_months} onChange={setNum('term_months')} placeholder="48" /></div>
      </div>
      <div className="field"><label>Frecuencia</label>
        <div className="seg">
          <button className={monthly ? 'active plain' : ''} onClick={() => setF({ ...f, frequency: 'monthly' })}>Mensual</button>
          <button className={!monthly ? 'active plain' : ''} onClick={() => setF({ ...f, frequency: 'biweekly' })}>Quincenal (15 y fin de mes)</button>
        </div>
      </div>
      <div className="row2">
        <div className="field"><label>{monthly ? 'Mensualidad' : 'Pago quincenal'}</label>
          <input className="input num" inputMode="decimal" value={f.payment_amount} onChange={setNum('payment_amount')} placeholder="$0" /></div>
        {monthly ? (
          <div className="field"><label>Día de pago</label>
            <input className="input num" inputMode="numeric" value={f.payment_day} onChange={setNum('payment_day')} placeholder="1-31" /></div>
        ) : <div />}
      </div>
      <div className="row2">
        <div className="field"><label>Fecha de inicio</label>
          <input className="input" type="date" value={f.start_date} onChange={set('start_date')} /></div>
        <div className="field"><label>Pagos ya hechos</label>
          <input className="input num" inputMode="numeric" value={f.paid_before} onChange={setNum('paid_before')} /></div>
      </div>
      <p className="small muted mb8">“Pagos ya hechos” son los que hiciste antes de registrarlo aquí.</p>
      {error && <p className="coral small mb8">{error}</p>}
      <button className="btn" onClick={save}>{loan ? 'Guardar' : 'Agregar préstamo'}</button>
      {loan && <button className="btn danger mt8" onClick={remove}>Borrar préstamo</button>}
    </Modal>
  )
}

function LoanPayments({ loan, version, reload }) {
  const [payments, setPayments] = useState([])
  useEffect(() => {
    api(`/api/loans/${loan.id}/payments`).then(setPayments).catch(() => {})
  }, [loan.id, version])

  const remove = async (p) => {
    const extra = p.transaction_id ? ' y su gasto ligado' : ''
    if (!confirm(`¿Borrar el pago de ${fmt(p.amount)}${extra}? El saldo regresa.`)) return
    await api(`/api/loans/payments/${p.id}`, { method: 'DELETE' })
    reload()
  }

  return (
    <div className="sub-list">
      <h4>Pagos</h4>
      {payments.length === 0 && <p className="small muted">Sin pagos registrados en Lana.</p>}
      {payments.map((p) => (
        <div key={p.id} className="mini-row">
          <div className="grow">
            {shortDate(p.date)}{p.is_extra ? ' · abono a capital' : ''}{p.transaction_id ? ' · 🧾' : ''}
            <span className="muted small"> {p.note}</span>
          </div>
          <span className="num">{fmt(p.amount)}</span>
          <button className="x" onClick={() => remove(p)} aria-label="Borrar pago">×</button>
        </div>
      ))}
    </div>
  )
}

function LoanTile({ loan, version, setModal, reload }) {
  const [open, setOpen] = useState(false)
  const total = loan.payments_made + loan.payments_remaining
  const freq = loan.frequency === 'monthly' ? 'mensual' : 'quincenal'

  return (
    <div className="card credit-card" style={{ '--card-color': 'var(--amber)' }}>
      <div className="flex between">
        <div>
          <div style={{ fontWeight: 700 }}>{loan.name}</div>
          <div className="small muted">{[loan.institution, LOAN_KINDS[loan.kind]].filter(Boolean).join(' · ')}</div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <div className="num" style={{ fontWeight: 700 }}>{fmt(loan.balance)}</div>
          <div className="small muted num">{loan.rate_annual}% anual</div>
        </div>
      </div>
      <div className="mt8"><Bar value={loan.payments_made} max={total || 1} color="" /></div>
      <div className="flex between small muted" style={{ marginTop: 6 }}>
        <span>Van {loan.payments_made} de {total} pagos</span>
        <span>faltan {loan.payments_remaining}</span>
      </div>
      <div className="mt8">
        <div className="kv"><span>Próximo pago</span>
          <span className="num">{shortDate(loan.next_due)} · {fmt0(loan.payment_amount)} {freq}</span></div>
        <div className="kv"><span>Liquidación estimada</span><span>{monthYear(loan.payoff_date)}</span></div>
      </div>
      <div className="flex gap8 mt14">
        <button className="btn small" onClick={() => setModal({
          type: 'pay', target: { kind: 'loan', ...loan }, presets: [{ label: 'Mensualidad', amount: loan.payment_amount }],
        })}>Pagar</button>
        <button className="btn ghost small" onClick={() => setModal({ type: 'loan', loan })}>Editar</button>
        <button className="btn ghost small" onClick={() => setOpen(!open)}>{open ? 'Ocultar' : 'Pagos'}</button>
      </div>
      {open && <LoanPayments loan={loan} version={version} reload={reload} />}
    </div>
  )
}

export default function Prestamos({ loans, version, setModal, reload }) {
  return (
    <>
      {loans.length === 0 && (
        <div className="empty card">
          <div className="big">🏦</div>
          Registra tus préstamos (auto, nómina, personal…) para ver cuántos pagos faltan y cuándo terminas.
        </div>
      )}
      {loans.map((l) => <LoanTile key={l.id} loan={l} version={version} setModal={setModal} reload={reload} />)}
      <button className="btn ghost" onClick={() => setModal({ type: 'loan', loan: null })}>+ Agregar préstamo</button>
    </>
  )
}
