import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, renderHook, screen } from '@testing-library/react';
import { useLayerSyncNotice } from '@/hooks/useLayerSyncNotice';
import { LayerSyncNotice } from '@/components/LayerSyncNotice';

afterEach(cleanup);

describe('useLayerSyncNotice', () => {
  it('stays hidden when the refusal comes from the page load sync', () => {
    const { result } = renderHook(() => useLayerSyncNotice());
    act(() => { result.current.reportStatus(403, false); });
    expect(result.current.visible).toBe(false);
  });

  it('shows after a refused switch the visitor flipped', () => {
    const { result } = renderHook(() => useLayerSyncNotice());
    act(() => { result.current.reportStatus(403, true); });
    expect(result.current.visible).toBe(true);
  });

  it('does not come back for the next refused switch after it was dismissed', () => {
    const { result } = renderHook(() => useLayerSyncNotice());
    act(() => { result.current.reportStatus(403, true); });
    act(() => result.current.dismiss());
    act(() => { result.current.reportStatus(403, true); });
    act(() => { result.current.reportStatus(403, true); });
    expect(result.current.visible).toBe(false);
  });

  it('stays single while several switches are refused', () => {
    const { result } = renderHook(() => useLayerSyncNotice());
    act(() => { result.current.reportStatus(403, true); });
    act(() => { result.current.reportStatus(403, true); });
    expect(result.current.visible).toBe(true);
  });

  it('hides once the server accepts a change and announces again after a later refusal', () => {
    const { result } = renderHook(() => useLayerSyncNotice());
    act(() => { result.current.reportStatus(403, true); });
    act(() => { result.current.reportStatus(200, true); });
    expect(result.current.visible).toBe(false);
    act(() => { result.current.reportStatus(403, true); });
    expect(result.current.visible).toBe(true);
  });
});

describe('useLayerSyncNotice outcomes', () => {
  it('treats 401 and 403 as refused, other errors as failed, 2xx as accepted', () => {
    const { result } = renderHook(() => useLayerSyncNotice());
    let outcomes: string[] = [];
    act(() => {
      outcomes = [401, 403, 500, 429, 200, 204].map((status) => result.current.reportStatus(status, false));
    });
    expect(outcomes).toEqual(['refused', 'refused', 'failed', 'failed', 'accepted', 'accepted']);
  });

  it('keeps the notice up through a failed request that is not a refusal', () => {
    const { result } = renderHook(() => useLayerSyncNotice());
    act(() => { result.current.reportStatus(403, true); });
    act(() => { result.current.reportStatus(500, true); });
    expect(result.current.visible).toBe(true);
  });
});

describe('LayerSyncNotice', () => {
  it('renders nothing while hidden', () => {
    const { container } = render(
      <LayerSyncNotice visible={false} onOpenSettings={() => {}} onDismiss={() => {}} />,
    );
    expect(container.innerHTML).toBe('');
  });

  it('says the server refused the change and points at the admin key', () => {
    render(<LayerSyncNotice visible onOpenSettings={() => {}} onDismiss={() => {}} />);
    const text = screen.getByRole('status').textContent ?? '';
    expect(text).toContain('The server did not accept this layer change');
    expect(text).toContain('admin key');
  });

  it('opens Settings and dismisses from its buttons', () => {
    const onOpenSettings = vi.fn();
    const onDismiss = vi.fn();
    render(<LayerSyncNotice visible onOpenSettings={onOpenSettings} onDismiss={onDismiss} />);
    fireEvent.click(screen.getByRole('button', { name: 'Open Settings' }));
    fireEvent.click(screen.getByRole('button', { name: 'Dismiss' }));
    expect(onOpenSettings).toHaveBeenCalledTimes(1);
    expect(onDismiss).toHaveBeenCalledTimes(1);
  });
});
