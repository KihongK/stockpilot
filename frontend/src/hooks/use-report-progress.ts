'use client';

import { useEffect, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { API_BASE_URL } from '@/lib/constants';
import type { ReportStatus } from '@/types/api';

export function useReportProgress(reportId: string | null) {
  const [progress, setProgress] = useState<ReportStatus | null>(null);
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!reportId) return;

    const eventSource = new EventSource(
      `${API_BASE_URL}/reports/${reportId}/stream`,
    );

    eventSource.onmessage = (event: MessageEvent) => {
      try {
        const data: ReportStatus = JSON.parse(event.data as string);
        setProgress(data);

        if (data.status === 'completed' || data.status === 'failed') {
          eventSource.close();
          // Invalidate the report detail query so UI refreshes
          queryClient.invalidateQueries({ queryKey: ['report', reportId] });
          queryClient.invalidateQueries({ queryKey: ['reports'] });
        }
      } catch {
        // ignore parse errors
      }
    };

    eventSource.onerror = () => {
      eventSource.close();
    };

    return () => {
      eventSource.close();
    };
  }, [reportId, queryClient]);

  return progress;
}
