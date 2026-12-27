import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';

import AircraftTypeLabel from '@/components/AircraftTypeLabel';

describe('AircraftTypeLabel', () => {
  it('links the type to the article the backend sent', () => {
    render(
      <AircraftTypeLabel
        label="BOEING 737-800"
        articleUrl="https://en.wikipedia.org/wiki/Boeing_737_Next_Generation"
      />,
    );
    const link = screen.getByRole('link', { name: 'BOEING 737-800' });
    expect(link.getAttribute('href')).toBe('https://en.wikipedia.org/wiki/Boeing_737_Next_Generation');
  });

  it('shows plain text when the backend sent no article', () => {
    render(<AircraftTypeLabel label="CESSNA 172" articleUrl="" />);
    expect(screen.getByText('CESSNA 172')).toBeTruthy();
    expect(screen.queryByRole('link')).toBeNull();
  });
});
