from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Project:
    id: Optional[int] = None
    name: str = ""
    created_at: str = ""
    meta: dict = field(default_factory=dict)


@dataclass
class Measurement:
    id: Optional[int] = None
    project_id: int = 0
    volume_ml: float = 0.0
    ph: float = 0.0
    timestamp: str = ""


@dataclass
class ChatMessage:
    id: Optional[int] = None
    session_id: str = ""
    role: str = ""
    content: str = ""
    model: str = ""
    validated: bool = False
    created_at: str = ""


@dataclass
class ExperimentContext:
    project_name: str = ""
    acid_name: str = ""
    acid_concentration: float = 0.0
    acid_volume_ml: float = 0.0
    base_name: str = ""
    base_concentration: float = 0.0
    temperature_c: float = 25.0
    extra: dict = field(default_factory=dict)
