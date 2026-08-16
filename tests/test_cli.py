"""Tests del CLI FlowGen: scan / visualize / validate."""

from __future__ import annotations

import json
from pathlib import Path

from flowgen.cli.flowgen_cli import main

FIXTURES = Path(__file__).parent / "fixtures"


def _run(argv):
    return main(argv)


def test_cli_scan(tmp_path):
    out = tmp_path / "scan.json"
    rc = _run(["scan", str(FIXTURES / "simple-repo"), "--output", str(out)])
    assert rc == 0
    data = json.loads(out.read_text())
    assert data["languages"].get("python") == 2


def test_cli_visualize(tmp_path):
    out = tmp_path / "viz"
    rc = _run(["visualize", str(FIXTURES / "simple-repo"), "--output", str(out)])
    assert rc == 0
    assert (out / "manifest.json").exists()
    assert (out / "program.flow").exists()
    assert (out / "session.gif").exists()
    assert (out / "execution.trace.json").exists()


def test_cli_visualize_deterministic_defaults(tmp_path):
    out = tmp_path / "viz2"
    rc = _run(["visualize", str(FIXTURES / "multilang-repo"), "--output", str(out)])
    assert rc == 0
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["provider"] == "deterministic"
    assert manifest["layout"] == "split"


def test_cli_validate_good_and_bad(tmp_path):
    from flowgen.core.spec import EntitySpec, VisualSpec

    spec = VisualSpec(
        schema_version=1,
        title="x",
        layout="arena",
        arena={"width": 64, "height": 64},
        theme={"background": [8, 8, 14]},
        entities=[EntitySpec(id="e0", name="n", kind="file", actions=["HALT"])],
    )
    good = tmp_path / "good.json"
    spec.save(good)
    assert _run(["validate", str(good)]) == 0

    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"schema_version": 99, "layout": "zzz", "entities": []}))
    assert _run(["validate", str(bad)]) == 1


def test_cli_unknown_command(tmp_path):
    import pytest

    with pytest.raises(SystemExit):
        _run(["scan"])  # falta repo -> argparse error