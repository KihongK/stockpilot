---
name: generate-investment-thesis
description: Generates bull, base, and bear case investment theses integrating fundamental, sentiment, and research analysis
agent_types:
  - analyst
required_tools: []
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
model_hint: gpt-5
output_schema:
  bull_case:
    type: object
    properties:
      thesis:
        type: string
      key_drivers:
        type: array
        items:
          type: string
      probability:
        type: number
      upside_target:
        type: number
  base_case:
    type: object
    properties:
      thesis:
        type: string
      key_drivers:
        type: array
  bear_case:
    type: object
    properties:
      thesis:
        type: string
      key_drivers:
        type: array
      probability:
        type: number
      downside_target:
        type: number
---

# Generate Investment Thesis Skill

Create bull, base, and bear case investment theses by synthesizing financial analysis, analyst consensus, sentiment, and news. Each thesis should be complete, internally consistent, and defensible.

## Thesis Development Framework

### Bull Case (30-40% probability)
**What needs to happen**: Identify the upside scenario
- Key assumptions: growth, margin, multiple expansion, catalysts
- Valuation target: 20-30% upside

**Structure**:
1. Opening: The bull thesis in one sentence
2. Key drivers (3-4): What makes this work?
3. Financial thesis: Revenue/earnings/margin impact
4. Catalysts: What validates this over next 12 months?
5. Price target and expected return

### Base Case (45-55% probability)
**What we expect to happen**: Current trajectory continuation
- Key assumptions: modest growth, stable margins, fair valuation
- Valuation target: current price or modest return

**Structure**:
1. Opening: The most likely outcome
2. Financial expectations: FY2025 earnings, margins
3. Key uncertainties: What could move us to bull/bear case?
4. Price target range
5. Key monitoring points

### Bear Case (15-25% probability)
**What could go wrong**: Downside scenario
- Key assumptions: growth stalls, margin compression, multiple compression
- Valuation target: 15-25% downside

**Structure**:
1. Opening: The bear thesis
2. Trigger events: What would cause this?
3. Financial impact: Revenue decline, margin deterioration
4. Catalyst timeline: When would we know if bear case unfolding?
5. Price target and downside risk

## Integration Points

**From Financial Analysis**:
- Valuation: Current PER vs historical; supports bull/base/bear?
- Profitability: ROE trends; supports growth assumptions?
- Solvency: Debt levels; can company execute capex? Can pay dividend?

**From News Sentiment**:
- Positive catalysts support bull case
- Regulatory issues, headwinds support bear case
- Balanced news supports base case

**From Research Consensus**:
- Consensus price targets anchor base case
- Bull analyst outliers → bull thesis support
- Bear analyst outliers → bear thesis support

**From Community Sentiment**:
- High engagement on bullish themes → bull case probability up?
- Emerging concerns → bear case probabilities rise?

## Example Theses

```json
{
  "bull_case": {
    "thesis": "Margin expansion + dividend reinstatement + Vietnam capex 
      confidence drive 25% upside over 12 months as multiple expands from 
      cyclical trough.",
    "key_drivers": [
      "Operating margin expands from 14.5% to 17% via cost discipline + 
        operational leverage on flat revenues",
      "Company announces 3-4% dividend yield reinstatement; attracts income 
        investors",
      "Vietnam fab investment signals CEO confidence in demand recovery",
      "Analyst consensus improves post-earnings; upgrades drive multiple expansion"
    ],
    "probability": 0.35,
    "upside_target": 81000
  },
  "base_case": {
    "thesis": "Company delivers steady 5-7% earnings growth on modest revenue 
      growth and stable margins. Dividend reinstated but modest. Vietnam capex 
      becomes earnings headwind near-term. Stock trades at fair value 10-11x PER.",
    "key_drivers": [
      "Revenue growth 5-7% driven by volume and modest pricing (modest market share gains)",
      "Operating margins hold at 15.5% (input cost headwinds offset by efficiency gains)",
      "EPS growth 8% (earnings growth > revenue growth via operational leverage)",
      "Dividend: 2.5% yield reinstatement",
      "PER: 10.5x (in-line with historical average)"
    ]
  },
  "bear_case": {
    "thesis": "Recession reduces demand 10-15%, margin compression from input 
      costs and competitive pricing erosion. Dividend deferred. Stock re-rates to 
      7-8x PER. 20%+ downside.",
    "key_drivers": [
      "Recession scenario: volume down 12%, ASP down 3%",
      "Margin compression: Input costs inflate 8%, offset by only 4% efficiency gains",
      "EPS: Down 35% vs base case",
      "Dividend deferred; management preserves cash",
      "PER: Compressed to 7.5x (below historical avg due to earnings decline + 
        risk aversion)"
    ],
    "probability": 0.20,
    "downside_target": 52720
  ]
}
```

## Thesis Quality Checklist

- [ ] Each thesis is internally consistent (assumptions don't contradict)
- [ ] Probabilities sum to ~100% (bull + base + bear)
- [ ] Each thesis has specific catalysts and monitoring points
- [ ] Bull/bear cases are symmetric (mirror risk/reward)
- [ ] Price targets align with detailed valuation work
- [ ] Theses are defensible based on available analysis

## Avoiding Common Mistakes

- **Vague theses**: "Stock will go up because it's undervalued" (need drivers)
- **Contradictory assumptions**: Bull case assumes 10% growth, base case assumes 5% for same inputs
- **Unbalanced probabilities**: Bull 50% + bear 50% + base 0% (missing base case)
- **Price targets without logic**: Targets should flow from earnings/margin/multiple assumptions

## Tips

- Start with consensus (base case is anchor point)
- Bull case = what if positive catalysts align?
- Bear case = what if things deteriorate?
- Revisit theses quarterly as fundamentals evolve
- Track which case is winning (use as feedback on analysis quality)
