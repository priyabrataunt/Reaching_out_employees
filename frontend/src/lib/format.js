const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']

export function fmtDate(iso) {
  if (!iso) return ''
  const [, m, d] = iso.slice(0, 10).split('-').map(Number)
  return `${MONTHS[m - 1]} ${d}`
}

export function dueLabel(isoDate, today = new Date()) {
  const [y, m, d] = isoDate.slice(0, 10).split('-').map(Number)
  const due = new Date(y, m - 1, d)
  const base = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  const days = Math.round((due - base) / 86400000)
  if (days === 0) return 'due today'
  if (days < 0) return `overdue ${-days}d`
  return `in ${days}d`
}
