from dataclasses import dataclass
from typing import Any

@dataclass
class PerceptionState:
    """Class for keeping track of perceived states."""
    timestamp: float
    frame: Any
    telemetry: dict

