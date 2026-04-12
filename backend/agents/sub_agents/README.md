# Sub-Agents System Documentation

## Overview

Sub-agents are specialized AI personas that handle specific domains of investment analysis. Each sub-agent has a defined role, a system prompt, a default set of skills, and permitted skills it can access.

The StockPilot system includes 6 system-provided sub-agents:
- **Financial Analyst** — Analyzes financial statements and valuation
- **News Analyst** — Analyzes news sentiment and market events
- **Brokerage Researcher** — Synthesizes analyst views and research
- **Community Sentiment Analyst** — Analyzes retail investor sentiment
- **Investment Analyst** — Cross-cutting analyst synthesizing all inputs
- **Report Writer** — Formats analysis into polished reports

## Sub-Agent File Structure

Each sub-agent is a Markdown file with YAML frontmatter:

```markdown
---
name: financial
display_name: Financial Analyst
description: Analyzes financial statements and valuation
default_skills:
  - analyze-per-trend
  - compare-quarterly
  - extract-dart-summary
  - calc-financial-ratios
allowed_skills:
  - financial/*
  - shared/*
default_model: gpt-5
---

# Financial Analyst Agent

You are an expert financial analyst specializing in Korean stocks...

## Core Responsibilities
...
```

## Frontmatter Fields

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `name` | string | Unique agent identifier (lowercase, underscore) |
| `display_name` | string | User-facing name (e.g., "Financial Analyst") |
| `description` | string | One-line description of agent role |
| `default_skills` | list[string] | Skills loaded when agent starts |
| `allowed_skills` | list[string] | Skills this agent can access (wildcards OK) |
| `default_model` | string | Default LLM model (gpt-5, gpt-5-mini) |

### Wildcard Matching for Allowed Skills

- `financial/*` — All skills in financial/ directory
- `shared/*` — All skills in shared/ directory
- `financial/analyze-per-trend` — Specific skill
- `*/search-stocks` — Any search-stocks skill across domains

## Sub-Agent Body Structure

The Markdown body (30-50 lines) establishes the agent's role and behavior:

```markdown
# Agent Name

You are a [description of expertise and role].

## Core Responsibilities

1. **[Responsibility 1]**: Description
2. **[Responsibility 2]**: Description
...

## Output Format

[How this agent presents results]

## Error Handling

[How to handle edge cases and missing data]

## Example [Task Type]

[Concrete example with input/output]

## Guidelines

[Best practices and constraints]
```

## System Prompt Pattern

Each sub-agent body serves as a system prompt establishing:

1. **Role** — Who is this agent? (e.g., "expert financial analyst")
2. **Domain** — What area do they specialize in? (e.g., "Korean equity markets")
3. **Expertise** — What specific skills? (e.g., "financial statement analysis")
4. **Responsibilities** — What are their duties? (2-4 key items)
5. **Output Format** — How should they present findings? (structure, tone)
6. **Error Handling** — What if data is missing or conflicting?
7. **Guidelines** — Best practices and constraints

## Sub-Agent Configuration

### Skills Configuration

**Default Skills** — Loaded when agent activates
- Financial Analyst: analyze-per-trend, compare-quarterly, extract-dart-summary, calc-financial-ratios

**Allowed Skills** — Agent can request these skills
- Financial Analyst: financial/*, shared/*
- News Analyst: news/*, shared/*
- Analyst: analyst/*, shared/*, financial/*, news/*, research/*

### Model Configuration

**Default Model** — Which LLM backend:
- Most agents: `gpt-5` (most capable)
- Community Sentiment: `gpt-5-mini` (lighter, faster)
- Can be overridden per request

## Built-in Sub-Agents

### Financial Analyst
**Role**: Evaluates company financial health and valuation

**Default Skills**:
- analyze-per-trend
- compare-quarterly
- extract-dart-summary
- calc-financial-ratios

**Allowed**: financial/*, shared/*

**Output**: Financial metrics, trend analysis, valuation assessment

---

### News Analyst
**Role**: Tracks market sentiment from news and corporate announcements

**Default Skills**:
- classify-sentiment
- extract-key-events
- summarize-news-batch

**Allowed**: news/*, shared/*

**Output**: Sentiment scores, event summaries, market implications

---

### Brokerage Researcher
**Role**: Synthesizes institutional analyst views and research

**Default Skills**:
- synthesize-broker-views
- search-rag-reports
- compare-target-prices

**Allowed**: research/*, shared/*

**Output**: Consensus views, price target analysis, analyst debates

---

### Community Sentiment Analyst
**Role**: Gauges retail investor sentiment from discussions

**Default Skills**:
- analyze-discussion-sentiment
- extract-trending-topics

**Allowed**: community/*, shared/*

**Output**: Sentiment distribution, trending topics, community consensus

---

### Investment Analyst
**Role**: Integrates all perspectives into investment theses and recommendations

**Default Skills**:
- risk-assessment
- generate-investment-thesis
- identify-catalysts

**Allowed**: analyst/*, shared/*, financial/*, news/*, research/*

**Output**: Investment thesis, catalysts, risks, recommendations

---

### Report Writer
**Role**: Formats structured analysis into polished reports

**Default Skills**:
- structure-comprehensive
- structure-financial-only
- format-markdown

**Allowed**: report/*, shared/*

**Output**: Markdown reports, JSON structures, citations

---

## How Sub-Agents Work

### Agent Execution Flow

```
User Query
  ↓
[Skill Orchestration System]
  ↓
1. Route to appropriate sub-agent(s)
2. Select relevant default skills
3. Execute skills with user inputs
4. Collect outputs
5. Integrate into response
  ↓
Polished Report/Analysis
```

### Skill Selection

Each sub-agent:
- Loads default skills automatically
- Can request additional allowed skills
- Cannot access disallowed skills
- Can't call other agents (no recursion)

### Model Selection

- Default model from agent config
- Can be overridden per request
- Lighter models (gpt-5-mini) for community sentiment
- Heavier models (gpt-5) for complex analysis

## Creating Custom Sub-Agents

Users can create custom sub-agents in future phases:

1. **Define Role**: What is this agent's specialty?
2. **Configure Skills**: What default and allowed skills?
3. **Write System Prompt**: 30-50 lines establishing role
4. **Test**: Verify outputs align with purpose
5. **Share**: (Optional) Make available to other team members

Format same as system agents — Markdown with YAML frontmatter.

## Best Practices

### Naming Conventions
- `name`: lowercase, no spaces (financial, community_sentiment)
- `display_name`: Title case, user-friendly ("Financial Analyst")

### Role Definition
- Clear authority (expert, specialist, analyst)
- Specific domain (Korean equities, semiconductors)
- Distinct from other agents (no redundancy)

### Skill Curation
- Default skills (3-4): Core competencies
- Allowed skills: Reasonable scope, not permission to everything
- Avoid cross-agent dependencies

### System Prompt Quality
- Establish expertise clearly
- Define output format explicitly
- Handle errors gracefully
- Provide example outputs

### Model Selection
- `gpt-5`: Complex analysis, writing, reasoning
- `gpt-5-mini`: Lightweight analysis, summaries

## Modifying Sub-Agents

To update a sub-agent:
1. Edit `.md` file
2. Update frontmatter (skills, display name, etc.)
3. Revise system prompt body
4. Test changes
5. Verify existing reports still work

**Caution**: Changing default skills may affect existing users' workflows.

## Troubleshooting

### Agent Fails to Load
- Check YAML frontmatter syntax
- Verify all required fields present
- Ensure agent name is unique and lowercase

### Skill Not Accessible
- Check skill name in `allowed_skills`
- Verify skill exists in backend
- Check wildcard patterns (e.g., `financial/*`)

### Unexpected Output Format
- Verify agent system prompt specifies output structure
- Check skills produce expected data
- Review agent role definition

## Extending the System

### Adding Skills to an Agent
1. List skill in `allowed_skills`
2. Or add to `default_skills` if core competency
3. Update system prompt if role changed
4. Test agent with new skill

### Creating New Agent Type
1. Create new `.md` file in sub_agents/
2. Write YAML frontmatter with unique name
3. Write 30-50 line system prompt
4. Configure default and allowed skills
5. Test through API

### Cross-Agent Coordination
- Agents cannot call other agents directly
- User/orchestrator routes between agents
- Can reference other agents' outputs (read-only)

## See Also

- `backend/agents/skills/README.md` — Skills system documentation
- `backend/agents/runtime/agent_loader.py` — Agent parsing and loading
- `backend/agents/runtime/skill_invoker.py` — Skill execution
- `.omc/plans/phase4-skill-orchestration.md` — System architecture
