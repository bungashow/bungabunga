from dataclasses import dataclass, field


@dataclass
class SignalResult:
    """Outcome of one signal family: 0-100 score plus human-readable reasons."""

    score: float = 0.0
    reasons: list[str] = field(default_factory=list)
