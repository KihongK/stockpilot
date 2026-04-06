import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"
import { format, parseISO } from 'date-fns';
import { ko } from 'date-fns/locale';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/** Format Korean Won: 1234567 -> "1,234,567원" */
export function formatKRW(amount: number): string {
  return `${amount.toLocaleString('ko-KR')}원`;
}

/** Format percent change: 1.23 -> "+1.23%" | -1.23 -> "-1.23%" */
export function formatPercent(value: number): string {
  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(2)}%`;
}

/** Format date string to Korean locale */
export function formatDate(date: string): string {
  try {
    return format(parseISO(date), 'yyyy년 M월 d일', { locale: ko });
  } catch {
    return date;
  }
}

/** Format number with commas */
export function formatNumber(n: number): string {
  return n.toLocaleString('ko-KR');
}

/** Get Tailwind color class for price change (Korean convention: red=up, blue=down) */
export function getChangeColor(value: number): string {
  if (value > 0) return 'text-red-500';
  if (value < 0) return 'text-blue-500';
  return 'text-muted-foreground';
}
