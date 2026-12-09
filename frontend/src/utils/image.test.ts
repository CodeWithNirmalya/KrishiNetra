import { describe, expect, it } from 'vitest';
import { MAX_SOURCE_IMAGE_BYTES, validateImageFile } from './image';

describe('validateImageFile', () => {
  it('accepts supported image types within the source upload limit', () => {
    expect(validateImageFile({ type: 'image/jpeg', size: 1024 })).toBeNull();
    expect(validateImageFile({ type: 'image/webp', size: MAX_SOURCE_IMAGE_BYTES })).toBeNull();
  });

  it('rejects unsupported types and files larger than 12 MB', () => {
    expect(validateImageFile({ type: 'text/plain', size: 1024 })).toBe('type');
    expect(validateImageFile({ type: 'image/png', size: MAX_SOURCE_IMAGE_BYTES + 1 })).toBe('size');
  });
});
