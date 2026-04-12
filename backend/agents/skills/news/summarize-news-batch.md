---
name: summarize-news-batch
description: Summarizes multiple news articles into a coherent narrative about recent developments
agent_types:
  - news
  - analyst
required_tools: []
inputs:
  article_ids:
    type: array
    items:
      type: string
    description: List of article UUIDs to summarize
model_hint: gpt-5
output_schema:
  summary_period:
    type: string
  overall_narrative:
    type: string
  key_themes:
    type: array
    items:
      type: string
  sentiment_distribution:
    type: object
  recommended_actions:
    type: array
    items:
      type: string
---

# Summarize News Batch Skill

Synthesize multiple news articles into a coherent narrative. Creates an integrated summary rather than listing individual articles.

## Objective

Take a collection of recent news articles and distill them into a cohesive narrative that tells the story of what has happened with a company or sector during a period. Identify themes, assess overall tone, and provide actionable insights.

## Approach

1. **Read Articles**
   - Retrieve full text of each article ID
   - Extract headline, date, source, key points

2. **Identify Themes**
   - Group related articles (e.g., multiple earnings articles → "Q1 earnings beat")
   - Look for cause-and-effect relationships
   - Spot emerging narratives vs one-off events

3. **Create Narrative**
   - Start with most significant development
   - Build temporal story (what happened, then what happened next)
   - Connect events to broader business themes

4. **Assess Sentiment**
   - Count positive, negative, neutral articles
   - Identify if sentiment is shifting (early articles negative, later articles positive)

5. **Extract Actionable Insights**
   - What should investors pay attention to?
   - What are the next key dates/milestones?
   - What remains uncertain?

## Example Output

```json
{
  "summary_period": "April 1-14, 2025 (14 articles)",
  "overall_narrative": "Samsung Electronics delivered strong Q1 results with 8% 
    revenue growth and margin expansion, beating expectations. Announcement of major 
    Vietnam fab investment signals confidence in demand recovery and geographic 
    diversification. Management commentary suggests cautious optimism for 2025 
    despite ongoing macro uncertainty. New CFO appointment stabilizes leadership.",
  "key_themes": [
    "Q1 earnings beat validates operational efficiency improvements",
    "Capex discipline: Strategic investment in Vietnam facility demonstrates long-term 
      confidence while managing balance sheet",
    "Leadership stability: CFO appointment from internal ranks suggests smooth succession 
      and continuity"
  ],
  "sentiment_distribution": {
    "positive": 0.65,
    "neutral": 0.25,
    "negative": 0.10
  },
  "recommended_actions": [
    "Monitor Q2 guidance delivery; market will assess sustainability of margin gains",
    "Track Vietnam fab project milestones; $800B capex is material to 2025-2027 earnings",
    "Watch CEO commentary in next earnings call; CFO change may signal strategic shift"
  ]
}
```

## Narrative Structure

1. **Opening**: What is the headline development?
2. **Context**: What led to this situation?
3. **Key Details**: What are the material facts?
4. **Implications**: What does this mean for investors?
5. **Outlook**: What should we watch next?

## Theme Identification Tips

- Look for patterns (multiple sources reporting same story = important)
- Distinguish between company-specific and sector-wide news
- Note if narrative is evolving (early articles say X, latest articles say Y)
- Identify consensus vs outlier views

## Error Handling

- If articles are sparse (< 3): note limited sample and low confidence in narrative
- If articles span long period: break into sub-periods and note trend
- If articles conflict: present both views and flag uncertainty

## Tips

- Lead with most impactful development (usually earnings or strategy)
- Use direct quotes from articles to add credibility
- Note dates clearly so timeline is obvious
- Flag if narrative feels prematurely concluded (e.g., "story still developing")
- Distinguish between facts (reported) and speculation (commentary)
