"""Pipeline M0: repo -> scan -> VisualSpec -> programa FLOW -> ejecución REAL -> artifacts.

Salidas (default flowgen-output/):
    visual-spec.json      spec validado
    program.flow          programa FLOW (bytes PNG)
    execution.trace.json  ExecutionTrace de la VM real
    preview.png           render estático (layout del spec)
    session.gif           GIF animado (renderers SOLO consumen el trace)

Determinismo: mismo repo + mismo seed -> mismos artifacts.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import flow.core as flow_core
import flow.runtime as flow_runtime
from flow.render import render_gif, render_image, render_session_gif

from flowgen.core.compile import compile_spec
from flowgen.core.scan import scan
from flowgen.core.spec import provider_factory, validate_spec

OUTPUT_DIR = "flowgen-output"


def _layout_is_valid(layout: str) -> bool:
    return layout in ("arena", "split", "session")


def visualize_repo(
    repo_dir: str | Path,
    output_dir: str | Path,
    provider: str = "deterministic",
    seed: int = 42,
    max_ticks: int = 10000,
    scale: int = 4,
) -> dict[str, Any]:
    """Pipeline completo. Devuelve manifest con rutas y metadata."""
    out = Path(output_dir) or Path(OUTPUT_DIR)
    out.mkdir(parents=True, exist_ok=True)

    model = scan(repo_dir)
    spec_provider = provider_factory(provider)
    spec = spec_provider.generate(model)
    errors = validate_spec(spec)
    if errors:
        raise ValueError(f"VisualSpec inválido tras provider: {errors}")

    spec_path = out / "visual-spec.json"
    spec.save(spec_path)

    prog_path = out / "program.flow"
    compile_meta = compile_spec(spec, prog_path)

    trace_path = out / "execution.trace.json"
    cfg = flow_core.FlowConfig(max_ticks=max_ticks, seed=seed)
    trace = flow_runtime.run_program(str(prog_path), config=cfg, seed=seed)
    trace.save(trace_path)

    layout = spec.layout if _layout_is_valid(spec.layout) else "arena"
    preview_path = out / "preview.png"
    render_image(trace, preview_path, layout=layout, scale=scale)

    gif_path = out / "session.gif"
    if layout == "session":
        render_session_gif(
            trace, gif_path, program_name=prog_path.name,
            scale=scale, max_frames=220, duration_ms=85,
        )
    else:
        render_gif(trace, gif_path, layout=layout, scale=scale, max_frames=160)

    manifest = {
        "repo": str(Path(repo_dir)),
        "output_dir": str(out),
        "provider": provider,
        "seed": seed,
        "layout": layout,
        "program": str(prog_path),
        "trace": str(trace_path),
        "preview": str(preview_path),
        "gif": str(gif_path),
        "visual_spec": str(spec_path),
        "compile": compile_meta,
        "trace_metadata": trace.metadata,
        "repo_model": model.to_dict(),
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def run_visualize_cli(repo_dir: str, output_dir: str | None, provider: str,
                      seed: int) -> dict[str, Any]:
    return visualize_repo(repo_dir, output_dir or OUTPUT_DIR, provider=provider, seed=seed)