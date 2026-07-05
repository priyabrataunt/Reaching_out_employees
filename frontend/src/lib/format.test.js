import { describe, expect, it } from 'vitest'
import { dueLabel, fmtDate } from './format'

describe('format', () => {
  it('formats ISO dates short', () => {
    expect(fmtDate('2026-07-04')).toBe('Jul 4')
  })
  it('labels due today / overdue / upcoming', () => {
    const today = new Date(2026, 6, 4)
    expect(dueLabel('2026-07-04', today)).toBe('due today')
    expect(dueLabel('2026-07-01', today)).toBe('overdue 3d')
    expect(dueLabel('2026-07-07', today)).toBe('in 3d')
  })
})
