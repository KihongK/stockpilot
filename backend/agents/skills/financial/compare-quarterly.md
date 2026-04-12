---
name: compare-quarterly
description: Compares key financial metrics (revenue, operating profit, net income) across consecutive quarters to identify growth rates and trends
agent_types:
  - financial
  - analyst
required_tools:
  - get_financials
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  metric:
    type: string
    enum: [revenue, operating_profit, net_income]
    description: Which metric to analyze
model_hint: gpt-5
output_schema:
  metric_name:
    type: string
  quarters:
    type: array
    items:
      type: object
      properties:
        period:
          type: string
        value:
          type: number
  qoq_growth:
    type: array
    items:
      type: number
  yoy_growth:
    type: number
  trend_assessment:
    type: string
---

# Compare Quarterly Metric Skill

Compare a specific financial metric (revenue, operating profit, net income) across recent quarters to assess growth momentum and sustainability.

## Objective

Extract quarterly financial data, calculate quarter-over-quarter and year-over-year growth rates, and identify acceleration or deceleration trends. This helps assess whether business momentum is improving or deteriorating.

## Steps

1. **Fetch Financial Data**
   - Call `get_financials(symbol)` to retrieve last 8 quarters
   - Extract requested metric (revenue, operating profit, or net income)

2. **Calculate Growth Rates**
   - QoQ growth = (Current Q / Prior Q) - 1
   - YoY growth = (Current Q / Same Q Last Year) - 1

3. **Trend Assessment**
   - Analyze last 4 quarters for acceleration or deceleration
   - Check if growth rates are accelerating (improving) or decelerating (weakening)
   - Identify any one-time impacts (seasonal adjustments, special items)

4. **Benchmark Comparison**
   - Compare current growth to:
     - Company's historical growth rate
     - Industry sector average
     - Company's guidance (if available)

## Example Output

```json
{
  "metric_name": "revenue",
  "quarters": [
    {"period": "Q2 2024", "value": 15200000},
    {"period": "Q3 2024", "value": 16100000},
    {"period": "Q4 2024", "value": 17500000},
    {"period": "Q1 2025", "value": 16800000}
  ],
  "qoq_growth": [0.059, 0.087, -0.040],
  "yoy_growth": 0.083,
  "trend_assessment": "Deceleration post-peak; seasonal Q1 weakness evident but within normal range"
}
```

## Observations to Include

- Whether growth is accelerating or decelerating
- Seasonality patterns (e.g., "Q4 peak driven by holiday sales")
- Operating leverage (profit growth faster than revenue growth)
- Any anomalies or one-time items affecting growth rates

## Error Handling

- If data is incomplete: note missing quarters and extrapolate if possible
- If metric is negative (loss): provide context and trend direction only
- If seasonality is extreme: note pattern and adjust expectations accordingly

## Tips

- Distinguish between true operational growth and seasonal or accounting-driven swings
- Use QoQ growth to identify momentum; use YoY to identify cyclical patterns
- Flag if deceleration follows industry-wide headwinds or is company-specific
