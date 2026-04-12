'use client';

import { useCallback, useState, useEffect, type ComponentType } from 'react';
import { cn } from '@/lib/utils';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyProps = Record<string, any>;

interface SkillEditorProps {
  value: string;
  onChange: (value: string) => void;
  language?: 'markdown' | 'yaml';
  className?: string;
  minHeight?: string;
}

interface LoadedModules {
  CM: ComponentType<AnyProps>;
  ext: unknown;
  theme: unknown;
}

export function SkillEditor({
  value,
  onChange,
  language = 'markdown',
  className,
  minHeight = '400px',
}: SkillEditorProps) {
  const [modules, setModules] = useState<LoadedModules | null>(null);

  useEffect(() => {
    Promise.all([
      import('@uiw/react-codemirror'),
      import('@codemirror/lang-markdown'),
      import('@codemirror/lang-yaml'),
      import('@codemirror/theme-one-dark'),
    ]).then(([cm, md, yaml, theme]) => {
      setModules({
        CM: cm.default as ComponentType<AnyProps>,
        ext: language === 'yaml' ? yaml.yaml() : md.markdown(),
        theme: theme.oneDark,
      });
    });
    // language is intentionally excluded — changing language after mount re-initializes editor
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleChange = useCallback(
    (val: string) => onChange(val),
    [onChange],
  );

  if (!modules) {
    return (
      <div
        className={cn('rounded-lg border bg-[#1e2127] animate-pulse', className)}
        style={{ minHeight }}
      />
    );
  }

  const { CM, ext, theme } = modules;

  return (
    <div className={cn('overflow-hidden rounded-lg border', className)}>
      <CM
        value={value}
        onChange={handleChange}
        minHeight={minHeight}
        theme={theme}
        extensions={[ext]}
        basicSetup={{
          lineNumbers: true,
          foldGutter: true,
          highlightActiveLine: true,
          autocompletion: true,
        }}
        style={{ fontSize: '0.875rem', fontFamily: 'ui-monospace, monospace' }}
      />
    </div>
  );
}
