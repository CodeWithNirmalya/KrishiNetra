import { describe, expect, it } from 'vitest'

export function validateImageFile(file: Pick<File, 'type' | 'size'>) {
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) return 'type'
  if (file.size > 12 * 1024 * 1024) return 'size'
  return null
}

describe('validateImageFile', () => {
  it('accepts supported image types', () => {
    expect(validateImageFile({ type: 'image/jpeg', size: 1024 })).toBeNull()
  })
  it('rejects unsupported types and oversized files', () => {
    expect(validateImageFile({ type: 'text/plain', size: 1024 })).toBe('type')
    expect(validateImageFile({ type: 'image/png', size: 13 * 1024 * 1024 })).toBe('size')
  })
})
