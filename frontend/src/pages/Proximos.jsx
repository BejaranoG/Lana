import { fmt, fmt0, monthName, relDays } from '../format'

const WD = ['dom', 'lun', 'mar', 'mié', 'jue', 'vie', 'sáb']

const pending = (i) => Math.max(0, i.amount - i.paid)

function detail(i) {
  if (i.kind === 'loan') return 'Mensualidad del préstamo'
  if (i.estimated) return i.amount > 0 ? `Estimado: mensualidades MSI ${fmt0(i.msi_amount)}` : 'Captura tu estado de cuenta'
  const paid = i.paid > 0 ? ` · pagado ${fmt0(i.paid)}` : ''
  return `Sin intereses ${fmt0(i.no_interest_payment)} · mín. ${fmt0(i.min_payment)}${paid}`
}

export function payPresets(i) {
  if (i.kind === 'loan') return [{ label: 'Mensualidad', amount: i.amount }]
  const out = [{ label: i.estimated ? 'MSI' : 'Lo que falta', amount: pending(i) }]
  if (!i.estimated && i.min_payment > i.paid) out.push({ label: 'Mínimo', amount: +(i.min_payment - i.paid).toFixed(2) })
  return out.filter((p) => p.amount > 0)
}

export function UpcomingRow({ item, onPay }) {
  const [y, m, d] = item.date.split('-').map(Number)
  const badge = { vencido: 'coral', pronto: 'amber' }[item.status]
  return (
    <div className="tx-row" onClick={onPay} style={{ cursor: onPay ? 'pointer' : 'default' }}>
      <div className="up-date">
        <b>{d}</b>
        <span>{WD[new Date(y, m - 1, d).getDay()]}</span>
      </div>
      <div className="tx-main">
        <div className="name">
          <span className="dot" style={{ background: item.color, display: 'inline-block', marginRight: 6 }} />
          {item.name}
        </div>
        <div className="sub">{detail(item)}</div>
      </div>
      <div style={{ textAlign: 'right' }}>
        <div className="tx-amount num">{item.amount > 0 ? fmt(pending(item)) : '—'}</div>
        {badge ? <span className={`badge ${badge}`}>{relDays(item.days_left)}</span>
          : <span className="small muted">{relDays(item.days_left)}</span>}
      </div>
    </div>
  )
}

export default function Proximos({ upcoming, setModal }) {
  const { items, month_total, month_pending, today } = upcoming
  const overdue = items.filter((i) => i.status === 'vencido')

  return (
    <>
      <div className="card hero" style={{ padding: '18px 16px' }}>
        <div className="label">Comprometido en {monthName(today)}</div>
        <div className="amount num" style={{ fontSize: 34, marginBottom: 6, color: 'var(--amber)' }}>{fmt(month_total)}</div>
        <div className="hero-row">
          <span className="pill expense num">falta {fmt0(month_pending)}</span>
          {overdue.length > 0 && <span className="pill expense">⚠ {overdue.length} vencido{overdue.length > 1 ? 's' : ''}</span>}
        </div>
      </div>

      <div className="card">
        <div className="card-title">Próximos 45 días</div>
        {items.length === 0 && (
          <div className="empty">
            <div className="big">🌤</div>
            Nada pendiente. Agrega tarjetas o préstamos para ver aquí sus fechas.
          </div>
        )}
        {items.map((i) => (
          <UpcomingRow key={`${i.kind}-${i.id}-${i.date}`} item={i}
            onPay={() => setModal({ type: 'pay', target: { kind: i.kind, id: i.id, name: i.name }, presets: payPresets(i) })} />
        ))}
      </div>
      <p className="small muted center mb8">Toca un pago para registrarlo.</p>
    </>
  )
}
