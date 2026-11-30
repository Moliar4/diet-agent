/**
 * 后端时间字段是 UTC 的 naive datetime（如 2026-11-14T13:01:03），
 * isoformat 不带时区标记。直接 new Date() 会被当成本地时间，导致显示偏差 8 小时。
 * 这里统一按 UTC 解析后再转成浏览器本地时间。
 */

const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

const pad = (n) => String(n).padStart(2, '0')

const startOfDay = (date) =>
  new Date(date.getFullYear(), date.getMonth(), date.getDate())

export function parseServerDate(value) {
  if (!value) return null
  if (value instanceof Date) return new Date(value.getTime())

  const text = String(value).trim()
  const naive = text.match(
    /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)$/
  )
  const date = new Date(naive ? `${naive[1]}T${naive[2]}Z` : text)
  return Number.isNaN(date.getTime()) ? null : date
}

export function formatDateTime(value) {
  const date = parseServerDate(value)
  if (!date) return '—'
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function fullDateTime(value) {
  const date = parseServerDate(value)
  if (!date) return '生成时间未知'
  return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日 ${WEEKDAYS[date.getDay()]} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function relativeTime(value) {
  const date = parseServerDate(value)
  if (!date) return '时间未知'

  const now = new Date()
  const time = `${pad(date.getHours())}:${pad(date.getMinutes())}`
  const days = Math.round(
    (startOfDay(now) - startOfDay(date)) / 86400000
  )

  if (days === 0) return `今天 ${time}`
  if (days === 1) return `昨天 ${time}`
  if (days > 1 && days < 7) return `${days} 天前`
  if (date.getFullYear() === now.getFullYear()) {
    return `${date.getMonth() + 1}月${date.getDate()}日 ${time}`
  }
  return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`
}

export function dateBadge(value) {
  const date = parseServerDate(value)
  if (!date) return { day: '--', month: '未知', weekday: '', time: '--:--' }
  return {
    day: pad(date.getDate()),
    month: `${date.getMonth() + 1}月`,
    weekday: WEEKDAYS[date.getDay()],
    time: `${pad(date.getHours())}:${pad(date.getMinutes())}`
  }
}

export function isToday(value) {
  const date = parseServerDate(value)
  if (!date) return false
  return startOfDay(date).getTime() === startOfDay(new Date()).getTime()
}
