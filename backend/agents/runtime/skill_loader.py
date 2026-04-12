"""
Filesystem-only skill loader.

Parses markdown files with YAML frontmatter into SkillDef dataclasses.
No database access — callers decide whether to persist results.

Expected frontmatter fields:
    name: str          # Unique skill name (defaults to filename stem)
    source: str        # "system" | "custom" (default: "system")
    agent_types: list  # e.g. ["financial", "analyst"]
    description: str   # Short human-readable description
    version: int       # Optional version number (default: 1)
"""
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


_FRONTMATTER_RE = re.compile(r"^---[ \t]*\n(.*?)\n?---[ \t]*\n?", re.DOTALL)


@dataclass
class SkillDef:
    name: str
    source: str                    # "system" | "custom"
    agent_types: list[str]
    body: str                      # markdown body after the frontmatter block
    frontmatter: dict[str, Any]    # raw parsed frontmatter
    description: str = ""
    version: int = 1
    file_path: Path | None = None


def load_skill_from_file(path: Path) -> SkillDef:
    """Parse a single markdown file into a SkillDef.

    Raises ValueError if the file cannot be parsed.
    """
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"Cannot read skill file {path}: {exc}") from exc

    m = _FRONTMATTER_RE.match(raw)
    if m:
        try:
            fm: dict[str, Any] = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError as exc:
            raise ValueError(f"Invalid YAML frontmatter in {path}: {exc}") from exc
        body = raw[m.end():]
    else:
        fm = {}
        body = raw

    name = fm.get("name") or path.stem
    return SkillDef(
        name=name,
        source=fm.get("source", "system"),
        agent_types=fm.get("agent_types") or [],
        body=body.strip(),
        frontmatter=fm,
        description=fm.get("description", ""),
        version=int(fm.get("version", 1)),
        file_path=path,
    )


def load_skills_from_dir(directory: Path) -> list[SkillDef]:
    """Scan a directory for *.md files and return parsed SkillDefs.

    Silently skips files that fail to parse; call load_skill_from_file
    directly if you need strict error handling.
    """
    if not directory.is_dir():
        return []
    skills: list[SkillDef] = []
    for md_file in sorted(directory.rglob("*.md")):
        if md_file.name.upper().startswith("README"):
            continue
        try:
            skills.append(load_skill_from_file(md_file))
        except ValueError:
            pass
    return skills
