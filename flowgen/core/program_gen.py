"""
FlowGen — Generación de programas FLOW.

Capa experimental encima de FLOW core. No modifica FLOW.
Usa FLOW como librería: genera PNGs programa, los ejecuta vía runtime,
y produce artifacts (traces, renders).
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image

import flow.core as flow_core
import flow.runtime as flow_runtime


@dataclass
class GenConfig:
    """Configuración para generadores de programas."""
    width: int = 64
    height: int = 64
    seed: Optional[int] = None

    def __post_init__(self):
        if self.seed is not None:
            random.seed(self.seed)
            np.random.seed(self.seed)


def make_blank_flow_image(w: int, h: int, bg_rgb: tuple[int, int, int] = (128, 128, 0)) -> Image.Image:
    """Imagen base FLOW: R=128, G=128 (vector nulo), B=0 (sin instrucciones)."""
    img = Image.new("RGB", (w, h), bg_rgb)
    return img


def write_vector_field(
    img: Image.Image,
    vx_fn: callable,
    vy_fn: callable,
    channels: tuple[str, str] = ("R", "G")
) -> None:
    """Escribe campo vectorial en canales R/G usando funciones (x,y)->[-1,1]."""
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            vx = vx_fn(x, y)
            vy = vy_fn(x, y)
            r_val = int((vx + 1.0) * 127.5)
            g_val = int((vy + 1.0) * 127.5)
            r_val = max(0, min(255, r_val))
            g_val = max(0, min(255, g_val))
            b_val = px[x, y][2] if len(px[x, y]) == 3 else 0
            px[x, y] = (r_val, g_val, b_val)


def write_scalar_field(
    img: Image.Image,
    value_fn: callable,
    channel: str = "B"
) -> None:
    """Escribe campo escalar (instrucciones/datos) en canal B."""
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            val = int(value_fn(x, y))
            val = max(0, min(255, val))
            r, g, b = px[x, y]
            if channel == "B":
                px[x, y] = (r, g, val)
            elif channel == "R":
                px[x, y] = (val, g, b)
            elif channel == "G":
                px[x, y] = (r, val, b)


def make_spiral_program(config: GenConfig, output_path: Path) -> dict:
    """Genera un programa vórtice + spawns en anillo (estilo vortex.png)."""
    w, h = config.width, config.height
    img = make_blank_flow_image(w, h)
    cx, cy = w // 2, h // 2

    # Campo vectorial: vórtice tangencial
    def vx_fn(x, y):
        dx, dy = x - cx, y - cy
        r = (dx*dx + dy*dy)**0.5
        return -dy / r if r > 1 else 0.0

    def vy_fn(x, y):
        dx, dy = x - cx, y - cy
        r = (dx*dx + dy*dy)**0.5
        return dx / r if r > 1 else 0.0

    write_vector_field(img, vx_fn, vy_fn)

    # Spawns en anillo: SPLIT (8) + vector tangencial en R,G
    n_spawns = 8
    for i in range(n_spawns):
        angle = i * 2 * 3.14159265 / n_spawns
        x = int(cx + 3 * np.cos(angle))
        y = int(cy + 3 * np.sin(angle))
        if 0 <= x < w and 0 <= y < h:
            vx_t = -np.sin(angle)
            vy_t = np.cos(angle)
            r_val = int((vx_t + 1.0) * 127.5)
            g_val = int((vy_t + 1.0) * 127.5)
            # SPLIT (8) + vector tangencial + spawn marker (B=255)
            px = img.load()
            px[x, y] = (r_val, g_val, 255)

    img.save(output_path)
    return {"type": "spiral", "spawns": n_spawns, "center": (cx, cy), "radius": 3}


def make_hello_program(config: GenConfig, output_path: Path) -> dict:
    """Genera hello_flow (partícula → INC×5 → WRITE → HALT)."""
    w, h = config.width, config.height
    img = make_blank_flow_image(w, h, (128, 128, 0))
    px = img.load()

    # Spawn en (2,2)
    px[2, 2] = (128, 128, 255)

    # Campo: empuje a la derecha (R=255) en fila y=2
    for x in range(2, 11):
        px[x, 2] = (255, 128, 0)

    # Programa en B: INC×5, WRITE, HALT
    px[3, 2] = (255, 128, 2)   # INC
    px[4, 2] = (255, 128, 2)
    px[5, 2] = (255, 128, 2)
    px[6, 2] = (255, 128, 2)
    px[7, 2] = (255, 128, 2)   # 5 INCs
    px[8, 2] = (255, 128, 5)   # WRITE
    px[9, 2] = (255, 128, 0)   # HALT

    # Spawn marker
    px[2, 2] = (255, 128, 255)

    img.save(output_path)
    return {"type": "hello", "spawn": (2, 2), "program_length": 7}


def run_program_and_trace(program_path: Path, seed: int = 42, max_ticks: int = 10000) -> flow_runtime.ExecutionTrace:
    """Ejecuta programa FLOW y devuelve ExecutionTrace."""
    trace = flow_runtime.run_program(str(program_path), seed=seed, config=flow_core.FlowConfig(max_ticks=max_ticks))
    return trace


def generate_and_run(gen_type: str, output_dir: Path, seed: int = 42) -> dict:
    """Genera programa, ejecuta, guarda trace. Retorna metadata."""
    config = GenConfig(seed=seed)
    output_dir.mkdir(parents=True, exist_ok=True)

    prog_path = output_dir / f"{gen_type}_seed{seed}.png"
    trace_path = output_dir / f"{gen_type}_seed{seed}_trace.json"

    if gen_type == "spiral":
        meta = make_spiral_program(config, prog_path)
    elif gen_type == "hello":
        meta = make_hello_program(config, prog_path)
    else:
        raise ValueError(f"Tipo desconocido: {gen_type}")

    trace = run_program_and_trace(prog_path, seed=seed)
    trace.save(trace_path)

    return {
        "generator": gen_type,
        "program": str(prog_path),
        "trace": str(trace_path),
        "meta": meta,
        "seed": seed,
        "trace_metadata": trace.metadata,
    }


if __name__ == "__main__":
    import sys
    from pathlib import Path

    out = Path("experiments/generated")
    out.mkdir(parents=True, exist_ok=True)

    for seed in [42, 123, 999]:
        for gtype in ["spiral", "hello"]:
            res = generate_and_run(gtype, out / gtype, seed=seed)
            print(f"Generado: {res['program']} -> trace: {res['trace']}")