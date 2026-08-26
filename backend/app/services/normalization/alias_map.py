import json
from pathlib import Path

from app.services.normalization.base import SkillNormalizer


def lookup_key(skill: str) -> str:
    """Case-insensitive key used for alias lookup. Punctuation is preserved."""
    return " ".join(skill.split()).casefold()


class AliasMapSkillNormalizer(SkillNormalizer):
    """Conservative static alias map. Unknown skills are left unchanged."""

    def __init__(self, aliases: dict[str, str]) -> None:
        self._aliases: dict[str, str] = {}
        self._canonical_keys: set[str] = set()
        for alias, canonical in aliases.items():
            key = lookup_key(alias)
            name = canonical.strip()
            if not key or not name:
                continue
            self._aliases[key] = name
            self._canonical_keys.add(lookup_key(name))
            # Canonical names also map to themselves
            self._aliases.setdefault(lookup_key(name), name)

    @classmethod
    def from_json_file(cls, path: Path) -> "AliasMapSkillNormalizer":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError(f"Skill alias file must be a JSON object: {path}")
        aliases = {str(key): str(value) for key, value in payload.items()}
        return cls(aliases)

    def normalize(self, skill: str) -> str:
        trimmed = " ".join(skill.split())
        if not trimmed:
            return trimmed
        key = lookup_key(trimmed)
        return self._aliases.get(key, trimmed)

    def is_known_canonical(self, skill: str) -> bool:
        return lookup_key(skill) in self._canonical_keys
