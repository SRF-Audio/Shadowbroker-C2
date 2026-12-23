'use client';

import React from 'react';

interface MeshMessageTextProps {
  text: string;
  className?: string;
}

export function MeshMessageText({ text, className = '' }: MeshMessageTextProps) {
  return (
    <span
      className={`${className} min-w-0 flex-1 whitespace-pre-wrap [overflow-wrap:anywhere]`.trim()}
    >
      {text}
    </span>
  );
}
