"""Modelo de datos del repositorio escaneado (solo lectura, con evidencia).

Filosofía (heredada de ProjectMap, sin depender de él):
- El scanner NUNCA ejecuta código del repositorio.
- Toda observación lleva evidencia (path + detalle).
- Confianza explícita (1.0 = directa, 0.5 = heurística).
- El core no tiene conocimiento previo de ningún repositorio concreto.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Observation:
    """Una observación concreta del scanner (evidencia)."""

    kind: str
    detail: str
    path: str
    confidence: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "detail": self.detail,
            "path": self.path,
            "confidence": self.confidence,
        }


@dataclass
class Component:
    """Un componente del repositorio (directorio/servicio/paquete)."""

    name: str
    kind: str
    observations: list[Observation] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "observations": [o.to_dict() for o in self.observations],
            "metrics": self.metrics,
        }


@dataclass
class RepoModel:
    """Modelo del repositorio derivado del scan (solo lectura)."""

    root: str
    languages: dict[str, int] = field(default_factory=dict)
    components: list[Component] = field(default_factory=list)
    entrypoints: list[str] = field(default_factory=list)
    observations: list[Observation] = field(default_factory=list)
    imports: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "languages": self.languages,
            "components": [c.to_dict() for c in self.components],
            "entrypoints": self.entrypoints,
            "observations": [o.to_dict() for o in self.observations],
            "imports": self.imports,
        }