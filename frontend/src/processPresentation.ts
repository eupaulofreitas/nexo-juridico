/** Presentation only: the API keeps the original public-source values. */
export function formatProcessCnj(value: string): string {
  if (!/^\d{20}$/.test(value)) return value
  return `${value.slice(0, 7)}-${value.slice(7, 9)}.${value.slice(9, 13)}.${value[13]}.${value.slice(14, 16)}.${value.slice(16)}`
}

export function formatProcessDate(value: string | null): string {
  if (!value) return 'Não informada'
  const iso = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?)?$/.exec(value)
  const br = /^(\d{2})\/(\d{2})\/(\d{4})(?: (\d{2}):(\d{2})(?::(\d{2}))?)?$/.exec(value)
  if (!iso && !br) return value
  const [, year, month, day, hour, minute, second] = iso
    ? iso : [br![0], br![3], br![2], br![1], br![4], br![5], br![6]]
  const date = new Date(Date.UTC(Number(year), Number(month) - 1, Number(day)))
  if (date.getUTCFullYear() !== Number(year) || date.getUTCMonth() + 1 !== Number(month) || date.getUTCDate() !== Number(day)) return value
  if (hour === undefined) return `${day}/${month}/${year}`
  if (Number(hour) > 23 || Number(minute) > 59 || Number(second || '0') > 59) return value
  const formatted = `${day}/${month}/${year}`
  return hour === '00' && minute === '00' && (!second || second === '00')
    ? formatted : `${formatted} ${hour}:${minute}`
}
