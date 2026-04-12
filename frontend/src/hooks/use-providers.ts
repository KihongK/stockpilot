import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '@/stores/auth-store';
import { apiClient } from '@/lib/api-client';
import type { ProviderCredential, ProviderCredentialCreate, ProviderTestResult } from '@/types/provider';

export function useProviders() {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['providers'],
    queryFn: () => apiClient.get<ProviderCredential[]>('/providers/credentials'),
    enabled: !!accessToken,
  });
}

export function useCreateProvider() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: ProviderCredentialCreate) =>
      apiClient.post<ProviderCredential>('/providers/credentials', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['providers'] });
    },
  });
}

export function useDeleteProvider() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (provider: string) =>
      apiClient.delete(`/providers/credentials/${provider}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['providers'] });
    },
  });
}

export function useTestProvider() {
  return useMutation({
    mutationFn: (provider: string) =>
      apiClient.post<ProviderTestResult>('/providers/test', { provider }),
  });
}
