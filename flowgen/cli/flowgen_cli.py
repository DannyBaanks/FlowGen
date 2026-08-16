#!/usr/bin/env python3
"""CLI FlowGen — scan / visualize / validate.

  flowgen scan <repo>                    -> modelo + evidencia (JSON)
  flowgen visualize <repo> [--output]    -> pipeline completo (spec, programa,
                                            trace real, preview, GIF)
  flowgen validate <spec.json>           -> valida un VisualSpec
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def cmd_scan(args: argparse.Namespace) -> int:
    from flowgen.core.scan import scan

    model = scan(args.repo)
    data = model.to_dict()
    if args.output:
        Path(args.output).write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"Scan -> {args.output}")
    else:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


def cmd_visualize(args: argparse.Namespace) -> int:
    from flowgen.core.pipeline import visualize_repo

    manifest = visualize_repo(
        args.repo,
        output_dir=args.output,
        provider=args.provider,
        seed=args.seed,
        max_ticks=args.max_ticks,
        scale=args.scale,
    )
    print(json.dumps(
        {
            "provider": manifest["provider"],
            "layout": manifest["layout"],
            "program": manifest["program"],
            "trace": manifest["trace"],
            "preview": manifest["preview"],
            "gif": manifest["gif"],
            "trace_metadata": {
                k: manifest["trace_metadata"].get(k)
                for k in ("ticks", "particles_spawned", "final_alive", "seed")
            },
        },
        indent=2,
        ensure_ascii=False,
    ))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    from flowgen.core.spec import validate_spec

    data = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    errors = validate_spec(data)
    if errors:
        print(f"INVALID: {errors}")
        return 1
    print(f"OK: spec valido (schema v{data.get('schema_version')})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="flowgen", description="FlowGen — repos -> FLOW programs -> real GIFs"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="Escanea un repo (solo lectura)")
    p_scan.add_argument("repo", help="Ruta del repositorio")
    p_scan.add_argument("--output", "-o", help="Guardar modelo JSON")
    p_scan.set_defaults(func=cmd_scan)

    p_viz = sub.add_parser("visualize", help="Pipeline completo: scan -> spec -> programa -> trace -> GIF")
    p_viz.add_argument("repo", help="Ruta del repositorio")
    p_viz.add_argument("--output", "-o", default=None, help="Directorio salida (default flowgen-output/)")
    p_viz.add_argument("--provider", choices=["deterministic", "llm"], default="deterministic")
    p_viz.add_argument("--seed", type=int, default=42)
    p_viz.add_argument("--max-ticks", type=int, default=10000)
    p_viz.add_argument("--scale", type=int, default=4)
    p_viz.set_defaults(func=cmd_visualize)

    p_val = sub.add_parser("validate", help="Valida un VisualSpec JSON")
    p_val.add_argument("spec", help="spec.json")
    p_val.set_defaults(func=cmd_validate)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())