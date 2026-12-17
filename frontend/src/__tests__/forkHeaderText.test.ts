import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import en from '../i18n/translations/en.json';
import fa from '../i18n/translations/fa.json';
import fr from '../i18n/translations/fr.json';
import zh from '../i18n/translations/zh-CN.json';

describe('fork header text', () => {
  it.each([
    ['en', en],
    ['fr', fr],
    ['fa', fa],
    ['zh-CN', zh],
  ])('%s subtitle is AIR CONTROL OSINT FORK', (_name, messages) => {
    expect(messages.brand.subtitle).toBe('AIR CONTROL OSINT FORK');
  });

  it('renders the wordmark as text ending in C2', () => {
    const page = readFileSync(path.resolve(__dirname, '../app/page.tsx'), 'utf8');
    expect(page).toContain('aria-label="ShadowBroker C2"');
    expect(page).toContain('>BROKER C2</span>');
  });
});
