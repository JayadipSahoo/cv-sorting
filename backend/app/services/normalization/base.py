from abc import ABC, abstractmethod


class SkillNormalizer(ABC):
    """Maps skill aliases to canonical names without using an LLM."""

    @abstractmethod
    def normalize(self, skill: str) -> str:
        """Return a canonical skill name, or the original trimmed value if unknown."""

    def normalize_many(self, skills: list[str]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for skill in skills:
            if not skill or not str(skill).strip():
                continue
            canonical = self.normalize(str(skill))
            key = canonical.casefold()
            if key in seen:
                continue
            seen.add(key)
            result.append(canonical)
        return result
