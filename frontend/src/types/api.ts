// --- Auth ---
export interface User {
  id: string;
  email: string;
  name: string;
  role: 'free' | 'premium' | 'admin';
  createdAt: string;
}

export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
  expiresIn: number;
}

// --- Stock ---
export interface Stock {
  id: string;
  symbol: string;
  nameKo: string;
  nameEn: string | null;
  market: 'KOSPI' | 'KOSDAQ';
  sector: string | null;
  currentPrice: number | null;
  changeRate: number | null;
  volume: number | null;
}

export interface StockDetail extends Stock {
  industry: string | null;
  listingDate: string | null;
  latestFinancials: FinancialSummary | null;
  priceHistory30d: PricePoint[];
}

export interface PricePoint {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  changeRate: number | null;
}

export interface FinancialSummary {
  fiscalYear: number;
  fiscalQuarter: number;
  revenue: number | null;
  operatingProfit: number | null;
  netIncome: number | null;
  per: number | null;
  pbr: number | null;
  roe: number | null;
  debtRatio: number | null;
}

// --- Realtime Price (WebSocket) ---
export interface RealtimePriceUpdate {
  symbol: string;
  currentPrice: number;
  changeAmount: number;
  changeRate: number;
  volume: number;
  timestamp: string;
}

// --- Watchlist ---
export interface Watchlist {
  id: string;
  name: string;
  isDefault: boolean;
  stocks: Stock[];
  createdAt: string;
}

export interface Alert {
  id: string;
  stock: Stock;
  alertType: 'price_above' | 'price_below' | 'percent_change' | 'volume_spike';
  thresholdValue: number;
  status: 'active' | 'triggered' | 'disabled';
  triggeredAt: string | null;
  createdAt: string;
}

// --- Report ---
export interface Report {
  id: string;
  title: string;
  reportType: 'comprehensive' | 'financial_only' | 'news_summary' | 'comparison';
  status: 'pending' | 'generating' | 'completed' | 'failed';
  stocks: Stock[];
  tags: string[];
  createdAt: string;
  completedAt: string | null;
}

export interface ReportDetail extends Report {
  content: ReportContent;
  contentMarkdown: string | null;
}

export interface ReportContent {
  executiveSummary: string;
  financialAnalysis: Record<string, unknown>;
  newsSentiment: Record<string, unknown>;
  brokerageConsensus: Record<string, unknown>;
  communitySentiment?: Record<string, unknown>;
  riskAssessment: Record<string, unknown>;
  recommendation: Record<string, unknown>;
  metadata: {
    agentsUsed: string[];
    llmProvider: string;
    totalTokens: number;
    generationTimeSec: number;
  };
}

export interface ReportStatus {
  id: string;
  status: string;
  progress: number;
  currentAgent: string | null;
  errorMessage: string | null;
}

// --- Chat ---
export interface ChatSession {
  id: string;
  title: string | null;
  stockContext: Stock | null;
  messageCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  agentContext: {
    agentsInvoked: string[];
    sources: string[];
    confidence: number;
  } | null;
  createdAt: string;
}

// --- Paginated Response ---
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}
