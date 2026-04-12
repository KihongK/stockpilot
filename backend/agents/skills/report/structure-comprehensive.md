---
name: structure-comprehensive
description: Structures a comprehensive investment report JSON with all analysis sections (financials, sentiment, research, catalysts, thesis)
agent_types:
  - report
required_tools: []
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  title:
    type: string
    description: Report title or focus
model_hint: gpt-5
output_schema:
  report_id:
    type: string
  symbol:
    type: string
  report_structure:
    type: object
    properties:
      metadata:
        type: object
      executive_summary:
        type: string
      investment_recommendation:
        type: object
      financial_section:
        type: object
      thesis_section:
        type: object
      catalysts_section:
        type: object
      sentiment_section:
        type: object
      research_section:
        type: object
      risk_section:
        type: object
---

# Structure Comprehensive Report Skill

Create a comprehensive investment report JSON schema that integrates financial analysis, investment thesis, catalysts, sentiment, research consensus, and risks. Suitable for detailed investment decision-making.

## Comprehensive Report Sections

### 1. Metadata
- Report ID, date generated
- Stock symbol, company name, sector
- Current price, market cap
- Key indices and sector performance

### 2. Executive Summary (150-200 words)
- Investment recommendation (BUY/HOLD/SELL) with conviction level
- Price target and upside/downside
- Key thesis in 2-3 sentences
- Critical catalysts to monitor
- Main risk considerations

### 3. Investment Recommendation
- Current price vs price target
- Expected return (%)
- Investment horizon (6-12 months)
- Conviction level (High/Medium/Low)
- Key triggers for rating change

### 4. Financial Analysis Section
- Current valuation (PER, PBR, ROE, debt ratios)
- Quarterly trends (revenue, profit, margins)
- FY2025 earnings estimates
- Growth vs. peers comparison
- Valuation assessment (cheap/fair/expensive)

### 5. Investment Thesis Section
- Bull case (40% probability): Upside scenario and drivers
- Base case (45% probability): Expected scenario and drivers
- Bear case (15% probability): Downside scenario and risks

### 6. Catalysts Section
- Q1 Earnings (expected positive/neutral/negative impact)
- Dividend announcement (expected positive impact)
- Vietnam facility progress (medium positive)
- Regulatory/macro events (timeline and impact)
- Other key dates and milestones

### 7. Sentiment Analysis Section
- News sentiment (positive/negative/neutral distribution)
- Analyst consensus (buy/hold/sell distribution)
- Community sentiment (bullish/neutral/bearish)
- Recent sentiment shifts

### 8. Research Consensus Section
- Analyst price target range (median, mean, spread)
- Rating distribution (buy/hold/sell count)
- Key debate points among analysts
- Outlier views and rationale

### 9. Risk Assessment Section
- Execution risks (probability, impact, mitigation)
- Macro risks (recession, FX, rates)
- Competitive/operational risks
- Overall risk rating (Low/Medium/High)
- Portfolio impact (concentration, correlation)

### 10. Appendix
- Data sources and dates
- Definitions of metrics used
- Analyst and report citations

## JSON Structure Example

```json
{
  "report_id": "RPT-005930-20250412",
  "symbol": "005930",
  "company_name": "Samsung Electronics",
  "report_type": "comprehensive",
  "generated_date": "2025-04-12",
  "metadata": {
    "current_price": 65900,
    "price_currency": "KRW",
    "market_cap_usd": 340000000000,
    "sector": "Technology / Semiconductors"
  },
  "executive_summary": "Samsung Electronics is a BUY with Medium conviction on 
    margin expansion and dividend reinstatement catalysts. Q1 earnings beat 
    validates recovery thesis. We initiate coverage at ₩48,000 PT (18% upside). 
    Key risks: macro slowdown, supply chain concentration. Monitor Q2 margin 
    sustainability and dividend announcement in May.",
  "investment_recommendation": {
    "rating": "BUY",
    "conviction": "Medium",
    "current_price": 65900,
    "price_target": 78000,
    "upside_percent": 18.3,
    "time_horizon_months": 6,
    "change_triggers": [
      "Downgrade to HOLD if Q2 earnings miss consensus by >10%",
      "Upgrade to BUY (High) if dividend yield > 3% confirmed"
    ]
  },
  "financial_section": {
    "current_metrics": {
      "per": 8.5,
      "per_5yr_avg": 10.2,
      "pbr": 1.2,
      "roe": 0.123,
      "debt_to_equity": 0.65
    },
    "quarterly_trends": [
      {"period": "Q1 2025", "revenue": 18500000, "operating_profit": 2700000},
      {"period": "Q4 2024", "revenue": 17500000, "operating_profit": 2400000}
    ]
  },
  "thesis_section": {
    "bull_case": {
      "probability": 0.35,
      "summary": "Margin expansion + dividend reinstatement + strong execution",
      "upside_target": 81000,
      "key_drivers": [
        "Operating margin 17% by EOY (vs 14.5% now)",
        "Dividend yield 3%+",
        "Analyst upgrades on earnings beat"
      ]
    },
    "base_case": {
      "probability": 0.45,
      "summary": "Steady 5-7% earnings growth, fair valuation",
      "target": 73000,
      "key_drivers": ["Revenue growth 5-7%", "Margin steady at 15.5%", "PER 10x"]
    },
    "bear_case": {
      "probability": 0.20,
      "summary": "Recession + margin compression",
      "downside_target": 52720,
      "key_drivers": ["Volume -12%", "Margin compression to 12%", "PER 7.5x"]
    }
  },
  "catalysts_section": {
    "catalysts": [
      {
        "event": "Q1 Earnings",
        "date": "2025-04-14",
        "impact": "High",
        "sentiment": "Positive",
        "description": "Validate margin expansion thesis"
      },
      {
        "event": "Dividend Announcement",
        "date": "2025-05-01",
        "impact": "High",
        "sentiment": "Positive",
        "description": "Key bull case catalyst"
      }
    ]
  },
  "sentiment_section": {
    "news_sentiment": {
      "positive": 0.65,
      "neutral": 0.25,
      "negative": 0.10
    },
    "community_sentiment": "Bullish (62% positive posts)",
    "analyst_sentiment": "Buy consensus (75% of analysts)"
  },
  "research_section": {
    "target_price_stats": {
      "median": 45000,
      "mean": 44800,
      "low": 38000,
      "high": 52000,
      "analyst_count": 8
    },
    "rating_distribution": {"buy": 6, "hold": 2, "sell": 0},
    "key_debate": [
      "Growth rate assumptions (10-12% vs 5-7%)",
      "M&A probability (some analysts assume acquisition premium)"
    ]
  },
  "risk_section": {
    "overall_risk_rating": "Medium-High",
    "risks": [
      {
        "category": "Execution",
        "description": "Input cost inflation erodes margins",
        "probability": 0.35,
        "impact": "High"
      }
    ]
  }
}
```

## Quality Standards

- **Completeness**: All 10 sections present and substantive
- **Consistency**: Theses align with financial analysis; price targets flow from thesis
- **Currency**: Data points dated (Q1 2025, April 12, etc.)
- **Actionability**: Reader can make investment decision from report
- **Transparency**: Sources cited, assumptions explicit, uncertainties noted

## Error Handling

- If data incomplete: note missing data and indicate staleness
- If analysis conflicts: present both views with probabilities
- If thesis is weak: acknowledge limitations and recommend further research

## Tips

- Comprehensive reports best for active portfolio management
- Good format for quarterly review and rebalancing decisions
- Share with portfolio manager or investment committee for approval
- Use as template for consistent reporting across stocks
