'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Server, Bot, Zap, User } from 'lucide-react';
import { cn } from '@/lib/utils';

const tabs = [
  { href: '/settings/providers', label: '프로바이더', icon: Server },
  { href: '/settings/agents', label: '에이전트', icon: Bot },
  { href: '/settings/skills', label: '스킬', icon: Zap },
  { href: '/settings/account', label: '계정', icon: User },
];

export function SettingsNav() {
  const pathname = usePathname();

  return (
    <nav className="flex gap-1 border-b pb-0">
      {tabs.map(({ href, label, icon: Icon }) => {
        const active = pathname.startsWith(href);
        return (
          <Link
            key={href}
            href={href}
            className={cn(
              'flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 -mb-px transition-colors',
              active
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-muted-foreground',
            )}
          >
            <Icon className="h-4 w-4" />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
