import { MarketSummary } from './market-summary';
import { SearchBar } from './search-bar';

export function TopBar() {
  return (
    <header className="flex h-16 items-center gap-4 border-b bg-card px-6">
      <MarketSummary />
      <div className="flex-1" />
      <SearchBar />
    </header>
  );
}
