import { StockHeader } from '@/components/stock/stock-header';
import { PriceChart } from '@/components/stock/price-chart';
import { FinancialSummary } from '@/components/stock/financial-summary';
import { StockNews } from '@/components/stock/stock-news';
import { BrokerageReports } from '@/components/stock/brokerage-reports';

export default async function StockDetailPage({
  params,
}: {
  params: Promise<{ symbol: string }>;
}) {
  const { symbol } = await params;

  return (
    <div className="space-y-6">
      <StockHeader symbol={symbol} />
      <PriceChart symbol={symbol} />

      <div className="rounded-xl border bg-card">
        <div className="flex border-b">
          {['재무정보', '뉴스', '증권사 리포트'].map((tab, i) => (
            <button
              key={tab}
              className={`px-6 py-3 text-sm font-medium transition-colors ${
                i === 0
                  ? 'border-b-2 border-primary text-primary'
                  : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
        <div className="p-6">
          <FinancialSummary symbol={symbol} />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <StockNews symbol={symbol} />
        <BrokerageReports symbol={symbol} />
      </div>
    </div>
  );
}
