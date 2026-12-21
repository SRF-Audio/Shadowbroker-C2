import React from 'react';

export function MeshDateSeparator({ label }: { label: string }) {
  return (
    <div
      role="separator"
      className="flex items-center gap-2 py-1 text-[10px] font-mono tracking-widest text-[var(--text-muted)]"
    >
      <span className="h-px flex-1 bg-green-500/20" />
      <span>{label}</span>
      <span className="h-px flex-1 bg-green-500/20" />
    </div>
  );
}
