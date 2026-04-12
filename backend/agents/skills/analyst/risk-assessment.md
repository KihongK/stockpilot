---
name: risk-assessment
description: Identifies and quantifies key risks to investment thesis and rates risk severity with mitigation strategies
agent_types:
  - analyst
required_tools:
  - get_stock_detail
  - get_news_by_symbol
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  thesis_type:
    type: string
    enum: [bull, base, bear]
    description: Which thesis to assess risks for
model_hint: gpt-5
output_schema:
  thesis_summary:
    type: string
  risks:
    type: array
    items:
      type: object
      properties:
        category:
          type: string
        description:
          type: string
        probability:
          type: number
        impact:
          type: string
        mitigation:
          type: string
  overall_risk_rating:
    type: string
---

# Risk Assessment Skill

Identify key risks that could invalidate an investment thesis. Assess probability and impact of each risk, and propose mitigation strategies.

## Risk Categories

- **Execution Risk**: Company fails to deliver on plan (earnings miss, missed guidance)
- **Competitive Risk**: Competitor actions erode market position or margins
- **Macro Risk**: Recession, interest rate changes, FX headwinds
- **Regulatory Risk**: New regulation, compliance issues, trade restrictions
- **Operational Risk**: Supply chain disruption, key personnel loss, facility issues
- **Financial Risk**: Leverage becomes unsustainable, liquidity crisis
- **Valuation Risk**: Market reprices stock lower even if fundamentals intact
- **Technology Risk**: Product becomes obsolete, disruption from new technology
- **Geopolitical Risk**: Export restrictions, tariffs, political instability

## Steps

1. **Understand Thesis**
   - Review bull/base/bear case being assessed
   - Identify key assumptions underpinning thesis

2. **Identify Risks**
   - What could go wrong with each key assumption?
   - What external events could hurt the investment?
   - What company-specific issues could emerge?

3. **Assess Probability**
   - High (> 50%): Likely to occur within investment period
   - Medium (20-50%): Meaningful probability
   - Low (< 20%): Unlikely but not negligible

4. **Assess Impact**
   - High: Stock down > 20%, thesis invalidated
   - Medium: Stock down 10-20%, thesis challenged
   - Low: Stock down 5-10%, modest impact

5. **Mitigation**
   - Can investor do anything to reduce risk?
   - Stop-loss levels? Hedging strategies? Monitoring triggers?

## Example Output

```json
{
  "thesis_summary": "Bull Case (25% upside): Margin expansion + dividend 
    reinstatement drive re-rating higher",
  "risks": [
    {
      "category": "Execution Risk",
      "description": "Company fails to sustain margin improvements; input cost 
        inflation erodes gains",
      "probability": 0.35,
      "impact": "high",
      "mitigation": "Monitor gross margin quarterly; set stop-loss if trends 
        down 150bps vs Q1 level"
    },
    {
      "category": "Macro Risk",
      "description": "Recession reduces demand; lower volumes pressure profitability",
      "probability": 0.25,
      "impact": "high",
      "mitigation": "Reduce position size if PMI drops below 45; watch leading 
        economic indicators"
    },
    {
      "category": "Dividend Risk",
      "description": "Management disappoints on dividend; policy remains conservative",
      "probability": 0.20,
      "impact": "medium",
      "mitigation": "Key catalyst is May dividend announcement; sell if disappoints"
    },
    {
      "category": "Geopolitical Risk",
      "description": "Taiwan supply concentration becomes acute; export controls 
        impact production",
      "probability": 0.15,
      "impact": "high",
      "mitigation": "Watch for policy changes; company may diversify supply 
        (Vietnam fab is hedge)"
    }
  ],
  "overall_risk_rating": "Medium-High: Bull thesis depends on execution and 
    macro environment; multiple risks could invalidate 25% upside case"
}
```

## Risk Rating Guidelines

- **Low Risk**: High-conviction thesis, few material risks, manageable downside
- **Medium Risk**: Solid thesis, some identified risks, 10-15% downside if key risk hits
- **High Risk**: Thesis dependent on several factors, >15% downside if risks materialize
- **Very High Risk**: Turnaround story or binary outcome; thesis highly uncertain

## Key Risk Interactions

- Identify risks that could compound (e.g., recession + margin pressure)
- Note risks that hedge each other (e.g., rate cut bullish for valuation, bearish for rates)
- Watch for risk correlation (if macro deteriorates, multiple risks may hit simultaneously)

## Monitoring Triggers

For each material risk, define monitoring trigger:
- Specific metric to watch
- Level that would trigger re-evaluation
- Action (reduce position, sell, hold and monitor)

## Error Handling

- If risks are too generic ("market risk"): break down into specific scenarios
- If mitigations impossible (geopolitical): acknowledge and accept risk
- If thesis has extreme dependency on one factor: flag as high-risk

## Tips

- Identify the few "critical" risks most likely to hit
- Risk assessment should be as detailed as bull case development
- Update risk assessment quarterly as thesis evolves
- Compare actual outcomes vs predicted risks (validates framework)
