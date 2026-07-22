import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { dateLabel, fmt } from '../format'
import { MonthPicker } from '../components/ui'

export default function Movimientos({ month, setMonth, refreshKey, onEditTx }) {
  const [txs, setTxs] = useState(null)
  const [filter, setFilter] = useState('all') // all | expense | income

  useEffect(() => {
    const q = filter === 'all' ? '' : `&kind=${filter}`
    api(`/api/transactions?month=${month}${q}`).then(setTxs).catch(() => {})
  }, [month, filter, refreshKey])

  const groups = useMemo(() => {
    if (!txs) return []
    const map = new Map()
    for (const t of txs) {
      if (!map.has(t.date)) map.set(t.date, [])
      map.get(t.date).push(t)
    }
    return [...map.entries()]
  }, [txs])

  const total = useMemo(() => {
    if (!txs) return 0
    return txs.reduce((s, t) => s + (t.kind === 'income' ? t.amount : -t.amount), 0)
  }, [txs])

  return (
    <>
      <MonthPicker month={month} onChange={setMonth} />

      <div className="seg" style={{ marginBottom: 14 }}>
        {[['all', 'Todo'], ['expense', 'Gastos'], ['income', 'Ingresos']].map(([k, label]) => (
          <button key={k} className={filter === k ? 'active plain' : ''} onClick={() => setFilter(k)}>
            {label}
          </button>
        ))}
      </div>

      {!txs && <span className="spin" />}

      {txs && txs.length === 0 && (
        <div className="empty card">
          <div className="big">🍃</div>
          Nada por aquí este mes.
        </div>
      )}

      {txs && txs.length > 0 && (
        <div className="card">
          <div className="flex between small muted mb8">
            <span>{txs.length} movimiento{txs.length !== 1 ? 's' : ''}</span>
            <span className="num" style={{ fontWeight: 700, color: total >= 0 ? 'var(--mint)' : 'var(--coral)' }}>
              {total >= 0 ? '+' : ''}{fmt(total)}
            </span>
          </div>
          {groups.map(([date, items]) => (
            <div key={date}>
              <div className="date-head">{dateLabel(date)}</div>
              {items.map((t) => (
                <div key={t.id} className="tx-row" onClick={() => onEditTx(t)} style={{ cursor: 'pointer' }}>
                  <div className="tx-icon">{t.category?.icon || (t.kind === 'income' ? '💰' : '💸')}</div>
                  <div className="tx-main">
                    <div className="name">{t.note || t.category?.name || (t.kind === 'income' ? 'Ingreso' : 'Gasto')}</div>
                    <div className="sub">{t.category?.name || 'Sin categoría'}</div>
                  </div>
                  <div className={`tx-amount num ${t.kind}`}>
                    {t.kind === 'income' ? '+' : '−'}{fmt(t.amount)}
                  </div>
                </div>
              ))}
            </div>
          ))}
        </div>
      )}
    </>
  )
}
