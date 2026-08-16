"""Compilador: VisualSpec (validado) -> programa FLOW (PNG).

Reglas M0:
- El programa ES la imagen: R/G = campo vectorial, B = escalar (instr).
- Compilación determinista: mismo spec -> misma imagen (byte a byte).
- Cada entidad = 1 partícula (spawn marker B=255) + sus acciones como
  celdas de instrucción B sobre un arco tangencial (campo vórtice).
- La partícula fluye por el arco y ejecuta sus acciones en el orden
  del spec; HALT la mata. Todo ocurre en la VM REAL de FLOW.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from flowgen.core.spec import ACTION_CODE, VisualSpec, validate_spec


def compile_spec(spec: VisualSpec | dict, output_path: str | Path) -> dict[str, Any]:
    """Compila un VisualSpec validado a programa FLOW (PNG). Retorna metadata."""
    errors = validate_spec(spec)
    if errors:
        raise ValueError(f"VisualSpec inválido: {errors}")
    if isinstance(spec, dict):
        spec = VisualSpec(
            schema_version=spec["schema_version"],
            title=spec["title"],
            layout=spec["layout"],
            arena=spec["arena"],
            theme=spec["theme"],
            entities=[
                EntityLike(id=e["id"], name=e["name"], kind=e["kind"],
                           actions=e.get("actions", []))
                for e in spec["entities"]
            ],
        )

    w, h = spec.arena["width"], spec.arena["height"]
    bg = tuple(int(c) for c in spec.theme.get("background", [8, 8, 14]))
    img = Image.new("RGB", (w, h), (128, 128, 0))  # R=G=128 -> campo nulo
    px = img.load()

    cx, cy = w / 2, h / 2
    radius = min(w, h) // 4
    n = max(1, len(spec.entities))

    for i, ent in enumerate(spec.entities):
        angle = 2 * math.pi * i / n
        sx = int(cx + radius * math.cos(angle))
        sy = int(cy + radius * math.sin(angle))
        if not (0 <= sx < w and 0 <= sy < h):
            continue

        # vector tangencial en el punto de spawn (campo local)
        vx = -math.sin(angle)
        vy = math.cos(angle)
        r_val = int((vx + 1.0) * 127.5)
        g_val = int((vy + 1.0) * 127.5)
        px[sx, sy] = (r_val, g_val, 255)  # spawn marker

        # acciones a lo largo del arco tangencial (empuje + instr en B)
        for k, action in enumerate(ent.actions, start=1):
            ax = round(sx + vx * k * 2)
            ay = round(sy + vy * k * 2)
            if 0 <= ax < w and 0 <= ay < h:
                code = ACTION_CODE.get(action, 1)
                px[ax, ay] = (r_val, g_val, code)

    # vórtice global débil (R/G) para que las partículas orbiten
    arr = np.array(img, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy)
    safe = r > 1
    with np.errstate(divide="ignore", invalid="ignore"):
        tvx = np.where(safe, -dy / r, 0.0) * 0.35
        tvy = np.where(safe, dx / r, 0.0) * 0.35
    # mezclar: conservar el empuje local de spawn, suavizar el resto
    arr[:, :, 0] = np.where(np.abs(arr[:, :, 0] - 128) > 40, arr[:, :, 0],
                            (tvx + 1.0) * 127.5)
    arr[:, :, 1] = np.where(np.abs(arr[:, :, 1] - 128) > 40, arr[:, :, 1],
                            (tvy + 1.0) * 127.5)
    final = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    final.save(out, format="PNG")

    return {
        "program": str(out),
        "size": [w, h],
        "entities": n,
        "actions_total": sum(len(e.actions) for e in spec.entities),
        "background": list(bg),
    }


class EntityLike:
    def __init__(self, id: str, name: str, kind: str, actions: list[str]):
        self.id = id
        self.name = name
        self.kind = kind
        self.actions = actions