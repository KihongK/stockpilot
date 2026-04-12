---
name: get-stock-context
description: Retrieves comprehensive context for a stock including price, profile, historical performance, and sector positioning
agent_types:
  - financial
  - news
  - analyst
required_tools:
  - get_stock_detail
  - get_price_history
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  history_days:
    type: integer
    description: Number of days of price history (default 252 = 1 year)
model_hint: gpt-5-mini
output_schema:
  symbol:
    type: string
  profile:
    type: object
  current_price:
    type: object
  historical_performance:
    type: object
  sector_context:
    type: object
---

# Get Stock Context Skill

Retrieve comprehensive information about a stock including current price, company profile, price history, and sector positioning. Useful for establishing baseline understanding.

## Data Retrieved

### Company Profile
- Symbol, company name, sector, industry
- Market cap (USD), shares outstanding
- Founded year, headquarters location
- Business description and main products

### Current Price & Key Metrics
- Current price (KRW)
- Day change (% and KRW)
- 52-week high/low
- Average volume

### Price History
- 1-year price performance (%)
- Price volatility (standard deviation)
- Price trends (uptrend, downtrend, range-bound)
- Support and resistance levels (optional)

### Sector Context
- Sector: Technology, Semiconductors, etc.
- Relative performance: Stock vs sector index
- Sector industry group ranking
- Peer stocks (by market cap in same sector)

## Steps

1. **Get Stock Details**
   - Call `get_stock_detail(symbol)` for company profile and current price
   - Extract key metrics: market cap, sector, 52-week range

2. **Get Price History**
   - Call `get_price_history(symbol, history_days)` for historical performance
   - Calculate year-to-date return, 1-year return
   - Compute volatility (std dev of daily returns)

3. **Assess Price Trend**
   - Check if price is above/below 50-day, 200-day moving averages
   - Identify support/resistance levels
   - Note trend direction (uptrend, downtrend, consolidating)

4. **Sector Positioning**
   - Compare company performance vs sector index
   - Identify if stock is outperforming or lagging peers
   - Note relative valuation (PER vs sector average)

## Example Output

```json
{
  "symbol": "005930",
  "profile": {
    "company_name": "Samsung Electronics",
    "sector": "Technology",
    "industry": "Semiconductors",
    "market_cap_usd": 340000000000,
    "market_cap_krw": 442000000000000,
    "founded": 1969,
    "headquarters": "Seoul, South Korea",
    "business_description": "Global leader in semiconductors, displays, consumer electronics"
  },
  "current_price": {
    "price_krw": 65900,
    "day_change_krw": 1200,
    "day_change_pct": 1.85,
    "week_52_high": 72500,
    "week_52_low": 58200,
    "avg_volume_daily": 18500000
  },
  "historical_performance": {
    "ytd_return_pct": -2.3,
    "one_year_return_pct": 8.5,
    "volatility_annual": 0.22,
    "trend": "consolidating",
    "ma_50_day": 64200,
    "ma_200_day": 63100,
    "price_position": "Above 200-day MA, near 50-day MA"
  },
  "sector_context": {
    "sector_name": "Technology",
    "sector_ytd_return_pct": 5.2,
    "stock_vs_sector_relative": "Underperforming by 7.5%",
    "peer_stocks": [
      {"symbol": "000660", "name": "SK Hynix", "market_cap": 50B},
      {"symbol": "036570", "name": "LG Display", "market_cap": 6B}
    ]
  }
}
```

## Key Context Questions Answered

1. **What is the company?** → Profile section
2. **What is the current price?** → Current price section
3. **How has the stock performed?** → Historical performance section
4. **How is it positioned vs peers?** → Sector context section
5. **Is the trend bullish or bearish?** → Trend analysis in historical performance

## Using Stock Context

This skill is typically a prerequisite:
- Before analyzing financial statements (understand company scale)
- Before researching catalysts (understand recent price action)
- Before generating investment thesis (baseline valuation context)
- When starting fresh research on a company

## Trend Interpretation

- **Uptrend**: Price > 50-day MA > 200-day MA (bullish)
- **Downtrend**: Price < 50-day MA < 200-day MA (bearish)
- **Consolidating**: Price oscillating between support/resistance, MAs flat

## Sector Relative Performance

- **Outperforming**: Stock return > Sector return (stock specific strength)
- **Underperforming**: Stock return < Sector return (stock specific weakness)
- **In-line**: Stock return ≈ Sector return (moving with sector)

## Error Handling

- If price data is incomplete (gaps): note and use available data
- If company is new (< 1 year): note limited historical context
- If sector peers are limited: note concentrated industry

## Tips

- Use stock context as foundation before deeper analysis
- Monitor trend changes (uptrend → downtrend is warning signal)
- Compare performance to sector to identify strength/weakness
- Update context monthly as new price data arrives
