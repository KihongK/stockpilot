---
name: format-citations
description: Converts a list of sources into inline Markdown citations for seamless report integration
agent_types:
  - report
  - analyst
required_tools: []
inputs:
  sources:
    type: array
    items:
      type: object
      description: Array of sources {title, url, date, author, type}
  citation_style:
    type: string
    enum: [inline, footnote, bibliography]
    description: Citation format style (default inline)
model_hint: gpt-5-mini
output_schema:
  formatted_citations:
    type: object
    properties:
      inline:
        type: string
      footnote:
        type: string
      bibliography:
        type: array
        items:
          type: string
  citation_count:
    type: integer
---

# Format Citations Skill

Convert a list of sources into properly formatted Markdown citations. Supports inline, footnote, and bibliography styles for seamless report integration.

## Citation Formats

### Inline Citations
Embed source directly in text:
```
This result was confirmed by recent research [Goldman Sachs, March 2025].
```

Best for: Reports, articles where immediate source context matters

### Footnote Citations
Use numbered footnotes linked to bibliography:
```
This result was confirmed by recent research [^1].

[^1]: Goldman Sachs, "Samsung Electronics Equity Research", March 15, 2025
```

Best for: Formal reports, academic citations

### Bibliography
Organized list at end of document:
```
## Sources

1. Goldman Sachs, "Samsung Electronics Equity Research", March 15, 2025
2. JP Morgan, "Korean Semiconductors: Q1 2025 Update", March 20, 2025
```

Best for: Research reports where readers want to see all sources at once

## Source Information Fields

- **Title**: Article or report title
- **Author/Publisher**: Analyst firm, journalist, or company name
- **Date**: Publication or filing date
- **URL**: Link to source (optional)
- **Type**: Report, News article, DART filing, Presentation, etc.

## Example Formatting

### Inline Style
```
Samsung reported Q1 revenue of ₩18.5T, up 8% YoY [Samsung DART Filing Q1 2025, April 14, 2025].
Operating margin improved 80bps to 14.5% [Goldman Sachs Equity Research, March 10, 2025].
Analyst consensus price target is ₩45,000 [JP Morgan Korea Equity, March 20, 2025].
```

### Footnote Style
```
Samsung reported Q1 revenue of ₩18.5T, up 8% YoY [^1]. Operating margin 
improved 80bps to 14.5% [^2]. Analyst consensus price target is ₩45,000 [^3].

[^1]: Samsung Electronics, Q1 2025 Earnings Report (DART Filing), April 14, 2025
[^2]: Goldman Sachs, "Samsung Electronics Equity Research: Strong Turnaround", 
      March 10, 2025
[^3]: JP Morgan, "Korean Semiconductors Q1 Update: Positive Momentum", 
      March 20, 2025
```

### Bibliography Style
```
## Sources

Goldman Sachs (March 10, 2025). "Samsung Electronics Equity Research: Strong Turnaround". 
Equity Research Report.

JP Morgan (March 20, 2025). "Korean Semiconductors Q1 Update: Positive Momentum". 
Equity Research Report.

Samsung Electronics (April 14, 2025). "Q1 2025 Earnings Report". 
DART Filing.
```

## Source Type Conventions

- **Analyst Reports**: Author (Firm), Date, "Title"
- **News Articles**: Author, Publication, Date, "Title"
- **Corporate Disclosures**: Company Name, Date, "Document Type"
- **Academic**: Author, Year, "Title", Journal

## Citation Best Practices

1. **Consistency**: Use same format throughout report
2. **Clarity**: Include enough info to find source again
3. **Precision**: Include exact date, not "March 2025" if possible
4. **Verification**: Ensure URLs work and information matches
5. **Attribution**: Always credit original source

## Common Citation Mistakes to Avoid

- ❌ Missing dates (readers can't assess recency)
- ❌ Vague attributions ("Some analysts say")
- ❌ Inconsistent formatting (mix of styles)
- ❌ Dead links or incorrect URLs
- ❌ Omitting analyst names (all reports matter equally)

## Steps to Format Citations

1. **Collect Source Info**
   - Gather title, author, date, URL for each source
   - Verify information is accurate

2. **Choose Style**
   - Inline: Common, readable (best for 5-10 sources)
   - Footnote: Formal, academic (works for many sources)
   - Bibliography: Clean, organized (best for 10+ sources)

3. **Format Each Citation**
   - Apply chosen format consistently
   - Double-check spelling and dates

4. **Integrate into Report**
   - Place citations near referenced information
   - For footnotes/bibliography, group at end

## Example Full Text with Citations

```markdown
## Financial Analysis

Samsung Electronics delivered strong Q1 results with revenue of ₩18.5T, 
representing 8% year-over-year growth [Samsung DART Filing, April 14, 2025]. 
Operating margin improved significantly to 14.5%, an 80 basis point increase 
compared to the prior quarter, signaling improved operational efficiency 
[Goldman Sachs Equity Research, March 10, 2025].

The margin expansion was driven by cost discipline and operational leverage, 
according to management commentary [Samsung DART Filing, April 14, 2025]. 
Analyst consensus expects continued margin improvement throughout 2025, with 
operating margin potentially reaching 16-17% by year-end [Citi Research, 
March 25, 2025].

Current consensus price target among analysts is ₩45,000, with a range from 
₩38,000 to ₩52,000 [JP Morgan Equity Research, March 20, 2025; Goldman Sachs 
Equity Research, March 10, 2025]. Buy/Hold/Sell rating distribution is 6/2/0, 
indicating strong analyst support [Consensus data, April 2025].
```

## Tool Limitations

- Does not validate URLs
- Does not extract text automatically (must be provided)
- Does not enforce specific citation standards (APA, MLA, Chicago, etc.)

## Tips

- For reports, inline style is usually best (minimal distraction)
- For research papers, footnotes/bibliography are more formal
- Always include dates (crucial for recency assessment)
- Link to original sources when possible
- Update citations if data is later corrected
