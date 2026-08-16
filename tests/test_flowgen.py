"""Tests para FlowGen."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from flowgen.core.program_gen import generate_and_run, make_hello_program, make_spiral_program


def test_make_hello_program():
    with tempfile.TemporaryDirectory() as tmp:
        from flowgen.core.program_gen import GenConfig
        cfg = GenConfig(seed=42)
        out = Path(tmp) / "hello.png"
        meta = make_hello_program(cfg, Path(out))
        assert out.exists()
        assert meta["type"] == "hello"
        assert meta["spawn"] == (2, 2)


def test_make_spiral_program():
    with tempfile.TemporaryDirectory() as tmp:
        from flowgen.core.program_gen import GenConfig
        cfg = GenConfig(seed=42)
        out = Path(tmp) / "spiral.png"
        meta = make_spiral_program(cfg, Path(out))
        assert out.exists()
        assert meta["type"] == "spiral"
        assert meta["spawns"] == 8


def test_generate_and_run_spiral():
    with tempfile.TemporaryDirectory() as tmp:
        res = generate_and_run("spiral", Path(tmp) / "spiral", seed=42)
        assert "program" in res and res["program"].endswith(".png")
        assert "trace" in res and res["trace"].endswith("_trace.json")
        assert res["seed"] == 42
        assert res["meta"]["type"] == "spiral"
        tm = res["trace_metadata"]
        assert tm["engine"] == "FLOW"
        assert tm["seed"] == 42
        assert tm["particles_spawned"] == 8


def test_generate_and_run_hello():
    with tempfile.TemporaryDirectory() as tmp:
        res = generate_and_run("hello", Path(tmp) / "hello", seed=123)
        assert res["program"].endswith(".png")
        assert res["trace"].endswith("_trace.json")
        assert res["seed"] == 123
        assert res["meta"]["type"] == "hello"


def test_determinism_same_seed():
    """Mismo seed -> mismo programa (hash) y mismo trace."""
    with tempfile.TemporaryDirectory() as tmp:
        r1 = generate_and_run("spiral", Path(tmp) / "s1", seed=999)
        r2 = generate_and_run("spiral", Path(tmp) / "s2", seed=999)
        # programa determinista por seed -> mismo hash
        import hashlib
        h1 = hashlib.sha256(Path(r1["program"]).read_bytes()).hexdigest()
        h2 = hashlib.sha256(Path(r2["program"]).read_bytes()).hexdigest()
        assert h1 == h2, "Programa no determinista"
        # trace idéntico (proyección semántica)
        import json
        t1 = json.loads(Path(r1["trace"]).read_text())
        t2 = json.loads(Path(r2["trace"]).read_text())
        # comparar proyección canónica (sin seed)
        def canon(t):
            return {
                "events": t["events"],
                "ticks": t["ticks"],
                "meta": {k: t["metadata"].get(k) for k in
                         ("engine_version", "program_sha256", "ticks",
                          "particles_spawned", "final_alive")}
            }
        assert canon(t1) == canon(t2)


if __name__ == "__main__":
    test_make_hello_program()
    test_make_spiral_program()
    test_generate_and_run_spiral()
    test_generate_and_run_hello()
    test_determinism_same_seed()
    print("Todos los tests FlowGen PASARON")