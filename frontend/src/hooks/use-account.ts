import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '@/stores/auth-store';
import { apiClient } from '@/lib/api-client';
import type { User } from '@/types/api';

export function useAccount() {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['account'],
    queryFn: () => apiClient.get<User>('/auth/me'),
    enabled: !!accessToken,
  });
}

export function useUpdateAccount() {
  const queryClient = useQueryClient();
  const setUser = useAuthStore((s) => s.setUser);
  return useMutation({
    mutationFn: (data: { name?: string; email?: string }) =>
      apiClient.patch<User>('/auth/me', data),
    onSuccess: (user) => {
      setUser(user);
      queryClient.invalidateQueries({ queryKey: ['account'] });
    },
  });
}
