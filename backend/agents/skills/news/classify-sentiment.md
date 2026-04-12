---
name: classify-sentiment
description: Classifies news article sentiment (positive, negative, neutral) with confidence scores and key sentiment drivers
agent_types:
  - news
  - analyst
required_tools: []
inputs:
  article_text:
    type: string
    description: Full text of the news article to analyze
model_hint: gpt-5
output_schema:
  sentiment:
    type: string
    enum: [positive, negative, neutral]
  confidence:
    type: number
    description: Confidence score 0.0 to 1.0
  key_drivers:
    type: array
    items:
      type: string
  company_mentions:
    type: array
    items:
      type: string
  impact_assessment:
    type: string
    enum: [high, medium, low]
---

# Classify Sentiment Skill

Analyze news article text to determine sentiment (positive, negative, neutral) toward a company or stock with confidence scores.

## Objective

Parse news article text to extract and classify the overall sentiment toward a company or sector. Identify key phrases driving sentiment and assess impact level (high/medium/low).

## Sentiment Definitions

- **Positive** (0.7-1.0): Good news including earnings beats, analyst upgrades, product wins, strategic deals, regulatory approvals, management strengths
- **Neutral** (0.4-0.6): Balanced reporting, mixed signals, routine updates, no clear directional bias
- **Negative** (0.0-0.3): Bad news including earnings misses, analyst downgrades, regulatory penalties, competitive threats, management departures

## Steps

1. **Parse Article Text**
   - Extract headline (often strongest sentiment signal)
   - Identify main topic and narrative
   - Flag explicit sentiment markers (e.g., "exceeded expectations", "risk of decline")

2. **Identify Key Phrases**
   - Extract bullish phrases (beat, growth, upgrade, expansion, strength)
   - Extract bearish phrases (miss, decline, downgrade, challenge, weakness)
   - Note hedging language ("may", "could", "risk") indicating uncertainty

3. **Classify Overall Sentiment**
   - Weight headline sentiment at 40%, body content at 60%
   - Account for context: "stock down 5%" in positive earnings article is still positive

4. **Confidence Scoring**
   - High confidence (0.8+): Clear sentiment, strong language
   - Medium confidence (0.6-0.8): Mixed signals but overall direction clear
   - Low confidence (0.4-0.6): Heavily hedged or conflicting signals

5. **Impact Assessment**
   - High impact: Catalysts affecting near-term price (earnings, guidance, M&A, personnel changes)
   - Medium impact: Sector-level news affecting valuation (regulatory, macro)
   - Low impact: Commentary, analyst notes, routine updates

## Example Output

```json
{
  "sentiment": "positive",
  "confidence": 0.82,
  "key_drivers": [
    "Earnings beat: +12% revenue YoY, +300bps margin expansion",
    "Raised FY2025 guidance: 8% EPS growth expected",
    "New product launch: Market entry into adjacent category"
  ],
  "company_mentions": ["Samsung Electronics", "Q1 2025", "semiconductor"],
  "impact_assessment": "high"
}
```

## Sentiment Markers

### Positive Signals
- Earnings beat / guidance raise / analyst upgrade
- "Strong", "better-than-expected", "momentum"
- New market, product launch, M&A deal
- Management credibility, execution track record
- Cost discipline, operational efficiency

### Negative Signals
- Earnings miss / guidance cut / analyst downgrade
- "Weak", "disappointing", "concerns"
- Market share loss, competitive pressure
- Regulatory issues, compliance problems
- Rising costs, margin pressure

### Neutral/Hedging
- "May", "could", "potentially", "risks"
- "Analyst expects" (not definitive)
- Sector trends affecting multiple companies
- Routine operational updates

## Error Handling

- If article is paywalled: base sentiment on headline and available excerpt
- If article mentions company only tangentially: flag low relevance
- If sentiment is highly mixed: provide both positive and negative drivers, default to neutral

## Tips

- Account for context: "Stock down 5%" with great earnings is bullish
- Distinguish between company-specific news and sector/macro news
- Weight recent articles higher (news sentiment fades over time)
- Consider source credibility: official disclosure > major media > blogs
