"""Tests de scan (solo lectura, con evidencia)."""

from __future__ import annotations

from pathlib import Path

from flowgen.core.scan import describe_repo, scan

FIXTURES = Path(__file__).parent / "fixtures"


def test_scan_simple_repo():
    model = scan(FIXTURES / "simple-repo")
    assert model.languages.get("python") == 2
    assert "markdown" in model.languages
    assert model.entrypoints == ["main.py"]
    assert len(model.components) >= 2
    assert model.observations
    assert any(o.kind == "import" and o.detail == "helper" for o in model.observations)


def test_scan_multilang():
    model = scan(FIXTURES / "multilang-repo")
    assert "python" in model.languages
    assert "javascript" in model.languages
    names = [c.name for c in model.components]
    assert "service_a" in names
    assert "service_b" in names


def test_scan_ignores_vcs_and_caches():
    model = scan(FIXTURES / "simple-repo")
    for o in model.observations:
        assert ".git" not in o.path
        assert "__pycache__" not in o.path


def test_scan_is_read_only():
    root = FIXTURES / "simple-repo"
    before = {p.name: p.stat().st_mtime_ns for p in root.rglob("*")}
    model = scan(root)
    assert model
    after = {p.name: p.stat().st_mtime_ns for p in root.rglob("*")}
    assert before == after, "scan debe ser SOLO LECTURA"


def test_scan_invalid_dir():
    import pytest

    with pytest.raises(NotADirectoryError):
        scan(FIXTURES / "no-existe")


def test_describe_repo():
    model = scan(FIXTURES / "simple-repo")
    desc = describe_repo(model)
    assert desc["top_language"] == "python"
    assert desc["n_components"] >= 2
    assert desc["n_files"] >= 3