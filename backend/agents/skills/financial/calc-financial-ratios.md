---
name: calc-financial-ratios
description: Calculates comprehensive financial ratios (ROE, debt ratio, current ratio, etc.) to assess profitability, solvency, and liquidity
agent_types:
  - financial
  - analyst
required_tools:
  - get_financials
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
model_hint: gpt-5
output_schema:
  profitability_ratios:
    type: object
    properties:
      roe:
        type: number
      roa:
        type: number
      operating_margin:
        type: number
  solvency_ratios:
    type: object
    properties:
      debt_to_equity:
        type: number
      debt_to_assets:
        type: number
  liquidity_ratios:
    type: object
    properties:
      current_ratio:
        type: number
      quick_ratio:
        type: number
  historical_comparison:
    type: object
---

# Calculate Financial Ratios Skill

Calculate comprehensive financial ratios to assess a company's profitability, solvency, and liquidity. These ratios provide standardized metrics for comparing companies and identifying financial strengths and weaknesses.

## Objective

Extract balance sheet and income statement data, compute key financial ratios, and compare against historical averages and industry benchmarks. This provides a quantitative framework for assessing financial health.

## Ratios to Calculate

### Profitability Ratios
- **ROE (Return on Equity)** = Net Income / Average Equity
  - Measures how effectively the company uses shareholder capital
  - Target: 10%+ (varies by industry)
- **ROA (Return on Assets)** = Net Income / Total Assets
  - Measures how efficiently assets generate profit
  - Target: 5%+ (varies by industry)
- **Operating Margin** = Operating Profit / Revenue
  - Measures core business profitability before financing
  - Trend is often more important than absolute level

### Solvency Ratios
- **Debt-to-Equity** = Total Debt / Total Equity
  - Measures financial leverage
  - Target: 0.5-1.5 (industry dependent)
- **Debt-to-Assets** = Total Debt / Total Assets
  - Measures what % of assets are financed by debt
  - Target: 30-60% (varies by industry)
- **Interest Coverage** = EBIT / Interest Expense
  - Measures ability to service debt
  - Target: > 3x (higher is safer)

### Liquidity Ratios
- **Current Ratio** = Current Assets / Current Liabilities
  - Measures short-term solvency
  - Target: 1.2-2.0 (too high may indicate inefficiency)
- **Quick Ratio** = (Current Assets - Inventory) / Current Liabilities
  - More conservative liquidity measure
  - Target: > 1.0

## Steps

1. **Fetch Financial Data**
   - Call `get_financials(symbol)` to retrieve latest financial statements

2. **Calculate Ratios**
   - Extract balance sheet items: total assets, liabilities, equity, current assets/liabilities
   - Extract income statement items: revenue, operating profit, net income, interest expense

3. **Historical Comparison**
   - Calculate same ratios for prior 3-4 years
   - Identify trends: improving, stable, or deteriorating

4. **Industry Benchmarking**
   - Compare ratios to sector averages if available
   - Flag outliers (much better or worse than peers)

## Example Output

```json
{
  "profitability_ratios": {
    "roe": 0.123,
    "roa": 0.087,
    "operating_margin": 0.145
  },
  "solvency_ratios": {
    "debt_to_equity": 0.65,
    "debt_to_assets": 0.39,
    "interest_coverage": 8.5
  },
  "liquidity_ratios": {
    "current_ratio": 1.45,
    "quick_ratio": 1.02
  },
  "historical_comparison": {
    "roe_3yr_avg": 0.115,
    "debt_to_equity_trend": "stable"
  }
}
```

## Interpretation Guidelines

- **Green Zone**: Ratios in healthy ranges; company well-positioned
- **Yellow Zone**: Ratios approaching concerning levels; monitor closely
- **Red Zone**: Ratios in distress range; significant risk

## Error Handling

- If financial data is incomplete: estimate from available data and flag missing items
- If company is newly public: compare to industry peers rather than historical trends
- If company is in distressed state: note that standard ratios may not apply

## Tips

- Always compare multiple ratios together (ROE alone doesn't indicate financial health)
- Track ratio trends over time; a ratio level matters less than the direction
- Adjust for industry norms; a 20% ROE is excellent in some industries, poor in others
- Watch for deterioration in liquidity ratios; solvency issues often manifest there first
