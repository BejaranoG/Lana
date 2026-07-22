import { fmt0, monthLabel, monthShort, shiftMonth } from '../format'

export function Modal({ title, onClose, children }) {
  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="sheet">
        <div className="sheet-head">
          <h3>{title}</h3>
          <button className="sheet-close" onClick={onClose} aria-label="Cerrar">×</button>
        </div>
        {children}
      </div>
    </div>
  )
}

export function MonthPicker({ month, onChange }) {
  return (
    <div className="monthpicker">
      <button onClick={() => onChange(shiftMonth(month, -1))}>‹</button>
      <span className="label">{monthLabel(month)}</span>
      <button onClick={() => onChange(shiftMonth(month, 1))}>›</button>
    </div>
  )
}

export function Bar({ value, max, color }) {
  const pct = max > 0 ? Math.min(100, (value / max) * 100) : 0
  const cls = color || (pct >= 100 ? 'over' : pct >= 80 ? 'warn' : '')
  return (
    <div className="bar">
      <span className={cls} style={{ width: `${pct}%` }} />
    </div>
  )
}

/* Dona por categoría con SVG puro */
export function Donut({ data, size = 150 }) {
  const total = data.reduce((s, d) => s + d.value, 0)
  if (!total) return null
  const r = 60
  const C = 2 * Math.PI * r
  let acc = 0
  return (
    <svg width={size} height={size} viewBox="0 0 150 150" style={{ flex: 'none' }}>
      <circle cx="75" cy="75" r={r} fill="none" stroke="var(--surface-2)" strokeWidth="16" />
      {data.map((d, i) => {
        const frac = d.value / total
        const dash = frac * C
        const el = (
          <circle
            key={i}
            cx="75" cy="75" r={r} fill="none"
            stroke={d.color} strokeWidth="16" strokeLinecap="butt"
            strokeDasharray={`${dash} ${C - dash}`}
            strokeDashoffset={-acc * C + C / 4}
          />
        )
        acc += frac
        return el
      })}
      <text x="75" y="70" textAnchor="middle" fill="var(--muted)" fontSize="10" fontFamily="var(--font-body)">gastado</text>
      <text x="75" y="88" textAnchor="middle" fill="var(--text)" fontSize="15" fontWeight="700" fontFamily="var(--font-body)" className="num">
        {fmt0(total)}
      </text>
    </svg>
  )
}

/* Barras de tendencia ingresos vs gastos de 6 meses */
export function TrendBars({ trend }) {
  const max = Math.max(1, ...trend.flatMap((t) => [t.income, t.expense]))
  const W = 420, H = 130, bottom = 22
  const slot = W / trend.length
  const bw = 13
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 'auto' }}>
      {trend.map((t, i) => {
        const x = i * slot + slot / 2
        const hi = ((H - bottom - 8) * t.income) / max
        const he = ((H - bottom - 8) * t.expense) / max
        return (
          <g key={t.month}>
            <rect x={x - bw - 2} y={H - bottom - hi} width={bw} height={Math.max(2, hi)} rx="4" fill="var(--mint)" opacity="0.9" />
            <rect x={x + 2} y={H - bottom - he} width={bw} height={Math.max(2, he)} rx="4" fill="var(--coral)" opacity="0.9" />
            <text x={x} y={H - 6} textAnchor="middle" fill="var(--muted)" fontSize="11" fontFamily="var(--font-body)">
              {monthShort(t.month)}
            </text>
          </g>
        )
      })}
    </svg>
  )
}
