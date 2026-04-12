---
name: compare-target-prices
description: Compares analyst price targets across research reports to identify consensus, range, and outliers
agent_types:
  - research
  - analyst
required_tools:
  - search_brokerage_reports
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
model_hint: gpt-5
output_schema:
  symbol:
    type: string
  current_price:
    type: number
  target_price_stats:
    type: object
    properties:
      median:
        type: number
      mean:
        type: number
      low:
        type: number
      high:
        type: number
      analyst_count:
        type: integer
  rating_weighted_target:
    type: number
  price_distribution:
    type: array
    items:
      type: object
  analyst_breakdown:
    type: array
    items:
      type: object
---

# Compare Target Prices Skill

Compare and analyze analyst price targets across multiple brokerage reports. Identify consensus target, price range, and outlier views.

## Objective

Aggregate price targets from analyst research reports to understand the range of opinion on fair value. Calculate consensus metrics and identify outliers.

## Analysis Framework

1. **Consensus Metrics**
   - Median target (middle value, robust to outliers)
   - Mean target (average, shows bull/bear tilt)
   - Low/high range (shows spread of opinion)

2. **Rating-Weighted Target**
   - Weight price targets by analyst rating conviction
   - Buy targets get higher weight than Hold/Sell

3. **Analyst Concentration**
   - How many analysts have target? (> 5 is good coverage)
   - How recent are targets? (should be < 6 months old)

4. **Outlier Identification**
   - Which targets > 1 std dev from mean?
   - What is the thesis behind each outlier?
   - Is outlier from reputable analyst?

## Steps

1. **Collect Price Targets**
   - Call `search_brokerage_reports(symbol)` to retrieve analyst reports
   - Extract 12-month price target from each report

2. **Calculate Statistics**
   - Sort targets from low to high
   - Calculate median, mean, standard deviation
   - Identify 5th percentile (most bearish) and 95th percentile (most bullish)

3. **Assess Currency and Rating**
   - Note date of each target (recent = more relevant)
   - Note analyst rating (Buy > Hold > Sell influences interpretation)

4. **Identify Patterns**
   - Do bull analysts cluster around certain price (e.g., ₩50K)?
   - Do bear analysts cluster around different price (e.g., ₩35K)?
   - Is there gap between bear/bull camps (indicates uncertainty)?

## Example Output

```json
{
  "symbol": "005930",
  "current_price": 65900,
  "target_price_stats": {
    "median": 45000,
    "mean": 44800,
    "low": 38000,
    "high": 52000,
    "analyst_count": 8
  },
  "rating_weighted_target": 46200,
  "price_distribution": [
    {"price": 38000, "count": 1, "analyst": "Goldman Sachs (SELL)"},
    {"price": 40000, "count": 2, "analyst": "Morgan Stanley, CLSA (HOLD)"},
    {"price": 45000, "count": 3, "analyst": "JP Morgan, Citi, UBS (BUY)"},
    {"price": 50000, "count": 1, "analyst": "Nomura (BUY)"},
    {"price": 52000, "count": 1, "analyst": "BNP Paribas (BUY)"}
  ],
  "analyst_breakdown": [
    {
      "analyst": "JP Morgan",
      "target": 45000,
      "rating": "BUY",
      "date": "2025-03-10",
      "rationale": "Margin expansion + dividend reinstatement"
    },
    {
      "analyst": "Goldman Sachs",
      "target": 38000,
      "rating": "SELL",
      "date": "2025-02-15",
      "rationale": "Geopolitical risk, supply chain concentration"
    }
  ]
}
```

## Interpretation Guidelines

- **Consensus Range** (median ± 10%): Core valuation case
- **Bull Camp**: Targets > median + 1 std dev; look at their bull assumptions
- **Bear Camp**: Targets < median - 1 std dev; understand their risks

- **Upside/Downside**: Target vs current price
  - > 20% upside: Strong buy signal
  - 10-20% upside: Attractive
  - 0-10%: Fairly valued
  - Negative: Unattractive at current levels

## Key Questions

- Is there bull/bear separation or broad consensus?
- Have targets changed recently? (Analyst raising or lowering targets = signal)
- Are outlier targets from credible analysts or marginal players?
- Does target consensus align with actual recent analyst reports?

## Error Handling

- If few targets available (< 3): note limited analyst coverage
- If targets are very old (> 9 months): note potential staleness
- If huge spread (low ₩30K, high ₩60K): reflect high uncertainty in market view

## Tips

- Focus on targets from major brokerages (Goldman, JP Morgan, Citi, etc.)
- Track target revisions over time; moving higher/lower = signal
- Compare to your own valuation; if differs sharply from consensus, explore why
- Watch for analyst target date (June 2025 target may need updating if dated from Jan 2025)
