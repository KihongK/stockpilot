"""
Filesystem-only agent definition loader.

Supports two file formats:
- YAML/YML: entire file is a YAML document; "system_prompt" key holds the prompt.
- Markdown (.md): YAML frontmatter + markdown body used as system_prompt.

Expected fields:
    name: str            # Unique agent name (defaults to filename stem)
    description: str     # Short description of the agent's purpose
    model: str | None    # LLM model override (None = use platform default)
    tools: list[str]     # Tool names the agent may invoke
    agent_types: list    # AgentType values this agent maps to
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .skill_loader import _FRONTMATTER_RE


@dataclass
class AgentDef:
    name: str
    description: str
    model: str | None
    tools: list[str]
    agent_types: list[str]
    system_prompt: str
    metadata: dict[str, Any]       # remaining frontmatter keys
    file_path: Path | None = None


def load_agent_from_file(path: Path) -> AgentDef:
    """Load an agent definition from a YAML or markdown file.

    Raises ValueError if the file cannot be parsed.
    """
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"Cannot read agent file {path}: {exc}") from exc

    if path.suffix in {".yaml", ".yml"}:
        try:
            cfg: dict[str, Any] = yaml.safe_load(raw) or {}
        except yaml.YAMLError as exc:
            raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
        system_prompt: str = cfg.pop("system_prompt", "")
    else:
        # Markdown: YAML frontmatter + body is the system prompt
        m = _FRONTMATTER_RE.match(raw)
        if m:
            try:
                cfg = yaml.safe_load(m.group(1)) or {}
            except yaml.YAMLError as exc:
                raise ValueError(f"Invalid YAML frontmatter in {path}: {exc}") from exc
            system_prompt = raw[m.end():].strip()
        else:
            cfg = {}
            system_prompt = raw.strip()

    _known = {"name", "description", "model", "tools", "agent_types", "system_prompt"}
    name = cfg.get("name") or path.stem
    return AgentDef(
        name=name,
        description=cfg.get("description", ""),
        model=cfg.get("model"),
        tools=cfg.get("tools") or [],
        agent_types=cfg.get("agent_types") or [],
        system_prompt=system_prompt,
        metadata={k: v for k, v in cfg.items() if k not in _known},
        file_path=path,
    )


def load_agents_from_dir(directory: Path) -> list[AgentDef]:
    """Scan a directory for agent definition files and return AgentDefs.

    Accepts *.yaml, *.yml, and *.md files. Silently skips unparseable files.
    """
    if not directory.is_dir():
        return []
    agents: list[AgentDef] = []
    seen: set[str] = set()
    for pattern in ("*.yaml", "*.yml", "*.md"):
        for f in sorted(directory.glob(pattern)):
            if f.name.upper().startswith("README"):
                continue
            if f in seen:
                continue
            seen.add(str(f))
            try:
                agents.append(load_agent_from_file(f))
            except ValueError:
                pass
    return agents
