"""Tests del pipeline M0 end-to-end (repo -> spec -> programa -> trace REAL -> GIF)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image

from flowgen.core.pipeline import visualize_repo
from flowgen.core.spec import validate_spec

FIXTURES = Path(__file__).parent / "fixtures"


def _manifest(out: Path, seed: int = 42):
    return visualize_repo(FIXTURES / "simple-repo", output_dir=out, seed=seed)


def test_pipeline_produces_all_artifacts(tmp_path):
    m = _manifest(tmp_path)
    for key in ("program", "trace", "preview", "gif", "visual_spec"):
        assert Path(m[key]).exists(), f"falta artifact: {key}"
    assert (tmp_path / "manifest.json").exists()


def test_program_flow_is_png_bytes():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        m = _manifest(Path(tmp))
        data = Path(m["program"]).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", "program.flow debe ser PNG"


def test_trace_is_valid_and_real():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        m = _manifest(Path(tmp))
        trace = json.loads(Path(m["trace"]).read_text())
        assert trace["metadata"]["engine"] == "FLOW"
        assert trace["metadata"]["seed"] == 42
        assert trace["metadata"]["particles_spawned"] >= 1
        assert trace["events"], "la ejecución REAL debe producir eventos"
        # eventos ordenados por tick
        last = -1
        for ev in trace["events"]:
            assert ev["tick"] >= last
            last = ev["tick"]


def test_gif_is_valid_and_animated():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        m = _manifest(Path(tmp))
        with Image.open(m["gif"]) as img:
            assert img.format == "GIF"
            n = img.n_frames
            assert n >= 2, "el GIF debe tener >= 2 frames (ejecución real)"
            w, h = img.size
            assert w > 0 and h > 0


def test_preview_image_dimensions():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        m = _manifest(Path(tmp))
        with Image.open(m["preview"]) as img:
            assert img.format == "PNG"
            assert img.width >= 64 and img.height >= 64


def test_pipeline_determinism_same_seed():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        a = Path(tmp) / "a"
        b = Path(tmp) / "b"
        m1 = _manifest(a, seed=7)
        m2 = _manifest(b, seed=7)
        # mismo programa byte a byte
        h1 = hashlib.sha256(Path(m1["program"]).read_bytes()).hexdigest()
        h2 = hashlib.sha256(Path(m2["program"]).read_bytes()).hexdigest()
        assert h1 == h2
        # mismo trace (proyección semántica)
        t1 = json.loads(Path(m1["trace"]).read_text())
        t2 = json.loads(Path(m2["trace"]).read_text())
        assert t1["events"] == t2["events"]
        assert t1["ticks"] == t2["ticks"]
        # mismo spec
        s1 = json.loads(Path(m1["visual_spec"]).read_text())
        s2 = json.loads(Path(m2["visual_spec"]).read_text())
        assert s1 == s2


def test_pipeline_different_seed_still_deterministic():
    """Distinto seed NO debe romper el determinismo del spec (solo RAND)."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        a = Path(tmp) / "a"
        b = Path(tmp) / "b"
        m1 = _manifest(a, seed=1)
        m2 = _manifest(b, seed=2)
        s1 = json.loads(Path(m1["visual_spec"]).read_text())
        s2 = json.loads(Path(m2["visual_spec"]).read_text())
        assert s1 == s2, "el spec no depende del seed"


def test_spec_in_manifest_is_valid():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        m = _manifest(Path(tmp))
        spec = json.loads(Path(m["visual_spec"]).read_text())
        assert validate_spec(spec) == []


def test_pipeline_rejects_unknown_provider(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        visualize_repo(FIXTURES / "simple-repo", output_dir=tmp_path, provider="magic")