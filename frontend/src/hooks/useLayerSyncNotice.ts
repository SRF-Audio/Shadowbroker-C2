import { useCallback, useRef, useState } from 'react';

export type LayerSyncOutcome = 'accepted' | 'refused' | 'failed';

export function useLayerSyncNotice() {
  const [visible, setVisible] = useState(false);
  const announced = useRef(false);

  const reportStatus = useCallback((status: number, userInitiated: boolean): LayerSyncOutcome => {
    if (status === 401 || status === 403) {
      if (userInitiated && !announced.current) {
        announced.current = true;
        setVisible(true);
      }
      return 'refused';
    }
    if (status < 200 || status >= 300) return 'failed';
    announced.current = false;
    setVisible(false);
    return 'accepted';
  }, []);

  const dismiss = useCallback(() => setVisible(false), []);

  return { visible, reportStatus, dismiss };
}
