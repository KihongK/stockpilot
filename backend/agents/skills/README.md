# Skills System Documentation

## Overview

Skills are reusable AI instructions that define specific analytical or operational tasks. Each skill is a Markdown file with YAML frontmatter containing metadata and a body containing detailed instructions.

This directory contains 18 system-provided skills organized by domain:
- **financial/** — Financial analysis skills (4)
- **news/** — News sentiment and event analysis (3)
- **research/** — Brokerage research synthesis (3)
- **community/** — Community sentiment analysis (2)
- **analyst/** — Investment analysis and thesis generation (3)
- **report/** — Report structuring and formatting (3)
- **shared/** — Cross-domain utilities (3)

## Skill File Structure

Each skill is a Markdown file with YAML frontmatter:

```markdown
---
name: skill-identifier
description: One-line description of what this skill does
agent_types:
  - financial
  - analyst
required_tools:
  - get_financials
  - get_stock_detail
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  quarters:
    type: integer
    description: Number of quarters to analyze
model_hint: gpt-5
output_schema:
  current_per:
    type: number
  observations:
    type: array
---

# Skill Title

Detailed instructions, steps, examples, and error handling...
```

## Frontmatter Fields

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `name` | string | Unique skill identifier (lowercase, hyphens) |
| `description` | string | One-line description (40-60 chars) |
| `agent_types` | list[string] | Which sub-agents can use this skill |
| `required_tools` | list[string] | Tools this skill depends on |
| `inputs` | dict | Input parameters and their types |
| `model_hint` | string | Suggested model (gpt-5, gpt-5-mini, etc.) |

### Input Schema

Each input parameter has:
- `type`: string, integer, boolean, array, object
- `description`: Explain what this parameter means
- `enum`: (optional) List valid values

```yaml
inputs:
  symbol:
    type: string
    description: Stock symbol (e.g., 005930)
  metric:
    type: string
    enum: [revenue, operating_profit, net_income]
    description: Which metric to analyze
  quarters:
    type: integer
    description: Number of quarters (default 8)
```

### Output Schema

Describes the structure of the skill's output:

```yaml
output_schema:
  current_per:
    type: number
  observations:
    type: array
    items:
      type: string
  trend_direction:
    type: string
    enum: [improving, stable, deteriorating]
```

## Skill Body Structure

The Markdown body should contain 40-100 lines of English instructions:

1. **Objective** (1-2 lines): What does this skill accomplish?
2. **Key Concepts** (5-10 lines): Background and definitions
3. **Steps** (15-25 lines): Sequential steps to execute the skill
4. **Example Output** (10-15 lines): JSON or text example of typical output
5. **Error Handling** (5-10 lines): How to handle edge cases
6. **Tips** (5-10 lines): Best practices and lessons learned

## Adding a Custom Skill

Users can create custom skills through the StockPilot UI. Custom skills follow the same format as system skills:

1. **Create via UI** (`/settings/skills/new`)
   - Write Markdown body in editor
   - Fill YAML frontmatter form
   - System validates frontmatter YAML
   - Save → creates custom skill revision

2. **File Location**
   - Custom skills stored in database (not filesystem)
   - Appear in skill catalog alongside system skills
   - Can be forked from system skills

3. **Format Requirements**
   - Valid YAML frontmatter (checked by `python-frontmatter` library)
   - English instructions (per CLAUDE.md rules)
   - All required fields present
   - `agent_types` references only existing sub-agents
   - `required_tools` should reference tools defined in backend

## Skill Validation

System validates skills on:
- **Frontmatter Syntax**: YAML must parse without errors
- **Required Fields**: All required fields must be present
- **Type Safety**: Input/output types must be valid
- **References**: `agent_types` must exist; `required_tools` must be defined
- **Completeness**: Body should be 40-100 lines of instructions

## Using Skills in Reports

Skills are used by sub-agents to execute analysis:

```
User asks question
  ↓
Report Writer selects relevant sub-agent (e.g., Financial Analyst)
  ↓
Sub-agent selects skills (e.g., analyze-per-trend, calc-financial-ratios)
  ↓
Skills execute with provided inputs
  ↓
Outputs integrated into report
```

## Skill Categories

### Financial Skills (`financial/`)
- **analyze-per-trend**: Track PER over time
- **compare-quarterly**: Compare financials across quarters
- **extract-dart-summary**: Extract DART filing information
- **calc-financial-ratios**: Calculate key profitability/solvency ratios

### News Skills (`news/`)
- **classify-sentiment**: Classify article sentiment
- **extract-key-events**: Extract material events from news
- **summarize-news-batch**: Synthesize multiple articles

### Research Skills (`research/`)
- **synthesize-broker-views**: Aggregate analyst views
- **search-rag-reports**: Semantic search of brokerage reports
- **compare-target-prices**: Compare analyst price targets

### Community Skills (`community/`)
- **analyze-discussion-sentiment**: Gauge retail investor mood
- **extract-trending-topics**: Identify trending discussion themes

### Analyst Skills (`analyst/`)
- **risk-assessment**: Identify and quantify thesis risks
- **generate-investment-thesis**: Create bull/base/bear cases
- **identify-catalysts**: Identify upcoming catalysts

### Report Skills (`report/`)
- **structure-comprehensive**: Build comprehensive report JSON
- **structure-financial-only**: Build financial-focused report JSON
- **format-markdown**: Convert report JSON to Markdown

### Shared Skills (`shared/`)
- **search-stocks**: Search for stocks by symbol/name/sector
- **get-stock-context**: Retrieve company profile and context
- **format-citations**: Format sources as Markdown citations

## Best Practices for Skill Writing

1. **Be Specific**: Instructions should be detailed and actionable
2. **Include Examples**: Every skill should have concrete examples
3. **Handle Errors**: Address edge cases and failure modes
4. **Use Active Voice**: "Calculate PER" not "PER should be calculated"
5. **Define Terms**: Explain financial concepts and domain terms
6. **Provide Context**: Explain why each step matters
7. **Note Limitations**: Be honest about what the skill can't do

## Modifying System Skills

System skills should not be modified directly. Instead:
1. Fork the skill in UI (copies to custom skills)
2. Modify the custom skill
3. Test thoroughly before using in reports
4. If improvement is significant, suggest to platform team

## Troubleshooting

### Skill Not Loading
- Check YAML frontmatter syntax: `python -m backend.agents.runtime.skill_loader --check`
- Verify all required fields present
- Check `agent_types` reference existing sub-agents

### Tool Not Found
- Verify tool is registered in `backend/app/tools/`
- Check tool name matches exactly (case-sensitive)
- Ensure tool was initialized on backend startup

### Output Doesn't Match Schema
- Verify output structure matches `output_schema`
- Check skill instructions produce correct output type
- Test with example inputs

## Extending the System

To add new skills:
1. Create `.md` file in appropriate subdirectory
2. Include valid YAML frontmatter
3. Write 40-100 lines of English instructions
4. Test skill through UI or API
5. Verify output matches schema

To add new tool:
1. Create tool in `backend/app/tools/[tool_name].py`
2. Register with `@register_tool` decorator
3. Include in skill `required_tools` list

## See Also

- `backend/agents/sub_agents/README.md` — Sub-agent system documentation
- `backend/agents/runtime/skill_loader.py` — Skill parsing and validation
- `backend/app/tools/` — Available tools for skills
