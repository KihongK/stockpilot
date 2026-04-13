import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '@/stores/auth-store';
import { apiClient } from '@/lib/api-client';
import type { Report, ReportDetail, PaginatedResponse } from '@/types/api';

interface ReportListParams {
  status?: string;
  stockSymbol?: string;
  reportType?: string;
  page?: number;
  size?: number;
}

function buildQuery(params: Record<string, string | number | undefined>): string {
  const qs = Object.entries(params)
    .filter(([, v]) => v !== undefined)
    .map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`)
    .join('&');
  return qs ? `?${qs}` : '';
}

export function useReports(params: ReportListParams = {}) {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  const query = buildQuery({
    status: params.status,
    stock_symbol: params.stockSymbol,
    report_type: params.reportType,
    page: params.page ?? 1,
    size: params.size ?? 10,
  });

  return useQuery({
    queryKey: ['reports', params],
    queryFn: () => apiClient.get<PaginatedResponse<Report>>(`/reports${query}`),
    enabled: !!accessToken,
  });
}

export function useReport(id: string) {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['report', id],
    queryFn: () => apiClient.get<ReportDetail>(`/reports/${id}`),
    enabled: !!accessToken && !!id,
  });
}

export function useCreateReport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      stockSymbols: string[];
      reportType: string;
      includeCommunity?: boolean;
    }) =>
      apiClient.post<Report>('/reports', {
        stock_symbols: data.stockSymbols,
        report_type: data.reportType,
        include_community: data.includeCommunity ?? false,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reports'] });
    },
  });
}

export function useDeleteReport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiClient.delete(`/reports/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reports'] });
    },
  });
}
