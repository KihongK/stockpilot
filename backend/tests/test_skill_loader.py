"""Tests for agents.runtime.skill_loader and agent_loader."""
import textwrap
from pathlib import Path

import pytest

from agents.runtime.skill_loader import load_skill_from_file, load_skills_from_dir
from agents.runtime.agent_loader import load_agent_from_file, load_agents_from_dir


# ---------------------------------------------------------------------------
# skill_loader
# ---------------------------------------------------------------------------

def _write(tmp_path: Path, filename: str, content: str) -> Path:
    p = tmp_path / filename
    p.write_text(textwrap.dedent(content), encoding="utf-8")
    return p


class TestLoadSkillFromFile:
    def test_full_frontmatter(self, tmp_path: Path) -> None:
        p = _write(tmp_path, "equity_analysis.md", """\
            ---
            name: equity_analysis
            source: system
            agent_types: [financial, analyst]
            description: Analyse equity fundamentals
            version: 2
            ---
            # Equity Analysis Skill
            Analyse P/E, P/B, and EV/EBITDA ratios.
        """)
        skill = load_skill_from_file(p)
        assert skill.name == "equity_analysis"
        assert skill.source == "system"
        assert skill.agent_types == ["financial", "analyst"]
        assert skill.description == "Analyse equity fundamentals"
        assert skill.version == 2
        assert "Equity Analysis Skill" in skill.body

    def test_name_defaults_to_stem(self, tmp_path: Path) -> None:
        p = _write(tmp_path, "my_skill.md", """\
            ---
            source: custom
            ---
            Body text.
        """)
        skill = load_skill_from_file(p)
        assert skill.name == "my_skill"
        assert skill.source == "custom"

    def test_no_frontmatter(self, tmp_path: Path) -> None:
        p = _write(tmp_path, "plain.md", "Just a plain markdown file.\n")
        skill = load_skill_from_file(p)
        assert skill.name == "plain"
        assert skill.source == "system"
        assert skill.agent_types == []
        assert "plain markdown" in skill.body

    def test_empty_frontmatter(self, tmp_path: Path) -> None:
        p = _write(tmp_path, "empty_fm.md", "---\n---\nBody.\n")
        skill = load_skill_from_file(p)
        assert skill.name == "empty_fm"
        assert skill.body == "Body."

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="Cannot read"):
            load_skill_from_file(tmp_path / "nonexistent.md")

    def test_invalid_yaml_raises(self, tmp_path: Path) -> None:
        p = _write(tmp_path, "bad.md", "---\n: invalid: yaml:\n---\nBody.\n")
        with pytest.raises(ValueError, match="Invalid YAML"):
            load_skill_from_file(p)


class TestLoadSkillsFromDir:
    def test_scans_md_files(self, tmp_path: Path) -> None:
        _write(tmp_path, "a.md", "---\nname: skill_a\n---\nBody A.\n")
        _write(tmp_path, "b.md", "---\nname: skill_b\n---\nBody B.\n")
        _write(tmp_path, "readme.txt", "not a skill")
        skills = load_skills_from_dir(tmp_path)
        assert len(skills) == 2
        assert {s.name for s in skills} == {"skill_a", "skill_b"}

    def test_nonexistent_dir_returns_empty(self, tmp_path: Path) -> None:
        result = load_skills_from_dir(tmp_path / "missing")
        assert result == []

    def test_skips_malformed_files(self, tmp_path: Path) -> None:
        _write(tmp_path, "good.md", "---\nname: good\n---\nOK.\n")
        _write(tmp_path, "bad.md", "---\n: bad: yaml:\n---\nBroken.\n")
        skills = load_skills_from_dir(tmp_path)
        assert len(skills) == 1
        assert skills[0].name == "good"


# ---------------------------------------------------------------------------
# agent_loader
# ---------------------------------------------------------------------------

class TestLoadAgentFromFile:
    def test_yaml_file(self, tmp_path: Path) -> None:
        p = _write(tmp_path, "analyst.yaml", """\
            name: analyst_agent
            description: Analyses stocks using financial data
            model: claude-opus-4-6
            tools: [get_stock_info, get_financial_statements]
            agent_types: [analyst]
            system_prompt: You are a stock analyst.
        """)
        agent = load_agent_from_file(p)
        assert agent.name == "analyst_agent"
        assert agent.model == "claude-opus-4-6"
        assert "get_stock_info" in agent.tools
        assert agent.system_prompt == "You are a stock analyst."

    def test_markdown_file(self, tmp_path: Path) -> None:
        p = _write(tmp_path, "news_agent.md", """\
            ---
            name: news_agent
            description: Retrieves and summarises news
            tools: [get_stock_news]
            agent_types: [news]
            ---
            You are a news summarisation agent. Focus on factual reporting.
        """)
        agent = load_agent_from_file(p)
        assert agent.name == "news_agent"
        assert agent.tools == ["get_stock_news"]
        assert "factual reporting" in agent.system_prompt

    def test_name_defaults_to_stem(self, tmp_path: Path) -> None:
        p = _write(tmp_path, "my_agent.yaml", "tools: []\nsystem_prompt: Hello.\n")
        agent = load_agent_from_file(p)
        assert agent.name == "my_agent"

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="Cannot read"):
            load_agent_from_file(tmp_path / "ghost.yaml")


class TestLoadAgentsFromDir:
    def test_scans_yaml_and_md(self, tmp_path: Path) -> None:
        _write(tmp_path, "a.yaml", "name: agent_a\ntools: []\nsystem_prompt: A.\n")
        _write(tmp_path, "b.md", "---\nname: agent_b\ntools: []\n---\nB prompt.\n")
        agents = load_agents_from_dir(tmp_path)
        assert len(agents) == 2
        assert {a.name for a in agents} == {"agent_a", "agent_b"}

    def test_nonexistent_dir_returns_empty(self, tmp_path: Path) -> None:
        assert load_agents_from_dir(tmp_path / "nope") == []
