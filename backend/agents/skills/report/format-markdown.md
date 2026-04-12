---
name: format-markdown
description: Converts structured report data (JSON) into polished Markdown format for human consumption
agent_types:
  - report
required_tools: []
inputs:
  report_json:
    type: object
    description: Structured report object containing all analysis sections
  template_type:
    type: string
    enum: [comprehensive, financial, summary]
    description: Report template style
model_hint: gpt-5
output_schema:
  markdown:
    type: string
  word_count:
    type: integer
  readability_score:
    type: number
---

# Format Markdown Skill

Convert structured report data (JSON) into polished, reader-friendly Markdown format. Organize content for maximum scannability and impact.

## Markdown Formatting Principles

### Headers Hierarchy
```
# Level 1: Report Title
## Level 2: Major Sections
### Level 3: Subsections
#### Level 4: Details
```

### Emphasis & Visual Hierarchy
- **Bold**: Key metrics, recommendations, important findings
- *Italic*: Assumptions, caveats, secondary points
- `Code blocks`: Financial formulas, data samples
- **Bullet points**: Lists, key drivers, risks
- **Numbered lists**: Sequential steps, processes

### Tables
Use for:
- Comparative metrics (current vs. peers, vs. history)
- Financial projections and scenarios
- Catalyst calendar
- Risk assessment matrix

## Template Variations

### Comprehensive Report Markdown

```markdown
# Investment Report: [Company] ([Symbol])

**Generated**: [Date] | **Rating**: [BUY/HOLD/SELL] | **PT**: [₩X] | **Conviction**: [High/Med/Low]

---

## Executive Summary

[150-200 word overview with key thesis, rating, price target, and main catalysts]

---

## Investment Recommendation

| Metric | Value |
|--------|-------|
| Current Price | ₩65,900 |
| Price Target | ₩78,000 |
| Upside/Downside | +18% |
| Rating | **BUY** (Medium) |
| Time Horizon | 6 months |

**Key Triggers for Re-rating**:
- Downgrade to HOLD if Q2 earnings miss > 10%
- Upgrade to BUY (High) if dividend > 3%

---

## Investment Thesis

### Bull Case (35% Probability)

Margin expansion + dividend reinstatement drive 25% upside. Key drivers:
- Operating margin improves 17% by EOY
- Dividend yield reaches 3%+
- Analyst upgrades follow earnings beat

**Upside Target**: ₩81,000

### Base Case (45% Probability)

Steady 5-7% earnings growth on moderate revenue growth. Valuation holds fair.

**Base Target**: ₩73,000

### Bear Case (20% Probability)

Recession triggers volume decline and margin compression. Stock re-rates lower.

**Downside Target**: ₩52,720

---

## Financial Analysis

### Current Valuation

| Metric | Current | 5Yr Avg | Assessment |
|--------|---------|---------|------------|
| PER | 8.5x | 10.2x | 17% discount |
| PBR | 1.2x | 1.5x | Attractive |
| Dividend Yield | 2.1% | 2.8% | Below average |
| ROE | 12.3% | 11.8% | Strong |

**Verdict**: Stock trading at attractive valuation; multiple expansion likely if execution delivers.

### Recent Trends

**Q1 2025 Results**:
- Revenue: ₩18.5T (+8% YoY)
- Operating Profit: ₩2.7T (+12% YoY)
- Net Income: ₩2.1T (+5% YoY)
- Operating Margin: 14.5% (+80bps)

**Trend Assessment**: Positive acceleration in profitability; margin improvement validates efficiency drive.

---

## Catalysts (6-Month View)

| Catalyst | Date | Impact | Sentiment |
|----------|------|--------|-----------|
| Q1 Earnings | 2025-04-14 | High | Positive |
| Dividend Announcement | 2025-05-01 | High | Positive |
| Vietnam Facility Progress | 2025-Q3 | Medium | Positive |
| US Tariff Decision | 2025-06-01 | Medium | Negative |

**Key Monitoring**: Dividend announcement in May is critical bull case catalyst. Quarterly margin sustainability is validation point.

---

## Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|-----------|
| Input Cost Inflation | 35% | High | Monitor gross margin |
| Macro Recession | 25% | High | Watch leading indicators |
| Dividend Disappointment | 20% | Medium | May announcement key |
| Supply Chain Risk | 15% | High | Vietnam fab is hedge |

**Overall Risk Rating**: Medium-High. Multiple execution dependencies; macro sensitivity.

---

## Market Context

- **Sector**: Technology / Semiconductors (KOSPI Tech Index +12% YTD)
- **Competitive Position**: Market leader in memory chips; facing pricing pressure from Chinese competitors
- **Macro Environment**: Strong earnings but caution on demand outlook; rate environment supportive

---

## Analyst Notes

- Coverage: 8 analysts (6 BUY, 2 HOLD, 0 SELL)
- Consensus PT: ₩45,000 (median) vs. our ₩78,000
- Consensus rating: BUY (75% of analysts)
- Key debate: Growth assumptions differ (10-12% bull vs. 5-7% bear); M&A probability varies
- Report date range: Feb-Mar 2025 (relatively recent)

---

## Data Sources & Definitions

- Financial data: DART filings and company guidance
- Consensus estimates: Bloomberg consensus as of April 12, 2025
- Analyst reports: Goldman Sachs, JP Morgan, Citi, Morgan Stanley, UBS, Nomura, CLSA, BNP Paribas
- Market data: Yahoo Finance, Bloomberg

**Generated by**: StockPilot Investment Analysis System
```

## Financial-Only Report Markdown

Shorter format (2-3 pages):
- Current valuation metrics (PER, PBR, FCF yield)
- Profitability trends and forecasts
- Quality assessment
- DCF and relative valuation
- Key financial risks
- Investment decision table

## Summary Report Markdown

Minimal format (1 page):
- Executive summary
- Key metrics and ratios
- Investment recommendation
- Top 3 catalysts
- Top 3 risks

## Formatting Best Practices

1. **Scannability First**
   - Use headers liberally (every 200-300 words)
   - Start sections with summary bullets
   - Use tables for comparisons
   - Avoid dense paragraphs

2. **Data Visualization**
   - Use tables for metrics (more scannable than prose)
   - Use bold for key numbers (PER, PT, growth rates)
   - Use italics for assumptions (may not hold)

3. **Navigation**
   - Table of contents for long reports
   - Clear section breaks
   - Executive summary upfront

4. **Citation & Transparency**
   - Cite sources: [Goldman Sachs, March 2025]
   - Date all metrics: "As of April 12, 2025"
   - Note assumptions: "Assumes 5% revenue growth"

## Quality Checklist

- [ ] Headers are descriptive and hierarchical
- [ ] All numbers include dates (no ambiguity)
- [ ] Key metrics bolded for emphasis
- [ ] Tables used for comparisons
- [ ] Bullet points break up dense text
- [ ] Visually balanced (not wall of text)
- [ ] Professional tone and grammar
- [ ] Sources cited and dated
- [ ] Report is scannable (reader can skim in 2 min)

## Error Handling

- If JSON data incomplete: use [DATA NOT AVAILABLE] placeholder
- If metrics conflict: present both with sources and explanation
- If formatting breaks: simplify template

## Tips

- Format as you write (don't save formatting for end)
- Read report aloud to catch tone issues
- Leave white space; don't cram text
- Use consistent formatting (all bolded metrics same style)
- Test readability on mobile (markdown should be mobile-friendly)
