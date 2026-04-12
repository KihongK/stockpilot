---
name: search-rag-reports
description: Searches brokerage reports using semantic RAG (Retrieval-Augmented Generation) to find relevant insights
agent_types:
  - research
  - analyst
required_tools:
  - search_brokerage_reports
inputs:
  query:
    type: string
    description: Semantic search query (e.g., "supply chain risks", "margin outlook")
  symbol:
    type: string
    description: Stock symbol to constrain search (optional)
model_hint: gpt-5
output_schema:
  query:
    type: string
  results:
    type: array
    items:
      type: object
      properties:
        source:
          type: string
        excerpt:
          type: string
        relevance_score:
          type: number
        date:
          type: string
  synthesis:
    type: string
---

# Search RAG Reports Skill

Use semantic search over brokerage reports (RAG) to find relevant analyst insights on specific topics or questions.

## Objective

Query brokerage reports using natural language to find relevant analyst commentary on specific topics. Useful for research questions like "What are analyst concerns about supply chain?" or "How are analysts viewing the dividend policy?"

## Search Query Types

- **Topical**: "What do analysts say about competition from Chinese players?"
- **Metric-Focused**: "What are consensus revenue growth expectations for 2025?"
- **Risk-Focused**: "What regulatory risks do analysts identify?"
- **Catalyst-Focused**: "When do analysts expect the new product launch?"
- **Valuation-Focused**: "What valuation methodology are analysts using?"

## Steps

1. **Formulate Query**
   - Convert question into semantic search terms
   - Focus on key concepts (not full sentence)
   - Examples: "supply chain disruption", "dividend policy change", "acquisition likelihood"

2. **Search Reports**
   - Call `search_brokerage_reports(symbol, query)` to retrieve relevant excerpts
   - Results ranked by relevance score

3. **Assess Results**
   - Review top results for relevance
   - Note which analysts address this topic
   - Identify consensus vs divergent views

4. **Synthesize Findings**
   - What do analysts generally think about this topic?
   - Are there outlier views?
   - What is the key disagreement (if any)?

## Example Output

```json
{
  "query": "supply chain risks semiconductor",
  "results": [
    {
      "source": "Goldman Sachs, Feb 2025",
      "excerpt": "Samsung faces supply chain concentration risk in key 
        materials; 40% sourcing from Taiwan represents geopolitical vulnerability. 
        We recommend 500bps risk discount until diversification plan announced.",
      "relevance_score": 0.92,
      "date": "2025-02-15"
    },
    {
      "source": "JP Morgan, March 2025",
      "excerpt": "Company has proactively diversified material suppliers across 
        South Korea, Japan, and emerging suppliers. Supply chain risk is overblown; 
        we see opportunity as market reprices this risk lower.",
      "relevance_score": 0.88,
      "date": "2025-03-10"
    }
  ],
  "synthesis": "Analyst opinion is divided on supply chain risk severity. Goldman 
    Sachs highlights Taiwan concentration as material geopolitical risk requiring 
    premium discount. JP Morgan argues company has proactively mitigated this through 
    diversification, and market may be overestimating risk. Recent company disclosures 
    will likely resolve this debate."
}
```

## Search Effectiveness Tips

- Use specific industry terminology (not overly general)
- Combine multiple search terms if initial results are sparse
- Look at date of reports (older reports may reflect stale concerns)
- Note if certain analysts specialize in topic (e.g., one analyst always discusses ESG)

## Synthesis Best Practices

- Lead with consensus theme if one exists
- Highlight sharp disagreements and their underlying assumptions
- Note if topic is new concern (not discussed in older reports) or long-standing
- Flag if analyst views align with recent company disclosures or diverge

## Error Handling

- If search returns no relevant results: query may be too specific; try broader terms
- If results seem irrelevant: refine search query with more specific keywords
- If results are old: note that analyst consensus may have shifted

## Tips

- Use RAG search for deep research questions requiring evidence from analyst reports
- Good for validating or challenging assumptions
- Useful for finding dissenting views on consensus topics
- Can uncover emerging concerns before they become mainstream
