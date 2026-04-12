---
name: synthesize-broker-views
description: Synthesizes views from multiple brokerage research reports into consensus thesis and outlier opinions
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
  consensus_view:
    type: string
  analyst_count:
    type: integer
  rating_distribution:
    type: object
  key_debate_points:
    type: array
    items:
      type: string
  outlier_views:
    type: array
    items:
      type: string
---

# Synthesize Broker Views Skill

Aggregate findings from multiple brokerage reports to identify consensus thesis, key areas of disagreement, and outlier views.

## Objective

Pull brokerage research reports for a stock, extract major themes, identify consensus and disagreements, and present a balanced view of institutional opinion.

## Steps

1. **Collect Reports**
   - Call `search_brokerage_reports(symbol)` to retrieve recent analyst reports
   - Focus on reports from past 6 months (more recent = more relevant)

2. **Extract Key Elements**
   - Rating (Buy/Hold/Sell or equivalent)
   - Price target and rationale
   - Key bull and bear points
   - Earnings estimates and growth assumptions
   - Valuation methodology

3. **Identify Consensus**
   - What do most analysts agree on? (e.g., "growth acceleration in 2025")
   - What are the shared concerns? (e.g., "margin pressure from input costs")
   - What is the consensus price target?

4. **Identify Debates**
   - On what points do analysts disagree most sharply?
   - What assumptions differ? (e.g., one analyst assumes 5% growth, another 10%)
   - Which outlier views have credible supporting logic?

5. **Rate Conviction**
   - Consensus strength: High (80%+ agree) / Medium (60-80%) / Low (< 60%)
   - Stability: Is consensus shifting from prior reports?

## Example Output

```json
{
  "consensus_view": "BUY with 12-month price target ₩45,000 (13% upside); 
    consensus around 10% EPS growth in 2025 driven by margin expansion, not topline 
    growth. All analysts expect dividend reinstatement.",
  "analyst_count": 8,
  "rating_distribution": {
    "buy": 6,
    "hold": 2,
    "sell": 0
  },
  "key_debate_points": [
    "Growth Rate: Some analysts (Goldman Sachs, JP Morgan) assume 12%+ revenue growth; 
      others (Citi, Morgan Stanley) more conservative at 5-7%",
    "Margin Ceiling: Debate on whether company can sustain 18%+ operating margin or 
      if 16% is structural level",
    "M&A Probability: Some analysts price in acquisition premium; others skeptical"
  ],
  "outlier_views": [
    "Goldman Sachs SELL (1 analyst only): Assumes aggressive competitive response 
      from Chinese players, margin collapse scenario",
    "BNP Paribas ₩52,000 target (highest): Assumes successful new market entry, 
      market share gains in premium segment"
  ]
}
```

## Consensus Strength Assessment

- **High Conviction (70%+ analyst agreement)**
  - Strong consensus supports rating
  - Thesis likely holds even if some assumptions shift

- **Medium Conviction (50-70% agreement)**
  - Consensus theme with meaningful debate
  - Rating at risk if key assumption changes

- **Low Conviction (< 50% agreement)**
  - Highly divided opinion
  - Rating is weak; look for catalyst to resolve debate

## Outlier Identification

- Identify reports that differ sharply from consensus
- Assess credibility of outlier thesis (logic vs wishful thinking)
- Note if outlier analyst has strong track record on this stock
- Watch if outlier is early (prescient) or wrong (misguided)

## Error Handling

- If few reports available (< 3): note limited analyst coverage
- If reports are very old (> 9 months): flag staleness; consensus may have shifted
- If all reports have same rating: flag potential herding behavior

## Tips

- Weight recent analyst activity over stale reports
- Note which analysts are most bullish vs bearish (identify biases)
- Check if price target vs rating mismatch reveals uncertainty (e.g., "Hold but ₩50,000 PT")
- Watch for report updates: analyst downgrade after upbeat report signals emerging concerns
