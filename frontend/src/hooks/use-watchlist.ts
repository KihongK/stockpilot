import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import type { Watchlist, Alert } from '@/types/api';

export function useWatchlists() {
  return useQuery({
    queryKey: ['watchlists'],
    queryFn: () => apiClient.get<Watchlist[]>('/watchlists'),
  });
}

export function useWatchlist(id: string) {
  return useQuery({
    queryKey: ['watchlist', id],
    queryFn: () => apiClient.get<Watchlist>(`/watchlists/${id}`),
    enabled: !!id,
  });
}

export function useAddToWatchlist() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ watchlistId, stockId }: { watchlistId: string; stockId: string }) =>
      apiClient.post(`/watchlists/${watchlistId}/stocks`, { stock_id: stockId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
    },
  });
}

export function useRemoveFromWatchlist() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ watchlistId, stockId }: { watchlistId: string; stockId: string }) =>
      apiClient.delete(`/watchlists/${watchlistId}/stocks/${stockId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
    },
  });
}

export function useAlerts() {
  return useQuery({
    queryKey: ['alerts'],
    queryFn: () => apiClient.get<Alert[]>('/alerts'),
  });
}

export function useCreateAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      stockId: string;
      alertType: string;
      thresholdValue: number;
    }) =>
      apiClient.post<Alert>('/alerts', {
        stock_id: data.stockId,
        alert_type: data.alertType,
        threshold_value: data.thresholdValue,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
  });
}

export function useDeleteAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiClient.delete(`/alerts/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
  });
}
