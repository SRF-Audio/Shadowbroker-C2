import { readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import sharp from 'sharp';
import { describe, expect, it } from 'vitest';

const brandDir = path.resolve(__dirname, '../../public/brand-fork');
const sizes = [16, 32, 48, 64, 96, 128, 256, 512];

describe('fork emblem', () => {
  it('ships exactly the declared webp sizes', () => {
    expect(readdirSync(brandDir).sort()).toEqual(sizes.map((n) => `emblem-${n}.webp`).sort());
  });

  it.each(sizes)('emblem-%i.webp is a square transparent webp of that size', async (n) => {
    const meta = await sharp(path.join(brandDir, `emblem-${n}.webp`)).metadata();
    expect(meta.format).toBe('webp');
    expect(meta.width).toBe(n);
    expect(meta.height).toBe(n);
    expect(meta.hasAlpha).toBe(true);
  });

  it('is what the header renders', () => {
    const page = readFileSync(path.resolve(__dirname, '../app/page.tsx'), 'utf8');
    expect(page).toContain('/brand-fork/emblem-64.webp');
    expect(page).not.toContain('/brand/sb-mark-72.webp');
  });
});
