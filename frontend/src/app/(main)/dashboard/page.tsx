import { WatchlistWidget } from '@/components/dashboard/watchlist-widget';
import { MarketOverview } from '@/components/dashboard/market-overview';
import { RecentReports } from '@/components/dashboard/recent-reports';
import { MarketNews } from '@/components/dashboard/market-news';

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">대시보드</h1>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-6">
          <MarketOverview />
          <RecentReports />
        </div>
        <div className="space-y-6">
          <WatchlistWidget />
          <MarketNews />
        </div>
      </div>
    </div>
  );
}
