'use client';

import { useAlerts, useDeleteAlert } from '@/hooks/use-watchlist';
import { formatKRW, formatPercent } from '@/lib/utils';
import { Bell, Trash2, BellOff } from 'lucide-react';
import { ALERT_TYPES, ALERT_STATUS_LABELS } from '@/lib/constants';

export function AlertsPanel() {
  const { data: alerts, isLoading } = useAlerts();
  const deleteAlert = useDeleteAlert();

  return (
    <div className="rounded-xl border bg-card">
      <div className="flex items-center gap-2 border-b px-4 py-3">
        <Bell className="h-4 w-4 text-primary" />
        <span className="text-sm font-semibold">가격 알림</span>
      </div>

      <div className="divide-y max-h-96 overflow-y-auto">
        {isLoading
          ? Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="px-4 py-3 space-y-1">
                <div className="h-4 w-3/4 animate-pulse rounded bg-muted" />
                <div className="h-3 w-1/2 animate-pulse rounded bg-muted" />
              </div>
            ))
          : (alerts ?? []).map((alert) => {
              const typeLabel = ALERT_TYPES.find((t) => t.value === alert.alertType)?.label ?? alert.alertType;
              const isTriggered = alert.status === 'triggered';
              return (
                <div key={alert.id} className="flex items-start justify-between px-4 py-3 group">
                  <div className="flex items-start gap-2">
                    {isTriggered ? (
                      <BellOff className="h-4 w-4 shrink-0 text-muted-foreground mt-0.5" />
                    ) : (
                      <Bell className={`h-4 w-4 shrink-0 mt-0.5 ${alert.status === 'active' ? 'text-primary' : 'text-muted-foreground'}`} />
                    )}
                    <div>
                      <p className="text-sm font-medium">{alert.stock.nameKo}</p>
                      <p className="text-xs text-muted-foreground">
                        {typeLabel}:{' '}
                        {alert.alertType.includes('percent')
                          ? formatPercent(alert.thresholdValue)
                          : formatKRW(alert.thresholdValue)}
                      </p>
                      <span className={`text-xs font-medium ${
                        isTriggered ? 'text-green-600' : alert.status === 'active' ? 'text-primary' : 'text-muted-foreground'
                      }`}>
                        {ALERT_STATUS_LABELS[alert.status] ?? alert.status}
                      </span>
                    </div>
                  </div>
                  <button
                    onClick={() => deleteAlert.mutate(alert.id)}
                    className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive transition-all"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              );
            })}
        {!isLoading && !alerts?.length && (
          <div className="py-8 text-center text-sm text-muted-foreground">
            설정된 알림이 없습니다
          </div>
        )}
      </div>
    </div>
  );
}
