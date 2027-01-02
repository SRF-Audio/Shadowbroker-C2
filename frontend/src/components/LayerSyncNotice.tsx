import { useTranslation } from '@/i18n';

type LayerSyncNoticeProps = {
  visible: boolean;
  onOpenSettings: () => void;
  onDismiss: () => void;
};

export function LayerSyncNotice({ visible, onOpenSettings, onDismiss }: LayerSyncNoticeProps) {
  const { t } = useTranslation();
  if (!visible) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="pointer-events-auto fixed top-16 left-1/2 z-[100] -translate-x-1/2 max-w-[640px] rounded-md border border-amber-500/60 bg-amber-900/85 px-4 py-2 text-sm text-amber-50 shadow-lg backdrop-blur"
    >
      <div className="flex items-start gap-3">
        <span aria-hidden className="mt-0.5 text-amber-300">⚠</span>
        <div className="flex-1">
          <div className="font-semibold">{t('layerSync.title')}</div>
          <div className="text-xs opacity-90">{t('layerSync.detail')}</div>
          <button
            type="button"
            onClick={onOpenSettings}
            className="mt-1 text-xs underline underline-offset-2 hover:text-white"
          >
            {t('layerSync.openSettings')}
          </button>
        </div>
        <button
          type="button"
          onClick={onDismiss}
          aria-label={t('layerSync.dismiss')}
          className="text-amber-200 hover:text-white"
        >
          ×
        </button>
      </div>
    </div>
  );
}
