export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api/v1';

export const WS_URL =
  process.env.NEXT_PUBLIC_WS_URL ?? 'ws://localhost:8000/api/v1/stocks/ws/prices';

export const MARKETS = ['KOSPI', 'KOSDAQ'] as const;

export const REPORT_TYPES = [
  { value: 'comprehensive', label: '종합 분석' },
  { value: 'financial_only', label: '재무 분석' },
  { value: 'news_summary', label: '뉴스 요약' },
  { value: 'comparison', label: '비교 분석' },
] as const;

export const ALERT_TYPES = [
  { value: 'price_above', label: '가격 이상' },
  { value: 'price_below', label: '가격 이하' },
  { value: 'percent_change', label: '등락률' },
  { value: 'volume_spike', label: '거래량 급증' },
] as const;

export const REPORT_STATUS_LABELS: Record<string, string> = {
  pending: '대기 중',
  generating: '생성 중',
  completed: '완료',
  failed: '실패',
};

export const ALERT_STATUS_LABELS: Record<string, string> = {
  active: '활성',
  triggered: '발동됨',
  disabled: '비활성',
};
