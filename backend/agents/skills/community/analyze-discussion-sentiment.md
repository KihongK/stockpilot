---
name: analyze-discussion-sentiment
description: Analyzes sentiment from community discussion posts about a stock to gauge retail investor mood
agent_types:
  - community
  - analyst
required_tools: []
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  posts:
    type: array
    items:
      type: object
      description: Array of discussion posts {text, author, timestamp}
model_hint: gpt-5-mini
output_schema:
  analysis_period:
    type: string
  total_posts:
    type: integer
  sentiment_distribution:
    type: object
  engagement_level:
    type: string
  dominant_mood:
    type: string
  key_concerns:
    type: array
    items:
      type: string
  key_optimism:
    type: array
    items:
      type: string
---

# Analyze Discussion Sentiment Skill

Analyze sentiment from community discussion posts (forums, SNS) to gauge retail investor mood and identify key topics of concern or optimism.

## Objective

Parse community discussion posts about a stock, classify sentiment of each post, identify dominant themes, and assess overall community mood.

## Analysis Steps

1. **Sentiment Classification**
   - Read each post
   - Classify sentiment: Bullish / Neutral / Bearish
   - Note confidence (strong conviction vs casual mention)

2. **Theme Extraction**
   - What are people talking about most?
   - Common topics: earnings, valuation, sector trends, technical analysis, dividend
   - Separate fact-based discussion from speculation/rumors

3. **Engagement Assessment**
   - Post frequency (high volume = strong interest)
   - Tone intensity (casual discussion vs heated debate)
   - Consensus or diversity of opinion

4. **Red Flags and Green Flags**
   - Red: Heavy rumors, conspiracy theories, personal attacks (quality issues)
   - Green: Substantive discussion, citing data, constructive debate

## Example Output

```json
{
  "analysis_period": "April 1-10, 2025 (sample period)",
  "total_posts": 47,
  "sentiment_distribution": {
    "bullish": 0.62,
    "neutral": 0.23,
    "bearish": 0.15
  },
  "engagement_level": "High",
  "dominant_mood": "Cautiously optimistic with recent earnings beat",
  "key_concerns": [
    "Sustainability of margin improvement beyond Q1",
    "Will company actually increase dividend or is guidance soft?",
    "Sector headwinds from Chinese competition; Samsung exposed?"
  ],
  "key_optimism": [
    "Earnings beat validates management execution capability",
    "Vietnam fab investment signals confidence; creates jobs domestically",
    "Dividend reinstatement would make stock attractive at current valuation"
  ]
}
```

## Sentiment Scoring Approach

- **Bullish Posts**: Praise for fundamentals, optimism about catalysts, buying signals
- **Neutral Posts**: Information sharing, balanced views, wait-and-see attitude
- **Bearish Posts**: Concerns about headwinds, valuation worries, selling signals

- **High Conviction**: Strong language, detailed reasoning
- **Low Conviction**: Tentative phrasing, speculation, "I think but not sure"

## Theme Analysis

Common themes to track:
- **Fundamental** (earnings, margins, growth)
- **Valuation** (PER, dividend yield attractiveness)
- **Catalysts** (upcoming events, product launches)
- **Sector** (competitive position, industry trends)
- **Macro** (interest rates, FX, recession fears)

## Engagement Quality Assessment

- **High Quality**: References to data, DART filings, analyst reports
- **Medium Quality**: Mix of analysis and speculation
- **Low Quality**: Rumors, price speculation, emotional appeals

## Error Handling

- If post volume is very low (< 10): note that sample is small, sentiment unreliable
- If posts are very old: flag staleness; sentiment likely outdated post-earnings
- If community is known to be heavily retail/emotional: discount pure sentiment

## Tips

- Remember: retail sentiment is forward-looking but often emotional
- Track how sentiment shifts post-earnings (do bullish predictions come true?)
- Watch for consensus shifts (everyone suddenly bearish = potential reversal signal)
- Distinguish between informed retail investors and pure speculators
