---
name: extract-dart-summary
description: Extracts and summarizes key financial information from DART (Korean Securities Commission) filings
agent_types:
  - financial
  - analyst
required_tools:
  - get_financials
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  fiscal_year:
    type: integer
    description: Year of filing (e.g., 2024)
  fiscal_quarter:
    type: string
    enum: [Q1, Q2, Q3, Q4]
    description: Quarter of filing
model_hint: gpt-5
output_schema:
  filing_date:
    type: string
  document_type:
    type: string
  key_metrics:
    type: object
  management_notes:
    type: array
    items:
      type: string
  risks_mentioned:
    type: array
    items:
      type: string
---

# Extract DART Summary Skill

Extract and summarize key financial and management information from DART (Korean Securities Commission) official filings. DART filings are the most authoritative source for Korean stock information.

## Objective

Parse DART filings (quarterly reports, earnings announcements, corporate disclosures) to extract key financial metrics, management commentary, forward guidance, and disclosed risks. This provides an official, audited source of information.

## Steps

1. **Identify Filing**
   - Determine filing type (Quarterly Report, Semi-Annual, Annual, Special Disclosure)
   - Retrieve filing date and filing document ID

2. **Extract Financial Metrics**
   - Revenue, operating profit, net income
   - Balance sheet items: total assets, liabilities, equity
   - Cash flow items: operating, investing, financing cash flows
   - Per-share metrics: EPS, book value per share, dividend per share

3. **Extract Management Commentary**
   - Management discussion & analysis (MD&A)
   - Operational updates and business segment performance
   - Forward-looking statements and guidance
   - Material events or changes in business

4. **Identify Risk Disclosures**
   - Regulatory risks, compliance issues
   - Market risks, competitive threats
   - Operational risks, supply chain issues
   - Financial risks, leverage concerns

5. **Summarization**
   - Create concise summary of key takeaways
   - Flag any surprises or deviations from expectations
   - Note any forward guidance provided

## Example Output

```json
{
  "filing_date": "2025-04-14",
  "document_type": "Q1 2025 Earnings Report",
  "key_metrics": {
    "revenue": 18500000,
    "operating_profit": 2700000,
    "net_income": 2100000,
    "eps": 5200
  },
  "management_notes": [
    "Semiconductor demand remains below expectations in Q1; cautious Q2 outlook",
    "Operating margin improved 80bps vs prior quarter due to cost optimization",
    "Capital expenditure guidance increased 12% for 2025; investing in next-gen capacity"
  ],
  "risks_mentioned": [
    "Export controls on advanced chips; regulatory risk in key markets",
    "Currency headwinds; won weakness may ease cost pressures",
    "Intensifying competition in memory chip market from Chinese players"
  ]
}
```

## Key Focus Areas

- **Official Status**: DART is the only official Korean stock disclosure source
- **Audit Quality**: Annual reports are audited; quarterly reports are unaudited but official
- **Timing**: DART filings must be disclosed within statutory deadlines (affects reliability)
- **Language**: Typically in Korean; translations may be available

## Error Handling

- If filing is not yet published: indicate expected publication date and fallback to prior quarter
- If filing is incomplete or preliminary: clearly note this limitation
- If data conflicts with market data: flag discrepancy and verify source

## Tips

- Always prioritize DART official filings over media reports or analyst estimates
- Note if management guidance differs from analyst consensus
- Flag any material changes in accounting methods or one-time items
- Check whether dividend was approved and when payment is expected
