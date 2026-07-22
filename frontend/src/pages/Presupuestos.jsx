import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { fmt0 } from '../format'
import { Bar, MonthPicker } from '../components/ui'

export default function Presupuestos({ month, setMonth, categories, refreshKey }) {
  const [budgets, setBudgets] = useState(null) // {category_id: {id, amount}}
  const [spent, setSpent] = useState({}) // {category_id: monto}
  const [edits, setEdits] = useState({}) // {category_id: string}

  const load = useCallback(async () => {
    const [bs, dash] = await Promise.all([
      api(`/api/budgets?month=${month}`),
      api(`/api/dashboard?month=${month}`),
    ])
    const bmap = {}
    for (const b of bs) bmap[b.category_id] = b
    const smap = {}
    for (const c of dash.by_category) if (c.category_id) smap[c.category_id] = c.spent
    setBudgets(bmap)
    setSpent(smap)
    setEdits({})
  }, [month])

  useEffect(() => {
    load().catch(() => {})
  }, [load, refreshKey])

  const save = async (categoryId) => {
    const raw = edits[categoryId]
    if (raw === undefined) return
    const amount = parseFloat(raw) || 0
    if (amount > 0) {
      await api('/api/budgets', { method: 'PUT', body: { category_id: categoryId, month, amount } })
    } else if (budgets[categoryId]) {
      await api(`/api/budgets/${budgets[categoryId].id}`, { method: 'DELETE' })
    }
    load()
  }

  const copyPrevious = async () => {
    const r = await api(`/api/budgets/copy-previous?month=${month}`, { method: 'POST' })
    if (r.copied === 0) alert('No había presupuestos nuevos que copiar del mes anterior.')
    load()
  }

  if (!budgets) return <span className="spin" />

  const expenseCats = categories.filter((c) => c.kind === 'expense')
  const totalBudget = Object.values(budgets).reduce((s, b) => s + b.amount, 0)
  const totalSpent = Object.entries(spent)
    .filter(([id]) => budgets[id])
    .reduce((s, [, v]) => s + v, 0)

  return (
    <>
      <MonthPicker month={month} onChange={setMonth} />

      <div className="card">
        <div className="flex between">
          <div className="card-title" style={{ margin: 0 }}>Presupuesto del mes</div>
          <span className="num small" style={{ fontWeight: 700 }}>
            {fmt0(totalSpent)} <span className="muted">/ {fmt0(totalBudget)}</span>
          </span>
        </div>
        <div className="mt8">
          <Bar value={totalSpent} max={totalBudget} />
        </div>
        {totalBudget === 0 && (
          <button className="btn ghost small mt14" onClick={copyPrevious}>
            Copiar presupuestos del mes anterior
          </button>
        )}
      </div>

      <div className="card">
        {expenseCats.map((c) => {
          const b = budgets[c.id]
          const s = spent[c.id] || 0
          const value = edits[c.id] !== undefined ? edits[c.id] : b ? String(b.amount) : ''
          const over = b && s > b.amount
          return (
            <div key={c.id} style={{ padding: '10px 0', borderBottom: '1px solid var(--line)' }}>
              <div className="flex between mb8">
                <span style={{ fontWeight: 600, fontSize: 14 }}>{c.icon} {c.name}</span>
                <span className={`small num ${over ? 'coral' : 'muted'}`}>
                  {fmt0(s)}{b ? ` / ${fmt0(b.amount)}` : ''}
                </span>
              </div>
              <div className="flex gap8">
                <input
                  className="input num"
                  style={{ maxWidth: 130, padding: '7px 11px' }}
                  type="text"
                  inputMode="decimal"
                  placeholder="Sin límite"
                  value={value}
                  onChange={(e) => setEdits({ ...edits, [c.id]: e.target.value.replace(/[^0-9.]/g, '') })}
                  onBlur={() => save(c.id)}
                />
                <div style={{ flex: 1 }}>{b && <Bar value={s} max={b.amount} />}</div>
              </div>
            </div>
          )
        })}
      </div>
      <p className="small muted center">El presupuesto se guarda al salir del campo.</p>
    </>
  )
}
