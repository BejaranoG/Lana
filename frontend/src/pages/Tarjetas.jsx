import { useEffect, useState } from 'react'
import { api } from '../api'
import { fmt, fmt0, monthYear, num, onlyNum, shortDate, todayISO } from '../format'
import { Bar, Modal } from '../components/ui'

const COLORS = ['#3DDC97', '#5EC8F2', '#FFC24B', '#FF7A6B', '#B08DF2', '#F26EB4', '#9AA8A1']

function CardForm({ card, onClose, onSaved }) {
  const [f, setF] = useState({
    name: card?.name || '', bank: card?.bank || '', last4: card?.last4 || '', color: card?.color || COLORS[0],
    credit_limit: card ? String(card.credit_limit) : '', balance: card ? String(card.balance) : '',
    rate_annual: card ? String(card.rate_annual) : '', cut_day: card ? String(card.cut_day) : '',
    pay_days_after_cut: card ? String(card.pay_days_after_cut) : '20',
  })
  const [error, setError] = useState('')
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const setNum = (k) => onlyNum((v) => setF({ ...f, [k]: v }))

  const save = async () => {
    const cut = parseInt(f.cut_day, 10)
    if (!f.name.trim()) return setError('Ponle nombre a la tarjeta')
    if (!(cut >= 1 && cut <= 31)) return setError('El día de corte va del 1 al 31')
    if (f.last4 && !/^\d{4}$/.test(f.last4)) return setError('Los últimos dígitos son 4 números')
    const body = {
      name: f.name.trim(), bank: f.bank.trim(), last4: f.last4, color: f.color,
      credit_limit: num(f.credit_limit), balance: num(f.balance), rate_annual: num(f.rate_annual),
      cut_day: cut, pay_days_after_cut: parseInt(f.pay_days_after_cut, 10) || 20, archived: card?.archived || false,
    }
    try {
      await api(card ? `/api/cards/${card.id}` : '/api/cards', { method: card ? 'PUT' : 'POST', body })
      onSaved()
    } catch (e) { setError(e.message) }
  }

  const remove = async () => {
    if (!confirm(`¿Borrar "${card.name}" con sus estados de cuenta, MSI y pagos?`)) return
    await api(`/api/cards/${card.id}`, { method: 'DELETE' })
    onSaved()
  }

  return (
    <Modal title={card ? 'Editar tarjeta' : 'Nueva tarjeta'} onClose={onClose}>
      <div className="row2">
        <div className="field"><label>Nombre</label>
          <input className="input" value={f.name} onChange={set('name')} placeholder="BBVA Azul" /></div>
        <div className="field"><label>Banco</label>
          <input className="input" value={f.bank} onChange={set('bank')} placeholder="BBVA" /></div>
      </div>
      <div className="row2">
        <div className="field"><label>Límite de crédito</label>
          <input className="input num" inputMode="decimal" value={f.credit_limit} onChange={setNum('credit_limit')} placeholder="$0" /></div>
        <div className="field"><label>Saldo actual</label>
          <input className="input num" inputMode="decimal" value={f.balance} onChange={setNum('balance')} placeholder="$0" /></div>
      </div>
      <div className="row2">
        <div className="field"><label>Día de corte</label>
          <input className="input num" inputMode="numeric" value={f.cut_day} onChange={setNum('cut_day')} placeholder="1-31" /></div>
        <div className="field"><label>Días para pagar tras el corte</label>
          <input className="input num" inputMode="numeric" value={f.pay_days_after_cut} onChange={setNum('pay_days_after_cut')} /></div>
      </div>
      <div className="row2">
        <div className="field"><label>Tasa anual (%)</label>
          <input className="input num" inputMode="decimal" value={f.rate_annual} onChange={setNum('rate_annual')} placeholder="p. ej. 45" /></div>
        <div className="field"><label>Últimos 4 (opcional)</label>
          <input className="input num" inputMode="numeric" maxLength={4} value={f.last4} onChange={setNum('last4')} /></div>
      </div>
      <div className="field"><label>Color</label>
        <div className="swatches">
          {COLORS.map((c) => (
            <button key={c} className={`swatch ${f.color === c ? 'active' : ''}`} style={{ background: c }}
              onClick={() => setF({ ...f, color: c })} aria-label={`Color ${c}`} />
          ))}
        </div>
      </div>
      <p className="small muted mb8">Si el corte es día 31, en meses más cortos cae el último día del mes.</p>
      {error && <p className="coral small mb8">{error}</p>}
      <button className="btn" onClick={save}>{card ? 'Guardar' : 'Agregar tarjeta'}</button>
      {card && <button className="btn danger mt8" onClick={remove}>Borrar tarjeta</button>}
    </Modal>
  )
}

// Corte más reciente según el día de corte (mismo ajuste de fin de mes que el backend)
function lastCutISO(cutDay) {
  const t = new Date()
  const clamp = (y, m) => new Date(y, m, Math.min(cutDay, new Date(y, m + 1, 0).getDate()))
  let d = clamp(t.getFullYear(), t.getMonth())
  if (d > t) d = clamp(t.getFullYear(), t.getMonth() - 1)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

function StatementForm({ card, statement, onClose, onSaved }) {
  const [f, setF] = useState({
    cut_date: statement?.cut_date || lastCutISO(card.cut_day),
    due_date: statement?.due_date || '',
    min_payment: statement ? String(statement.min_payment) : '',
    no_interest_payment: statement ? String(statement.no_interest_payment) : '',
  })
  const [error, setError] = useState('')
  const setNum = (k) => onlyNum((v) => setF({ ...f, [k]: v }))

  const save = async () => {
    try {
      await api(`/api/cards/${card.id}/statements`, {
        method: 'POST',
        body: { ...f, due_date: f.due_date || null, min_payment: num(f.min_payment), no_interest_payment: num(f.no_interest_payment) },
      })
      onSaved()
    } catch (e) { setError(e.message) }
  }

  const remove = async () => {
    if (!confirm('¿Borrar este estado de cuenta?')) return
    await api(`/api/cards/statements/${statement.id}`, { method: 'DELETE' })
    onSaved()
  }

  return (
    <Modal title={`Estado de cuenta · ${card.name}`} onClose={onClose}>
      <div className="row2">
        <div className="field"><label>Fecha de corte</label>
          <input className="input" type="date" value={f.cut_date} onChange={(e) => setF({ ...f, cut_date: e.target.value })} /></div>
        <div className="field"><label>Fecha límite de pago</label>
          <input className="input" type="date" value={f.due_date} onChange={(e) => setF({ ...f, due_date: e.target.value })} /></div>
      </div>
      <div className="row2">
        <div className="field"><label>Pago mínimo</label>
          <input className="input num" inputMode="decimal" value={f.min_payment} onChange={setNum('min_payment')} placeholder="$0" /></div>
        <div className="field"><label>Pago para no generar intereses</label>
          <input className="input num" inputMode="decimal" value={f.no_interest_payment} onChange={setNum('no_interest_payment')} placeholder="$0" /></div>
      </div>
      <p className="small muted mb8">
        Si dejas vacía la fecha límite se calcula: corte + {card.pay_days_after_cut} días. Un estado de cuenta por mes:
        si ya hay uno de ese mes, se reemplaza.
      </p>
      {error && <p className="coral small mb8">{error}</p>}
      <button className="btn" onClick={save}>Guardar estado de cuenta</button>
      {statement && <button className="btn danger mt8" onClick={remove}>Borrar</button>}
    </Modal>
  )
}

function MsiForm({ card, plan, onClose, onSaved }) {
  const [f, setF] = useState({
    description: plan?.description || '', total_amount: plan ? String(plan.total_amount) : '',
    months: plan ? String(plan.months) : '12', purchase_date: plan?.purchase_date || todayISO(),
  })
  const [error, setError] = useState('')
  const months = parseInt(f.months, 10) || 0
  const monthly = months ? num(f.total_amount) / months : 0

  const save = async () => {
    if (!f.description.trim()) return setError('¿Qué compraste?')
    if (num(f.total_amount) <= 0 || months < 1) return setError('Pon monto y número de meses')
    const body = { ...f, description: f.description.trim(), total_amount: num(f.total_amount), months }
    try {
      await api(plan ? `/api/cards/msi/${plan.id}` : `/api/cards/${card.id}/msi`, { method: plan ? 'PUT' : 'POST', body })
      onSaved()
    } catch (e) { setError(e.message) }
  }

  const remove = async () => {
    if (!confirm(`¿Borrar "${plan.description}"?`)) return
    await api(`/api/cards/msi/${plan.id}`, { method: 'DELETE' })
    onSaved()
  }

  return (
    <Modal title={plan ? 'Editar compra a MSI' : `Compra a MSI · ${card.name}`} onClose={onClose}>
      <div className="field"><label>Descripción</label>
        <input className="input" value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} placeholder="Laptop, refri…" /></div>
      <div className="row2">
        <div className="field"><label>Monto total</label>
          <input className="input num" inputMode="decimal" value={f.total_amount} onChange={onlyNum((v) => setF({ ...f, total_amount: v }))} placeholder="$0" /></div>
        <div className="field"><label>Meses</label>
          <div className="chips">
            {['3', '6', '9', '12', '18', '24'].map((m) => (
              <button key={m} className={`chip ${f.months === m ? 'active' : ''}`} onClick={() => setF({ ...f, months: m })}>{m}</button>
            ))}
          </div>
        </div>
      </div>
      <div className="field"><label>Fecha de compra</label>
        <input className="input" type="date" value={f.purchase_date} onChange={(e) => setF({ ...f, purchase_date: e.target.value })} /></div>
      {monthly > 0 && <p className="small mb8">Mensualidad: <b className="num mint">{fmt(monthly)}</b> durante {months} meses</p>}
      {error && <p className="coral small mb8">{error}</p>}
      <button className="btn" onClick={save}>{plan ? 'Guardar' : 'Agregar compra'}</button>
      {plan && <button className="btn danger mt8" onClick={remove}>Borrar compra</button>}
    </Modal>
  )
}

function CardDetail({ card, version, setModal, reload }) {
  const [statements, setStatements] = useState([])
  const [payments, setPayments] = useState([])

  useEffect(() => {
    api(`/api/cards/${card.id}/statements`).then(setStatements).catch(() => {})
    api(`/api/cards/${card.id}/payments`).then(setPayments).catch(() => {})
  }, [card.id, version])

  const removePayment = async (p) => {
    const extra = p.transaction_id ? ' y su gasto ligado' : ''
    if (!confirm(`¿Borrar el pago de ${fmt(p.amount)}${extra}? El saldo regresa.`)) return
    await api(`/api/cards/payments/${p.id}`, { method: 'DELETE' })
    reload()
  }

  return (
    <div className="sub-list">
      <h4>Meses sin intereses</h4>
      {card.msi.length === 0 && <p className="small muted">Sin compras a meses.</p>}
      {card.msi.map((m) => (
        <div key={m.id} className="mini-row" onClick={() => setModal({ type: 'msi', card, plan: m })} style={{ cursor: 'pointer' }}>
          <div className="grow">
            <div style={{ fontWeight: 600 }}>{m.description}</div>
            <div className="small muted">
              {fmt0(m.monthly)}/mes · van {m.charged} de {m.months}
              {m.remaining > 0 ? ` · termina ${monthYear(m.last_charge)}` : ' · ✓ terminada'}
            </div>
            <Bar value={m.charged} max={m.months} color="" />
          </div>
          <span className="num small">{fmt0(m.pending_amount)}</span>
        </div>
      ))}

      <h4>Estados de cuenta</h4>
      {statements.length === 0 && <p className="small muted">Captura el primero cuando te llegue.</p>}
      {statements.map((s) => (
        <div key={s.id} className="mini-row" onClick={() => setModal({ type: 'stmt', card, statement: s })} style={{ cursor: 'pointer' }}>
          <div className="grow">
            Corte {shortDate(s.cut_date)}
            <div className="small muted">paga antes del {shortDate(s.due_date)}</div>
          </div>
          <div className="num small" style={{ textAlign: 'right' }}>
            <div>{fmt0(s.no_interest_payment)}</div>
            <div className="muted">mín. {fmt0(s.min_payment)}</div>
          </div>
        </div>
      ))}

      <h4>Pagos</h4>
      {payments.length === 0 && <p className="small muted">Sin pagos registrados.</p>}
      {payments.map((p) => (
        <div key={p.id} className="mini-row">
          <div className="grow">{shortDate(p.date)}{p.transaction_id ? ' · 🧾' : ''} <span className="muted small">{p.note}</span></div>
          <span className="num">{fmt(p.amount)}</span>
          <button className="x" onClick={() => removePayment(p)} aria-label="Borrar pago">×</button>
        </div>
      ))}
    </div>
  )
}

function CardTile({ card, version, setModal, reload }) {
  const [open, setOpen] = useState(false)
  const st = card.last_statement
  const presets = st
    ? [{ label: 'Sin intereses', amount: st.no_interest_payment }, { label: 'Mínimo', amount: st.min_payment }].filter((p) => p.amount > 0)
    : []
  const usageColor = card.usage_pct >= 80 ? 'over' : card.usage_pct >= 30 ? 'warn' : ''

  return (
    <div className="card credit-card" style={{ '--card-color': card.color }}>
      <div className="flex between">
        <div>
          <div style={{ fontWeight: 700 }}>{card.name}</div>
          <div className="small muted">{card.bank}{card.last4 ? ` •••• ${card.last4}` : ''}</div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <div className="num" style={{ fontWeight: 700 }}>{fmt(card.balance)}</div>
          <div className="small muted num">de {fmt0(card.credit_limit)}</div>
        </div>
      </div>
      <div className="mt8"><Bar value={card.balance} max={card.credit_limit || 1} color={usageColor} /></div>
      <div className="flex between small muted" style={{ marginTop: 6 }}>
        <span>Disponible <b className="num mint">{fmt0(card.available)}</b></span>
        <span className="num">{card.usage_pct}% usado</span>
      </div>

      <div className="mt8">
        <div className="kv"><span>Próximo corte</span><span>{shortDate(card.next_cut)}</span></div>
        <div className="kv"><span>Fecha límite de pago</span><span>{shortDate(card.next_due)}</span></div>
        {st && <div className="kv"><span>Último estado ({shortDate(st.cut_date)})</span>
          <span className="num">{fmt0(st.no_interest_payment)} · mín. {fmt0(st.min_payment)}</span></div>}
        {card.msi_monthly > 0 && <div className="kv"><span>MSI activas</span>
          <span className="num">{fmt0(card.msi_monthly)}/mes · resta {fmt0(card.msi_pending)}</span></div>}
      </div>

      <div className="flex gap8 mt14" style={{ flexWrap: 'wrap' }}>
        <button className="btn small" onClick={() => setModal({ type: 'pay', target: { kind: 'card', ...card }, presets })}>Pagar</button>
        <button className="btn ghost small" onClick={() => setModal({ type: 'stmt', card })}>Estado de cuenta</button>
        <button className="btn ghost small" onClick={() => setModal({ type: 'msi', card })}>+ MSI</button>
        <button className="btn ghost small" onClick={() => setModal({ type: 'card', card })}>Editar</button>
        <button className="btn ghost small" onClick={() => setOpen(!open)}>{open ? 'Ocultar' : 'Detalle'}</button>
      </div>
      {open && <CardDetail card={card} version={version} setModal={setModal} reload={reload} />}
    </div>
  )
}

export default function Tarjetas({ cards, version, setModal, reload }) {
  return (
    <>
      {cards.length === 0 && (
        <div className="empty card">
          <div className="big">💳</div>
          Agrega tus tarjetas para ver cortes, fechas límite y meses sin intereses.
        </div>
      )}
      {cards.map((c) => <CardTile key={c.id} card={c} version={version} setModal={setModal} reload={reload} />)}
      <button className="btn ghost" onClick={() => setModal({ type: 'card', card: null })}>+ Agregar tarjeta</button>
    </>
  )
}

export { CardForm, MsiForm, StatementForm }
