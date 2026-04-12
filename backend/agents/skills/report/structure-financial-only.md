---
name: structure-financial-only
description: Structures a financial-focused report concentrating on valuations, metrics, and fundamentals without sentiment or research
agent_types:
  - report
required_tools: []
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  report_period:
    type: string
    description: Focus period (e.g., "FY2025 Forecast")
model_hint: gpt-5
output_schema:
  report_id:
    type: string
  symbol:
    type: string
  financial_metrics:
    type: object
  valuation_analysis:
    type: object
  earnings_outlook:
    type: object
  quality_metrics:
    type: object
---

# Structure Financial-Only Report Skill

Create a financial-focused investment report that concentrates on valuations, profitability metrics, and fundamental analysis. Omits sentiment, research consensus, and qualitative themes; focuses purely on financial data.

## Financial-Only Report Sections

### 1. Report Metadata
- Stock symbol, company name, sector
- Report date, reporting period (FY2025, etc.)
- Current price and key metrics snapshot

### 2. Current Valuation Analysis
- PER: Current vs. 5-year average, 10-year average
- PBR: Current vs. peer group
- Dividend yield vs. historical average
- FCF yield assessment
- Relative valuation vs. peers

### 3. Profitability Metrics (LTM + FY2025E)
- Gross margin, operating margin, net margin
- ROE, ROA, ROIC
- Earnings growth rate (historical and forecast)
- Margin trends (improving or deteriorating)

### 4. Financial Health
- Debt-to-equity ratio and trend
- Interest coverage ratio
- Current ratio and quick ratio
- Operating cash flow vs. net income
- Capex intensity (% of revenue)

### 5. Earnings Outlook
- Current consensus earnings (LTM, FY2025E, FY2026E)
- Growth rates implied
- Key drivers of growth (revenue vs. margin expansion)
- Earnings revisions trend (up or down)
- Valuation based on forward PER

### 6. Quality Score Assessment
- Earnings quality (CFO vs. net income)
- Revenue growth quality (organic vs. non-organic)
- Margin sustainability (improving or one-time items)
- Balance sheet strength (debt levels sustainable?)
- Capital allocation efficiency (ROE trend)

### 7. Intrinsic Value Calculation
- Discounted cash flow valuation
- Price target based on 12-month forward PER
- Valuation range (base case ± std dev)

### 8. Key Financial Risks
- Revenue concentration risk
- Margin pressure from inflation
- Leverage risk if macro deteriorates
- Growth deceleration risk

## JSON Structure Example

```json
{
  "report_id": "FIN-005930-20250412",
  "symbol": "005930",
  "company_name": "Samsung Electronics",
  "report_type": "financial_only",
  "reporting_period": "FY2025",
  "generated_date": "2025-04-12",
  "snapshot": {
    "current_price": 65900,
    "market_cap_usd": 340000000000,
    "per_ltm": 8.5,
    "per_forward": 8.2,
    "dividend_yield": 2.1
  },
  "current_valuation": {
    "per_analysis": {
      "current": 8.5,
      "5yr_average": 10.2,
      "valuation_verdict": "Attractive (25% below 5yr avg)",
      "peer_average_per": 11.0,
      "relative_valuation": "Discount to sector"
    },
    "pbr_analysis": {
      "current": 1.2,
      "5yr_average": 1.5,
      "valuation_verdict": "Moderate discount"
    },
    "fcf_yield": 0.045
  },
  "profitability_metrics": {
    "ltm": {
      "gross_margin": 0.48,
      "operating_margin": 0.145,
      "net_margin": 0.115,
      "roe": 0.123,
      "roa": 0.087
    },
    "fy2025_forecast": {
      "gross_margin": 0.49,
      "operating_margin": 0.165,
      "net_margin": 0.128,
      "roe": 0.138,
      "margin_trend": "improving"
    },
    "earnings_growth_lym": 0.083,
    "earnings_growth_forecast_2025": 0.12
  },
  "financial_health": {
    "leverage": {
      "debt_to_equity": 0.65,
      "debt_to_assets": 0.39,
      "interest_coverage": 8.5,
      "leverage_assessment": "Moderate and stable"
    },
    "liquidity": {
      "current_ratio": 1.45,
      "quick_ratio": 1.02,
      "operating_cf_vs_ni_ratio": 1.15,
      "liquidity_assessment": "Strong"
    },
    "capex_intensity": 0.08
  },
  "earnings_outlook": {
    "consensus_estimates": {
      "ltm_eps": 7700,
      "fy2025_eps": 8600,
      "fy2026_eps": 9200
    },
    "growth_rates": {
      "fy2025_vs_ltm": 0.117,
      "fy2026_vs_fy2025": 0.070
    },
    "forward_per": 8.2,
    "earnings_revision_trend": "stable_to_up"
  },
  "quality_score": {
    "earnings_quality": 0.9,
    "revenue_quality": 0.8,
    "margin_quality": 0.85,
    "balance_sheet_strength": 0.9,
    "overall_quality": 0.88,
    "quality_verdict": "High quality; earnings sustainable"
  },
  "valuation_assessment": {
    "dcf_valuation": {
      "intrinsic_value": 75000,
      "methodology": "10-year DCF, 5% terminal growth, 8% WACC",
      "upside_downside": "13.8% upside"
    },
    "relative_valuation": {
      "forward_per_target": 9.5,
      "price_target": 81700,
      "implied_return": 23.9
    },
    "valuation_range": {
      "low": 62000,
      "base": 73000,
      "high": 84000
    }
  },
  "key_financial_risks": [
    {
      "risk": "Input cost inflation",
      "impact_on_margin": "-200bps",
      "probability": 0.35
    },
    {
      "risk": "Revenue growth stalls",
      "earnings_impact": "-15%",
      "probability": 0.25
    },
    {
      "risk": "Capex returns disappoint",
      "roic_impact": "From 12% to 9%",
      "probability": 0.20
    }
  ]
}
```

## Valuation Methodology

- **DCF**: Use consensus earnings, terminal growth 3-5%, WACC 7-9%
- **Relative**: Compare forward PER to peer group, apply peer average PER to company earnings
- **Asset-based**: For financial companies, use book value approaches

## Quality Metrics Explanation

- **Earnings Quality**: Does CFO track with net income? (> 1.0 is good)
- **Revenue Quality**: Is growth organic or from acquisitions?
- **Margin Quality**: Are margins from core operations or one-time items?
- **Balance Sheet Strength**: Can company sustain current leverage?
- **Capital Efficiency**: Is ROE improving or deteriorating?

## Decision Framework

- **Strong Buy**: PER < 5yr avg - 20%, Quality > 0.8, DCF upside > 20%
- **Buy**: PER < 5yr avg, Quality > 0.7, DCF upside > 10%
- **Hold**: PER ≈ 5yr avg, Quality > 0.6
- **Sell**: PER > 5yr avg + 20%, Quality < 0.5

## Error Handling

- If data incomplete: note missing periods; use available data
- If estimates differ: cite source and explain discrepancy
- If valuation range is very wide: note high uncertainty

## Tips

- Financial-only reports best for quantitative analysts
- Useful for screening for value opportunities
- Update quarterly as earnings reported and estimates revised
- Use as starting point; qualitative analysis provides context
