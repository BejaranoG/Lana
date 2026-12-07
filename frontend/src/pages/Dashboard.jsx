import { useEffect, useState } from 'react'
import { api } from '../api'
import { dateLabel, fmt, fmt0, monthName } from '../format'
import { Bar, Donut, MonthPicker, TrendBars } from '../components/ui'
import { UpcomingRow } from './Proximos'

export default function Dashboard({ month, setMonth, refreshKey, onEditTx, onOpenUpcoming }) {
  const [data, setData] = useState(null)
  const [upcoming, setUpcoming] = useState(null)

  useEffect(() => {
    api(`/api/dashboard?month=${month}`).then(setData).catch(() => {})
  }, [month, refreshKey])

  useEffect(() => {
    api('/api/upcoming?days=45').then(setUpcoming).catch(() => {})
  }, [refreshKey])

  if (!data) return <span className="spin" />

  const overBudget = data.by_category.filter((c) => c.budget && c.spent > c.budget)
  const donutData = data.by_category.slice(0, 6).map((c) => ({ value: c.spent, color: c.color }))

  return (
    <>
      <MonthPicker month={month} onChange={setMonth} />

      <div className="card hero">
        <div className="label">Te queda este mes</div>
        <div className={`amount num ${data.balance >= 0 ? 'pos' : 'neg'}`}>{fmt(data.balance)}</div>
        <div className="hero-row">
          <span className="pill income num">↑ {fmt0(data.income)}</span>
          <span className="pill expense num">↓ {fmt0(data.expense)}</span>
        </div>
      </div>

      {upcoming && (upcoming.items.length > 0 || upcoming.month_total > 0) && (
        <div className="card" onClick={onOpenUpcoming} style={{ cursor: 'pointer' }}>
          <div className="flex between">
            <div className="card-title">Próximos pagos</div>
            <span className="small mint">ver todo ›</span>
          </div>
          {upcoming.items.slice(0, 3).map((i) => <UpcomingRow key={`${i.kind}-${i.id}-${i.date}`} item={i} />)}
          <div className="flex between small" style={{ marginTop: 8 }}>
            <span className="muted">Comprometido en {monthName(upcoming.today)}</span>
            <span className="num">
              <b className="amber">{fmt0(upcoming.month_total)}</b>
              <span className="muted"> · falta {fmt0(upcoming.month_pending)}</span>
            </span>
          </div>
        </div>
      )}

      {overBudget.length > 0 && (
        <div className="card">
          <div className="card-title amber">⚠ Presupuestos rebasados</div>
          {overBudget.map((c) => (
            <div key={c.name} className="flex between small" style={{ padding: '4px 0' }}>
              <span>{c.icon} {c.name}</span>
              <span className="coral num">{fmt0(c.spent)} / {fmt0(c.budget)}</span>
            </div>
          ))}
        </div>
      )}

      {data.by_category.length > 0 && (
        <div className="card">
          <div className="card-title">Gasto por categoría</div>
          <div className="flex gap8" style={{ alignItems: 'center' }}>
            <Donut data={donutData} />
            <div className="legend" style={{ flex: 1 }}>
              {data.by_category.slice(0, 5).map((c) => (
                <div key={c.name} className="legend-row">
                  <span className="dot" style={{ background: c.color }} />
                  <span style={{ flex: 1 }} className="muted">{c.name}</span>
                  <span className="num" style={{ fontWeight: 600 }}>{fmt0(c.spent)}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <div className="card-title">Últimos 6 meses</div>
        <TrendBars trend={data.trend} />
        <div className="flex gap8 small muted" style={{ justifyContent: 'center', marginTop: 4 }}>
          <span className="flex gap8"><span className="dot" style={{ background: 'var(--mint)' }} /> ingresos</span>
          <span className="flex gap8"><span className="dot" style={{ background: 'var(--coral)' }} /> gastos</span>
        </div>
      </div>

      {(data.total_debt > 0 || data.total_targets > 0) && (
        <div className="row2">
          {data.total_debt > 0 && (
            <div className="card" style={{ marginBottom: 12 }}>
              <div className="card-title">Deuda total</div>
              <div className="display num" style={{ fontSize: 21, color: 'var(--coral)' }}>{fmt0(data.total_debt)}</div>
            </div>
          )}
          {data.total_targets > 0 && (
            <div className="card" style={{ marginBottom: 12 }}>
              <div className="card-title">Ahorrado</div>
              <div className="display num" style={{ fontSize: 21, color: 'var(--mint)' }}>{fmt0(data.total_saved)}</div>
              <Bar value={data.total_saved} max={data.total_targets} color="" />
            </div>
          )}
        </div>
      )}

      <div className="card">
        <div className="card-title">Movimientos recientes</div>
        {data.recent.length === 0 && (
          <div className="empty">
            <div className="big">🌵</div>
            Todavía no hay movimientos.<br />Dale al botón <b className="mint">+</b> para registrar el primero.
          </div>
        )}
        {data.recent.map((t) => (
          <div key={t.id} className="tx-row" onClick={() => onEditTx(t)} style={{ cursor: 'pointer' }}>
            <div className="tx-icon">{t.category?.icon || (t.kind === 'income' ? '💰' : '💸')}</div>
            <div className="tx-main">
              <div className="name">{t.note || t.category?.name || (t.kind === 'income' ? 'Ingreso' : 'Gasto')}</div>
              <div className="sub">{t.category?.name ? `${t.category.name} · ` : ''}{dateLabel(t.date)}</div>
            </div>
            <div className={`tx-amount num ${t.kind}`}>
              {t.kind === 'income' ? '+' : '−'}{fmt(t.amount)}
            </div>
          </div>
        ))}
      </div>
    </>
  )
}
