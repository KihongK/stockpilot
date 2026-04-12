---
name: extract-key-events
description: Extracts material events and news from recent stock-specific news articles
agent_types:
  - news
  - analyst
required_tools:
  - get_news_by_symbol
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  since_days:
    type: integer
    description: Number of days of news to analyze (default 7)
model_hint: gpt-5
output_schema:
  news_period:
    type: string
  total_articles:
    type: integer
  events:
    type: array
    items:
      type: object
      properties:
        category:
          type: string
        description:
          type: string
        date:
          type: string
        sentiment:
          type: string
---

# Extract Key Events Skill

Extract material events and developments from recent news articles about a specific stock. Categorize events and assess their significance.

## Objective

Query recent news for a stock symbol, identify material events that could affect valuation or operations, categorize them, and summarize the key developments of the period.

## Event Categories

- **Financial**: Earnings announcements, guidance changes, dividend decisions
- **Regulatory**: Regulatory approvals, compliance issues, government actions
- **Operational**: Plant openings, supply chain disruptions, operational milestones
- **Personnel**: CEO changes, board appointments, executive departures
- **Strategic**: M&A announcements, partnerships, product launches
- **Competitive**: Competitor actions, market share changes, competitive threats
- **Macro**: Economic data affecting sector, FX changes, market conditions

## Steps

1. **Fetch Recent News**
   - Call `get_news_by_symbol(symbol, since_days)` to retrieve articles
   - Filter to only stock-specific or company-specific news (exclude sector/market noise)

2. **Identify Events**
   - Scan headlines for event keywords (earnings, dividend, acquisition, CEO, launch, etc.)
   - Extract full text summary of each event

3. **Categorize**
   - Assign primary category to each event
   - Assess sentiment (positive, negative, neutral)
   - Rate significance (high, medium, low)

4. **Chronological Summary**
   - Order events by date (most recent first)
   - Identify causal relationships (e.g., stock drop following earnings)

## Example Output

```json
{
  "news_period": "Past 7 days (2025-04-05 to 2025-04-12)",
  "total_articles": 12,
  "events": [
    {
      "category": "Financial",
      "description": "Q1 2025 earnings: Revenue ₩18.5T (+8% YoY), Net income ₩2.1T (+5% YoY)",
      "date": "2025-04-14",
      "sentiment": "positive",
      "significance": "high"
    },
    {
      "category": "Operational",
      "description": "New fab construction in Vietnam: ₩800B investment over 3 years",
      "date": "2025-04-12",
      "sentiment": "positive",
      "significance": "high"
    },
    {
      "category": "Personnel",
      "description": "New CFO appointed: Former treasurer with 20-year company tenure",
      "date": "2025-04-10",
      "sentiment": "neutral",
      "significance": "medium"
    }
  ]
}
```

## Event Significance Scoring

- **High**: Direct catalyst affecting stock price in next 1-3 months
- **Medium**: Important update, affects business trajectory but not immediate catalyst
- **Low**: Routine announcement, sector/macro context, limited direct impact

## Error Handling

- If no events found: return empty events array and note period was uneventful
- If events are sector-wide: flag that trend affects multiple companies
- If event details are unclear: mark as "further details pending" and flag for monitoring

## Tips

- Prioritize official corporate disclosures (DART filings) as authoritative event source
- Note timing of events relative to trading activity (event → stock reaction)
- Track forward-looking statements (guidance, outlook) separately from past results
- Watch for clusters of events (multiple bad news in short period) indicating trend
