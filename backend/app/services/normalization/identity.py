from app.services.normalization.base import SkillNormalizer


class IdentitySkillNormalizer(SkillNormalizer):
    """Pass-through normalizer used as a replaceable no-op implementation."""

    def normalize(self, skill: str) -> str:
        return " ".join(skill.split())
