---
name: analyze-per-trend
description: Analyzes Price-to-Earnings ratio trends over multiple quarters to assess valuation trajectory and cyclicality
agent_types:
  - financial
  - analyst
required_tools:
  - get_financials
  - get_stock_detail
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  quarters:
    type: integer
    description: Number of quarters to analyze (default 8, max 12)
model_hint: gpt-5
output_schema:
  current_per:
    type: number
  five_year_avg:
    type: number
  trend_direction:
    type: string
    enum: [improving, stable, deteriorating]
  observations:
    type: array
    items:
      type: string
---

# Analyze PER Trend Skill

Analyze how a stock's Price-to-Earnings ratio has evolved over time. This skill helps identify whether a stock is becoming more or less attractive on a valuation basis.

## Objective

Extract trailing and forward PER from recent quarters, compute moving averages, identify trends, and assess whether valuation is expanding (multiple expansion) or contracting (multiple compression).

## Steps

1. **Fetch Financial Data**
   - Call `get_financials(symbol)` to retrieve last 8 quarterly earnings
   - Extract net income for each period

2. **Fetch Stock Price**
   - Call `get_stock_detail(symbol)` for current price
   - Calculate PER = Current Price / (Annual EPS)

3. **Historical PER Calculation**
   - Compute PER for each of the last 8 quarters using historical stock prices
   - Note: Use quarter-end prices from historical data

4. **Trend Analysis**
   - Calculate 4-quarter and 8-quarter moving averages
   - Determine trend: improving (lower avg) / stable (±5%) / deteriorating (higher avg)
   - Compare current PER to 5-year average

5. **Observations**
   - Flag if current PER is below/above historical average
   - Identify periods of multiple expansion/compression
   - Note if trend aligns with earnings growth (growing earnings justify higher PER)

## Example Output

```json
{
  "current_per": 8.5,
  "five_year_avg": 10.2,
  "trend_direction": "improving",
  "observations": [
    "PER contracted 15% over last 2 quarters despite stable earnings",
    "Currently 17% below 5-year average; historical floor was 7.8x",
    "Multiple compression driven by broader sector rotation, not fundamentals",
    "Forward PER 6.8x suggests market pricing in earnings growth"
  ]
}
```

## Error Handling

- If earnings are negative in any period: skip that quarter, note in observations
- If historical price data is sparse: interpolate from available data points
- If company is new (< 4 quarters data): analyze available quarters, flag limited history

## Tips

- Distinguish between PER compression due to fundamentals vs. sector rotation
- Account for earnings seasonality (Q4 often higher earnings due to year-end items)
- Note if company is transitional (turnaround) → PER trends may be misleading
