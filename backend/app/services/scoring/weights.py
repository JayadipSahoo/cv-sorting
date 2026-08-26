from dataclasses import dataclass

from app.domain.scoring import ScoringComponent


DEFAULT_WEIGHTS: dict[ScoringComponent, float] = {
    ScoringComponent.REQUIRED_SKILLS: 0.35,
    ScoringComponent.EXPERIENCE: 0.25,
    ScoringComponent.PROJECTS: 0.15,
    ScoringComponent.EDUCATION: 0.10,
    ScoringComponent.PREFERRED_SKILLS: 0.10,
    ScoringComponent.SEMANTIC_SIMILARITY: 0.05,
}


class WeightValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ScoringWeights:
    """Configurable scoring weights. Defaults sum to 1.0."""

    values: dict[ScoringComponent, float]
    version: str = "default"

    @classmethod
    def from_mapping(
        cls,
        mapping: dict[str, float],
        *,
        version: str = "default",
        require_all: bool = True,
        tolerance: float = 0.001,
    ) -> "ScoringWeights":
        values: dict[ScoringComponent, float] = {}
        for key, weight in mapping.items():
            try:
                component = ScoringComponent(key)
            except ValueError as exc:
                raise WeightValidationError(f"Unknown scoring component: {key}") from exc
            if weight < 0:
                raise WeightValidationError(f"Weight for {key} must be >= 0")
            values[component] = float(weight)

        if require_all:
            missing = [c.value for c in ScoringComponent if c not in values]
            if missing:
                raise WeightValidationError(f"Missing weight components: {', '.join(missing)}")

        total = sum(values.values())
        if abs(total - 1.0) > tolerance:
            raise WeightValidationError(
                f"Weights must sum to 1.0 (got {total:.4f})"
            )
        return cls(values=values, version=version)

    @classmethod
    def defaults(cls) -> "ScoringWeights":
        return cls(values=dict(DEFAULT_WEIGHTS), version="default")

    def get(self, component: ScoringComponent) -> float:
        return self.values[component]

    def renormalize(
        self, included: set[ScoringComponent]
    ) -> dict[ScoringComponent, float]:
        """Renormalize weights over available components so they sum to 1.0."""
        subset = {
            component: weight
            for component, weight in self.values.items()
            if component in included and weight > 0
        }
        total = sum(subset.values())
        if total <= 0:
            return {}
        return {
            component: weight / total for component, weight in subset.items()
        }
