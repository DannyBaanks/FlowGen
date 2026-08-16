"""Tests de VisualSpec: validación + providers."""

from __future__ import annotations

from pathlib import Path

import pytest

from flowgen.core.scan import scan
from flowgen.core.spec import (
    DeterministicProvider,
    EntitySpec,
    LLMProvider,
    VisualSpec,
    is_valid_spec,
    provider_factory,
    validate_spec,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _good_spec() -> VisualSpec:
    return VisualSpec(
        schema_version=1,
        title="test",
        layout="split",
        arena={"width": 64, "height": 64},
        theme={"background": [8, 8, 14], "accent_hue": 120, "scale": 4},
        entities=[EntitySpec(id="e0", name="comp", kind="directory",
                             actions=["TRACE", "INC", "WRITE", "HALT"])],
    )


def test_valid_spec_passes():
    spec = _good_spec()
    assert is_valid_spec(spec)
    assert validate_spec(spec) == []


def test_invalid_schema_version():
    spec = _good_spec()
    spec.schema_version = 99
    assert not is_valid_spec(spec)


def test_invalid_layout():
    spec = _good_spec()
    spec.layout = "weird"
    assert "layout" in " ".join(validate_spec(spec))


def test_invalid_action():
    spec = _good_spec()
    spec.entities[0].actions.append("TOTALLY_NOT_A_MNEMONIC")
    assert not is_valid_spec(spec)


def test_invalid_color_range():
    spec = _good_spec()
    spec.theme["background"] = [8, 300, 14]
    assert not is_valid_spec(spec)


def test_invalid_arena_size():
    spec = _good_spec()
    spec.arena = {"width": 4, "height": 64}
    assert not is_valid_spec(spec)


def test_empty_entities_invalid():
    spec = _good_spec()
    spec.entities = []
    assert not is_valid_spec(spec)


def test_deterministic_provider_from_evidence():
    model = scan(FIXTURES / "multilang-repo")
    provider = DeterministicProvider()
    spec = provider.generate(model)
    assert is_valid_spec(spec)
    assert spec.entities
    assert spec.title
    # el título refleja la evidencia (lenguaje top)
    assert "python" in spec.title or "javascript" in spec.title


def test_llm_provider_is_stub():
    model = scan(FIXTURES / "simple-repo")
    with pytest.raises(NotImplementedError):
        LLMProvider().generate(model, "haz algo bonito")


def test_provider_factory():
    assert isinstance(provider_factory("deterministic"), DeterministicProvider)
    assert isinstance(provider_factory("llm"), LLMProvider)
    with pytest.raises(ValueError):
        provider_factory("nope")