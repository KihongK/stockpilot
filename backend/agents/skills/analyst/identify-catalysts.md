---
name: identify-catalysts
description: Identifies upcoming catalysts and events that could trigger stock price movement in next 6-12 months
agent_types:
  - analyst
required_tools:
  - get_news_by_symbol
  - get_stock_detail
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  time_horizon:
    type: string
    enum: [3m, 6m, 12m]
    description: Catalyst timeframe (3mo, 6mo, or 12mo outlook)
model_hint: gpt-5
output_schema:
  symbol:
    type: string
  catalysts:
    type: array
    items:
      type: object
      properties:
        catalyst:
          type: string
        expected_date:
          type: string
        impact_direction:
          type: string
        impact_magnitude:
          type: string
        thesis_relevance:
          type: string
  catalyst_calendar:
    type: array
    items:
      type: object
  key_monitoring_dates:
    type: array
    items:
      type: string
---

# Identify Catalysts Skill

Identify key catalysts and upcoming events that could drive stock price movement over the investment period. Create a catalyst calendar to track key dates.

## Catalyst Types

- **Earnings**: Quarterly earnings announcements (typically 6 weeks post quarter-end)
- **Guidance**: Company updates financial guidance for coming period
- **Dividends**: Dividend announcement, ex-date, payment date
- **M&A**: Acquisition or merger announcements, regulatory approvals
- **Product**: New product launches, facility openings, major releases
- **Regulatory**: Regulatory approvals, compliance milestones, license renewals
- **Personnel**: CEO change, board appointments, executive departures
- **Strategic**: Strategic partnerships, joint ventures, capital allocation decisions
- **Macro Events**: Central bank decisions, tariff changes, geopolitical events affecting sector
- **Corporate Actions**: Stock splits, share buybacks, spinoffs

## Steps

1. **Identify Upcoming Events**
   - Typical earnings dates (when is next quarterly report due?)
   - Known strategic events (product launch dates, facility opening)
   - Regulatory milestones (approval timelines, compliance deadlines)
   - Macro events (Fed meetings, fiscal policy dates, sector cycles)

2. **Assess Impact Direction**
   - Positive catalyst: Likely to boost stock (good earnings, product launch)
   - Negative catalyst: Likely to hurt stock (guidance cut, regulatory issue)
   - Binary catalyst: Outcome unclear, but meaningful either way (M&A decision)

3. **Assess Impact Magnitude**
   - High: Could drive 10%+ stock movement
   - Medium: Could drive 5-10% movement
   - Low: Could drive 2-5% movement

4. **Map to Thesis**
   - Which catalysts validate bull case?
   - Which catalysts validate bear case?
   - Which catalysts are neutral to thesis?

## Example Output

```json
{
  "symbol": "005930",
  "catalysts": [
    {
      "catalyst": "Q1 2025 Earnings Announcement",
      "expected_date": "2025-04-14",
      "impact_direction": "positive",
      "impact_magnitude": "high",
      "thesis_relevance": "Key validation of margin expansion thesis; guides Q2-Q3 expectations"
    },
    {
      "catalyst": "FY2025 Dividend Announcement",
      "expected_date": "2025-05-01",
      "impact_direction": "positive",
      "impact_magnitude": "high",
      "thesis_relevance": "Critical bull case catalyst; dividend reinstatement validates capital strength"
    },
    {
      "catalyst": "Vietnam Fab Capacity Activation",
      "expected_date": "2025-Q3",
      "impact_direction": "positive",
      "impact_magnitude": "medium",
      "thesis_relevance": "Signals CEO confidence; proves execution capability on capex"
    },
    {
      "catalyst": "Q2 2025 Earnings",
      "expected_date": "2025-07-15",
      "impact_direction": "neutral",
      "impact_magnitude": "medium",
      "thesis_relevance": "Seasonal weakness typical; will assess sustainability of margin gains"
    },
    {
      "catalyst": "Potential US Tech Tariffs (Regulatory)",
      "expected_date": "2025-06-01",
      "impact_direction": "negative",
      "impact_magnitude": "medium",
      "thesis_relevance": "Bear case scenario; would pressure margins and growth assumptions"
    }
  ],
  "catalyst_calendar": [
    {
      "date": "2025-04-14",
      "catalysts": ["Q1 earnings announcement (positive, high impact)"]
    },
    {
      "date": "2025-05-01",
      "catalysts": ["Dividend announcement (positive, high impact)"]
    },
    {
      "date": "2025-06-01",
      "catalysts": ["US tariff decision potential (negative, medium impact)"]
    },
    {
      "date": "2025-07-15",
      "catalysts": ["Q2 earnings announcement (neutral, medium impact)"]
    }
  ],
  "key_monitoring_dates": [
    "2025-04-14: Q1 earnings — validate margin expansion",
    "2025-05-01: Dividend decision — bull case validation",
    "2025-06-01: US policy decision — geopolitical risk assessment",
    "2025-Q3: Vietnam fab progress — execution validation"
  ]
}
```

## Catalyst Sequencing

- **Near-term** (0-2 months): Most impactful; determine stock direction
- **Medium-term** (2-6 months): Shape thesis validation
- **Long-term** (6-12 months): Strategic milestones, business inflection points

## Catalyst Probability Assessment

- **High probability** (> 80%): Scheduled events (earnings, dividend meetings)
- **Medium probability** (40-80%): Strategic events (product launch window, M&A interest)
- **Low probability** (< 40%): Speculative (acquisition rumors, restructuring)

## Contingency Planning

For each high-impact catalyst:
- **If positive**: What's the stock reaction? Does it trigger technical levels?
- **If negative**: What's the downside risk? Can we hedge?
- **If delayed**: How does timing shift outlook?

## Mistake Avoidance

- **Over-relying on catalysts**: Fundamentals matter more; catalyst timing is uncertain
- **Missing catalysts**: Check company calendar, analyst reports, sector events
- **Catalyst surprise**: Real surprises often come from non-catalysts (sudden M&A, management scandal)

## Tips

- Build catalyst calendar as input to trading plan (size positions around key dates)
- Update catalyst calendar monthly as new events announced
- Track post-catalyst stock reaction (validate if catalyst had expected impact)
- Watch for catalyst delays; often signals management uncertainty
