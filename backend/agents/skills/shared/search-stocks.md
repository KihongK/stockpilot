---
name: search-stocks
description: Searches for stocks by symbol, company name, or sector to identify relevant investment opportunities
agent_types:
  - financial
  - news
  - analyst
required_tools:
  - search_stocks
inputs:
  query:
    type: string
    description: Search query (symbol, company name, or sector)
  market:
    type: string
    enum: [kospi, kosdaq, all]
    description: Market to search (KOSPI, KOSDAQ, or both)
  limit:
    type: integer
    description: Max results to return (default 10)
model_hint: gpt-5-mini
output_schema:
  query:
    type: string
  results:
    type: array
    items:
      type: object
      properties:
        symbol:
          type: string
        company_name:
          type: string
        market:
          type: string
        sector:
          type: string
        market_cap:
          type: number
  result_count:
    type: integer
---

# Search Stocks Skill

Search for stocks by symbol, company name, or sector to identify investment opportunities and research targets.

## Search Query Types

- **Symbol Search**: "005930" → Samsung Electronics
- **Company Search**: "Samsung" → Samsung Electronics and subsidiaries
- **Sector Search**: "Semiconductors" → All semiconductor stocks
- **Industry Group**: "Banks", "Chemicals", "Retail"
- **Multi-criteria**: "Large-cap Technology" (optional filters)

## Search Steps

1. **Parse Query**
   - Identify search type: symbol, company name, or sector
   - Extract market preference (KOSPI, KOSDAQ, or both)

2. **Execute Search**
   - Call `search_stocks(query, market, limit)` to find matching stocks
   - Results ranked by relevance (exact symbol match > company name > sector)

3. **Return Results**
   - For each match: symbol, company name, market, sector, market cap
   - Include result count to show search scope

## Result Fields

- **Symbol**: Ticker symbol (e.g., 005930 for Samsung)
- **Company Name**: Full official company name
- **Market**: KOSPI (main board) vs KOSDAQ (secondary)
- **Sector**: Industry classification
- **Market Cap**: Company market capitalization in USD

## Example Queries & Results

```
Query: "Samsung"
Results:
- Symbol: 005930 | Company: Samsung Electronics | Market: KOSPI | Sector: Technology
- Symbol: 006400 | Company: Samsung SDI | Market: KOSPI | Sector: Materials
- Symbol: 000810 | Company: Samsung Futures | Market: KOSPI | Sector: Financials

Query: "Semiconductors"
Results:
- Symbol: 005930 | Company: Samsung Electronics | Market: KOSPI | Sector: Semiconductors
- Symbol: 000660 | Company: SK Hynix | Market: KOSPI | Sector: Semiconductors
- Symbol: 095570 | Company: AeT Technologies | Market: KOSDAQ | Sector: Semiconductors
... (10 results total)

Query: "005930"
Results:
- Symbol: 005930 | Company: Samsung Electronics | Market: KOSPI | Sector: Technology
```

## Use Cases

- **Sector Research**: Search "Semiconductors" to identify all semiconductor stocks for comparative analysis
- **Competitor Analysis**: Search "Banks" to find peer group for valuation comparison
- **Portfolio Building**: Search for stocks meeting criteria (e.g., "High dividend" if filterable)
- **News Monitoring**: Search ticker to ensure you're tracking relevant company

## Search Quality Notes

- Exact symbol match is most reliable (e.g., "005930" vs "Samsung")
- Sector searches may return many results (use limit parameter)
- Company name searches may match partial names (e.g., "SK" returns "SK Hynix", "SK Innovation", etc.)
- Market parameter filters scope (KOSPI = large-cap, KOSDAQ = smaller-cap/growth)

## Error Handling

- If no results found: search may be too specific; try broader terms
- If too many results: narrow search (add sector or market filter) or increase limit
- If symbol not found: verify ticker format (should be 6 digits for Korean stocks)

## Tips

- Use exact symbol for most reliable results
- Combine sector + market filter for focused search (e.g., "Semiconductors" + KOSPI)
- Check market cap to understand company size relative to sector
- Use search as starting point for deeper research
