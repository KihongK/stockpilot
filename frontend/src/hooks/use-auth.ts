import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { apiClient } from '@/lib/api-client';
import { useAuthStore } from '@/stores/auth-store';
import type { User, AuthTokens } from '@/types/api';

export function useCurrentUser() {
  const { isAuthenticated } = useAuthStore();
  const setUser = useAuthStore((s) => s.setUser);

  return useQuery({
    queryKey: ['auth', 'me'],
    queryFn: async () => {
      const user = await apiClient.get<User>('/auth/me');
      setUser(user);
      return user;
    },
    enabled: isAuthenticated,
  });
}

export function useLogin() {
  const login = useAuthStore((s) => s.login);
  const queryClient = useQueryClient();
  const router = useRouter();

  return useMutation({
    mutationFn: (data: { email: string; password: string }) =>
      apiClient.post<AuthTokens>('/auth/login', data),
    onSuccess: (tokens) => {
      login(tokens);
      queryClient.invalidateQueries({ queryKey: ['auth', 'me'] });
      router.push('/dashboard');
    },
  });
}

export function useRegister() {
  const login = useAuthStore((s) => s.login);
  const router = useRouter();

  return useMutation({
    mutationFn: (data: { email: string; password: string; name: string }) =>
      apiClient.post<AuthTokens>('/auth/register', data),
    onSuccess: (tokens) => {
      login(tokens);
      router.push('/dashboard');
    },
  });
}

export function useLogout() {
  const logout = useAuthStore((s) => s.logout);
  const queryClient = useQueryClient();
  const router = useRouter();

  return useMutation({
    mutationFn: () => apiClient.post('/auth/logout'),
    onSettled: () => {
      logout();
      queryClient.clear();
      router.push('/login');
    },
  });
}
