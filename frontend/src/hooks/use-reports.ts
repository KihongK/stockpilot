import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import type { Report, ReportDetail, Stock } from '@/types/api';

interface ReportListParams {
  status?: string;
  stockSymbol?: string;
  reportType?: string;
  page?: number;
  size?: number;
}

interface BackendStock {
  id: string;
  symbol: string;
  name_ko: string;
  name_en: string | null;
  market: 'KOSPI' | 'KOSDAQ';
  sector: string | null;
  current_price: number | null;
  change_rate: number | null;
  volume: number | null;
}

interface BackendReport {
  id: string;
  title: string;
  report_type: 'comprehensive' | 'financial_only' | 'news_summary' | 'comparison';
  status: 'pending' | 'generating' | 'completed' | 'failed';
  stocks: BackendStock[];
  tags: string[];
  created_at: string;
  completed_at: string | null;
}

interface BackendReportDetail extends BackendReport {
  content: ReportDetail['content'];
  content_markdown: string | null;
  error_message?: string | null;
}

function mapStock(stock: BackendStock): Stock {
  return {
    id: stock.id,
    symbol: stock.symbol,
    nameKo: stock.name_ko,
    nameEn: stock.name_en,
    market: stock.market,
    sector: stock.sector,
    currentPrice: stock.current_price,
    changeRate: stock.change_rate,
    volume: stock.volume,
  };
}

function mapReport(report: BackendReport): Report {
  return {
    id: report.id,
    title: report.title,
    reportType: report.report_type,
    status: report.status,
    stocks: report.stocks.map(mapStock),
    tags: report.tags,
    createdAt: report.created_at,
    completedAt: report.completed_at,
  };
}

function mapReportDetail(report: BackendReportDetail): ReportDetail {
  return {
    ...mapReport(report),
    content: report.content,
    contentMarkdown: report.content_markdown,
  };
}

function buildQuery(params: Record<string, string | number | undefined>): string {
  const qs = Object.entries(params)
    .filter(([, v]) => v !== undefined)
    .map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`)
    .join('&');
  return qs ? `?${qs}` : '';
}

export function useReports(params: ReportListParams = {}) {
  const query = buildQuery({
    status: params.status,
    stock_symbol: params.stockSymbol,
    report_type: params.reportType,
    page: params.page ?? 1,
    size: params.size ?? 10,
  });

  return useQuery({
    queryKey: ['reports', params],
    queryFn: async () => {
      const reports = await apiClient.get<BackendReport[]>(`/reports${query}`);
      return reports.map(mapReport);
    },
  });
}

export function useReport(id: string) {
  return useQuery({
    queryKey: ['report', id],
    queryFn: async () => {
      const report = await apiClient.get<BackendReportDetail>(`/reports/${id}`);
      return mapReportDetail(report);
    },
    enabled: !!id,
  });
}

export function useCreateReport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: {
      stockSymbols: string[];
      reportType: string;
      includeCommunity?: boolean;
    }) => {
      const report = await apiClient.post<BackendReport>('/reports', {
        stock_symbols: data.stockSymbols,
        report_type: data.reportType,
        include_community: data.includeCommunity ?? false,
      });
      return mapReport(report);
    },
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
