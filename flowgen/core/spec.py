"""VisualSpec — schema validado + provider determinista.

Reglas M0:
- El VisualSpec es un JSON con schema versionado, validado ANTES de usarse.
- Nunca se pasa texto libre (LLM) al renderer: solo campos validados.
- El provider determinista deriva el spec de la EVIDENCIA del scan
  (lenguajes, componentes, imports, entrypoints). Sin inventar.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from flowgen.core.model import RepoModel
from flowgen.core.scan import describe_repo

SCHEMA_VERSION = 1

VALID_LAYOUTS = ("arena", "split", "session")
VALID_ACTIONS = (
    "HALT", "NOP", "INC", "DEC", "READ", "WRITE", "JMP+", "JMP-",
    "SPLIT", "TURN+", "TURN-", "PUSH", "POP", "DUP", "SWAP",
    "ADD", "SUB", "MUL", "DIV", "MOD", "EQ", "LT", "RAND", "COLOR", "TRACE",
)

ACTION_CODE = {
    "HALT": 0, "NOP": 1, "INC": 2, "DEC": 3, "READ": 4, "WRITE": 5,
    "JMP+": 6, "JMP-": 7, "SPLIT": 8, "TURN+": 9, "TURN-": 10,
    "PUSH": 11, "POP": 12, "DUP": 13, "SWAP": 14,
    "ADD": 15, "SUB": 16, "MUL": 17, "DIV": 18, "MOD": 19, "EQ": 20,
    "LT": 21, "RAND": 22, "COLOR": 23, "TRACE": 24,
}


@dataclass
class EntitySpec:
    id: str
    name: str
    kind: str
    actions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name,
                "kind": self.kind, "actions": list(self.actions)}


@dataclass
class VisualSpec:
    schema_version: int
    title: str
    layout: str
    arena: dict[str, int]
    theme: dict[str, Any]
    entities: list[EntitySpec]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "title": self.title,
            "layout": self.layout,
            "arena": dict(self.arena),
            "theme": dict(self.theme),
            "entities": [e.to_dict() for e in self.entities],
        }

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )


def validate_spec(spec: VisualSpec | dict) -> list[str]:
    """Valida un VisualSpec; devuelve lista de errores (vacía = válido)."""
    errors: list[str] = []
    if isinstance(spec, VisualSpec):
        d = spec.to_dict()
    else:
        d = dict(spec)

    if d.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version debe ser {SCHEMA_VERSION}")

    layout = d.get("layout")
    if layout not in VALID_LAYOUTS:
        errors.append(f"layout inválido: {layout!r}")

    arena = d.get("arena", {})
    for k in ("width", "height"):
        v = arena.get(k)
        if not isinstance(v, int) or not (16 <= v <= 256):
            errors.append(f"arena.{k} debe ser int en [16, 256]")

    theme = d.get("theme", {})
    bg = theme.get("background")
    if isinstance(bg, (list, tuple)) and len(bg) == 3:
        for c in bg:
            if not (0 <= int(c) <= 255):
                errors.append(f"theme.background canal fuera de rango: {c}")
    else:
        errors.append("theme.background debe ser [r, g, b]")

    entities = d.get("entities", [])
    if not isinstance(entities, list) or not entities:
        errors.append("entities: lista no vacía requerida")
    for i, e in enumerate(entities):
        if not e.get("id"):
            errors.append(f"entities[{i}].id requerido")
        for a in e.get("actions", []):
            if a not in VALID_ACTIONS:
                errors.append(f"entities[{i}] acción inválida: {a!r}")

    return errors


def is_valid_spec(spec: VisualSpec | dict) -> bool:
    return not validate_spec(spec)


class DeterministicProvider:
    """Deriva un VisualSpec de la evidencia del scan (sin LLM)."""

    def generate(self, model: RepoModel) -> VisualSpec:
        desc = describe_repo(model)
        n_components = max(1, desc["n_components"])
        # entidades: componentes (dirs) + archivos top-level, acotado
        entity_pool = model.components[:24]
        top = desc["top_language"]
        hue = sum(ord(c) for c in top) % 360

        entities: list[EntitySpec] = []
        for i, comp in enumerate(entity_pool):
            actions = ["TRACE"]
            if comp.kind == "directory":
                actions.append("SPLIT")
            actions.append("INC")
            actions.append("WRITE")
            if i % 2 == 0:
                actions.append("TURN+")
            else:
                actions.append("TURN-")
            actions.append("HALT")
            entities.append(
                EntitySpec(
                    id=f"e{i}",
                    name=comp.name,
                    kind=comp.kind,
                    actions=actions,
                )
            )

        arena = {"width": 64, "height": 64}
        theme = {
            "background": [8, 8, 14],
            "accent_hue": hue,
            "scale": 4,
        }
        return VisualSpec(
            schema_version=SCHEMA_VERSION,
            title=f"{desc['top_language']} repo - {n_components} components",
            layout="split",
            arena=arena,
            theme=theme,
            entities=entities,
        )


class LLMProvider:
    """Stub de provider LLM (M1+). Por ahora NO conectado: lanza error.

    El contrato será: generar VisualSpec desde lenguaje natural, pero
    SIEMPRE pasando por validate_spec antes de usarse.
    """

    def generate(self, model: RepoModel, prompt: str) -> VisualSpec:
        raise NotImplementedError(
            "LLM provider no conectado en M0. Usa DeterministicProvider."
        )


def provider_factory(name: str):
    if name == "deterministic":
        return DeterministicProvider()
    if name == "llm":
        return LLMProvider()
    raise ValueError(f"provider desconocido: {name!r}")