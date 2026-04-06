'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import Link from 'next/link';
import { useRegister } from '@/hooks/use-auth';

const schema = z
  .object({
    name: z.string().min(1, '이름을 입력해주세요'),
    email: z.string().email('올바른 이메일을 입력해주세요'),
    password: z.string().min(8, '비밀번호는 8자 이상이어야 합니다'),
    confirmPassword: z.string(),
  })
  .refine((d) => d.password === d.confirmPassword, {
    message: '비밀번호가 일치하지 않습니다',
    path: ['confirmPassword'],
  });

type FormData = z.infer<typeof schema>;

export default function RegisterPage() {
  const register_ = useRegister();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = ({ name, email, password }: FormData) => {
    register_.mutate({ name, email, password });
  };

  return (
    <div className="rounded-xl border bg-card p-8 shadow-sm">
      <div className="mb-6 text-center">
        <h1 className="text-2xl font-bold tracking-tight">회원가입</h1>
        <p className="mt-1 text-sm text-muted-foreground">StockPilot 계정을 만드세요</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        {[
          { id: 'name', label: '이름', type: 'text', placeholder: '홍길동', key: 'name' as const },
          { id: 'email', label: '이메일', type: 'email', placeholder: 'name@example.com', key: 'email' as const },
          { id: 'password', label: '비밀번호', type: 'password', placeholder: '••••••••', key: 'password' as const },
          { id: 'confirmPassword', label: '비밀번호 확인', type: 'password', placeholder: '••••••••', key: 'confirmPassword' as const },
        ].map(({ id, label, type, placeholder, key }) => (
          <div key={id} className="space-y-1">
            <label className="text-sm font-medium" htmlFor={id}>
              {label}
            </label>
            <input
              id={id}
              type={type}
              className="w-full rounded-md border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              placeholder={placeholder}
              {...register(key)}
            />
            {errors[key] && (
              <p className="text-xs text-destructive">{errors[key]?.message}</p>
            )}
          </div>
        ))}

        {register_.error && (
          <p className="text-sm text-destructive">회원가입에 실패했습니다. 다시 시도해주세요.</p>
        )}

        <button
          type="submit"
          disabled={register_.isPending}
          className="w-full rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
        >
          {register_.isPending ? '가입 중...' : '회원가입'}
        </button>
      </form>

      <p className="mt-4 text-center text-sm text-muted-foreground">
        이미 계정이 있으신가요?{' '}
        <Link href="/login" className="text-primary hover:underline">
          로그인
        </Link>
      </p>
    </div>
  );
}
