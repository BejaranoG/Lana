const money = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })
const money0 = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN', maximumFractionDigits: 0 })

export const fmt = (n) => money.format(n ?? 0)
export const fmt0 = (n) => money0.format(n ?? 0)

export const currentMonth = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

export const shiftMonth = (month, delta) => {
  const [y, m] = month.split('-').map(Number)
  const idx = y * 12 + (m - 1) + delta
  return `${Math.floor(idx / 12)}-${String((idx % 12) + 1).padStart(2, '0')}`
}

const MONTHS = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
const MONTHS_SHORT = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']

export const monthLabel = (month) => {
  const [y, m] = month.split('-').map(Number)
  return `${MONTHS[m - 1]} ${y}`
}
export const monthShort = (month) => MONTHS_SHORT[Number(month.split('-')[1]) - 1]

export const todayISO = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export const dateLabel = (iso) => {
  const [y, m, d] = iso.split('-').map(Number)
  const date = new Date(y, m - 1, d)
  const today = todayISO()
  if (iso === today) return 'hoy'
  const yest = new Date(); yest.setDate(yest.getDate() - 1)
  const yestISO = `${yest.getFullYear()}-${String(yest.getMonth() + 1).padStart(2, '0')}-${String(yest.getDate()).padStart(2, '0')}`
  if (iso === yestISO) return 'ayer'
  return date.toLocaleDateString('es-MX', { weekday: 'short', day: 'numeric', month: 'short' })
}

// meses -> "2 años 3 meses" o fecha estimada
export const monthsLabel = (n) => {
  if (n < 12) return `${n} ${n === 1 ? 'mes' : 'meses'}`
  const y = Math.floor(n / 12), m = n % 12
  return m ? `${y}a ${m}m` : `${y} ${y === 1 ? 'año' : 'años'}`
}
export const payoffDate = (n) => {
  const d = new Date()
  d.setMonth(d.getMonth() + n)
  return `${MONTHS_SHORT[d.getMonth()]} ${d.getFullYear()}`
}
