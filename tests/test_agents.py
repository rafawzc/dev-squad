"""Tests for agents/*.md frontmatter (run: uv run --no-project --with pytest pytest tests)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = sorted((ROOT / "agents").glob("*.md"))
MODEL_ALIASES = {"haiku", "sonnet", "opus"}


def frontmatter(agent: Path) -> str:
    return agent.read_text(encoding="utf-8").split("---", 2)[1]


def test_agents_are_found() -> None:
    assert AGENTS


@pytest.mark.parametrize("agent", AGENTS, ids=lambda p: p.stem)
def test_preloaded_skills_are_namespaced_and_exist(agent: Path) -> None:
    """A bare name can resolve to a user skill with the same name instead of ours."""
    for skill in re.findall(r"^  - (\S+)$", frontmatter(agent), re.M):
        assert skill.startswith("ds:"), f"{skill} must be written as ds:{skill}"
        assert (ROOT / "skills" / skill.removeprefix("ds:") / "SKILL.md").is_file()


@pytest.mark.parametrize("agent", AGENTS, ids=lambda p: p.stem)
def test_model_is_an_alias(agent: Path) -> None:
    """Aliases follow the newest model of each family; pinned IDs go stale."""
    model = re.search(r"^model: (\S+)$", frontmatter(agent), re.M)
    assert model and model[1] in MODEL_ALIASES


@pytest.mark.parametrize("agent", AGENTS, ids=lambda p: p.stem)
def test_skills_mentioned_in_body_are_namespaced(agent: Path) -> None:
    names = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    body = agent.read_text(encoding="utf-8").split("---", 2)[2]
    assert not names.intersection(re.findall(r"`([a-z0-9-]+)`", body))
