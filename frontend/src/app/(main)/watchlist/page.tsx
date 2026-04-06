import { WatchlistTable } from '@/components/watchlist/watchlist-table';
import { AlertsPanel } from '@/components/watchlist/alerts-panel';
import { AddStockDialog } from '@/components/watchlist/add-stock-dialog';

export default function WatchlistPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold tracking-tight">관심종목</h1>
        <AddStockDialog />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <WatchlistTable />
        </div>
        <div>
          <AlertsPanel />
        </div>
      </div>
    </div>
  );
}
