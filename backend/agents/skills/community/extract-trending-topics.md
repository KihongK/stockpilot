---
name: extract-trending-topics
description: Extracts trending topics and discussion themes from recent community posts about a stock
agent_types:
  - community
  - analyst
required_tools: []
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  since_days:
    type: integer
    description: Number of days to analyze (default 3-7 days)
model_hint: gpt-5-mini
output_schema:
  analysis_period:
    type: string
  trending_topics:
    type: array
    items:
      type: object
      properties:
        topic:
          type: string
        post_count:
          type: integer
        sentiment:
          type: string
        momentum:
          type: string
  emerging_themes:
    type: array
    items:
      type: string
  sentiment_momentum:
    type: string
---

# Extract Trending Topics Skill

Identify trending topics and emerging themes in community discussions. Useful for spotting retail investor sentiment shifts and early warning signals.

## Objective

Scan recent community posts, identify the most discussed topics, assess sentiment around each topic, and spot trends in what the community is focusing on.

## Topic Categories

- **Earnings-Related**: Earnings date, expectations, guidance changes, guidance beats/misses
- **Valuation**: PER, dividend yield, price targets, relative valuation vs peers
- **Catalysts**: Product launches, facility openings, executive changes, M&A rumors
- **Sector Trends**: Competitive threats, industry dynamics, macro headwinds
- **Technicals**: Chart patterns, support/resistance, trading volumes
- **Rumors**: M&A speculation, strategic partnerships, leadership changes (unconfirmed)
- **Dividend**: Dividend policy, payout ratio, special dividends

## Steps

1. **Collect Recent Posts**
   - Retrieve posts from past N days (3-7 day window typical)
   - Filter to stock-specific discussions

2. **Identify Topics**
   - Extract key noun phrases (earnings beat, dividend policy, Vietnam fab)
   - Group posts by topic

3. **Count and Rank**
   - Rank topics by post frequency
   - Top 5-10 topics are "trending"

4. **Assess Sentiment Per Topic**
   - For each trending topic, what is the sentiment?
   - Are people optimistic or concerned about this topic?

5. **Track Momentum**
   - Is discussion of this topic growing or fading?
   - New topic (just emerging) vs established topic

## Example Output

```json
{
  "analysis_period": "April 8-14, 2025 (7 days)",
  "trending_topics": [
    {
      "topic": "Q1 Earnings Beat",
      "post_count": 23,
      "sentiment": "positive",
      "momentum": "Peak and fading",
      "summary": "Majority positive on earnings beat; discusses sustainability of margin improvements"
    },
    {
      "topic": "Vietnam Fab Investment",
      "post_count": 18,
      "sentiment": "mixed",
      "momentum": "Growing",
      "summary": "Bullish on confidence signal; bearish on capex impact on near-term earnings"
    },
    {
      "topic": "Dividend Reinstatement",
      "post_count": 15,
      "sentiment": "positive",
      "momentum": "Steady",
      "summary": "Optimism management will announce dividend based on cash generation"
    },
    {
      "topic": "Supply Chain Risk",
      "post_count": 8,
      "sentiment": "negative",
      "momentum": "Emerging",
      "summary": "New concern: posts citing Goldman Sachs report on Taiwan supply concentration"
    },
    {
      "topic": "Technical Resistance",
      "post_count": 12,
      "sentiment": "neutral",
      "momentum": "Stable",
      "summary": "Technical traders noting ₩67K resistance level; low-conviction trading discussion"
    }
  ],
  "emerging_themes": [
    "Supply chain geopolitical risk becoming mainstream retail concern",
    "Dividend policy clarity needed; investors expecting management update",
    "Vietnam capex viewed as both strategic confidence and near-term earnings drag"
  ],
  "sentiment_momentum": "Positive sentiment gaining strength; majority focus positive (earnings, dividend)"
}
```

## Momentum Assessment

- **Peak and fading**: Topic hot but declining (e.g., post-earnings discussion)
- **Growing**: Topic gaining traction (early emerging concern)
- **Stable**: Consistent discussion volume (established debate)
- **Emerging**: New topic, low volume but growing (early warning signal)

## Topic Quality Assessment

- **High Quality Topics**: Based on official disclosure, analyst research, data
- **Speculative Topics**: Rumors, M&A speculation, unconfirmed reports
- **Noise Topics**: Price speculation, technical trading chatter

## Emerging Signal Detection

Watch for emerging topics that may signal:
- **Early Warning**: Supply chain concern, regulatory risk, competitive threat (before mainstream)
- **Positive Catalyst Anticipation**: Dividend expectation, product launch anticipation
- **Sentiment Shift**: Topic sentiment changing sharply (e.g., optimism to concern)

## Error Handling

- If post volume is low: note that trending is based on small sample
- If time period is too long: segment into sub-periods to show evolution
- If most posts are speculative: flag quality issue with community sentiment

## Tips

- Trending topics are leading indicators of sentiment shifts; monitor closely
- Emerging topics may identify risks/opportunities before mainstream
- Compare community trending topics with analyst focus (alignment or divergence?)
- Watch for "sudden intensity" shift (quiet topic becomes hot = something changed)
