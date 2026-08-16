# FlowGen

**FlowGen** — Capa experimental encima de **FLOW** (Image-as-Vector-Field Esolang).

Genera programas FLOW (PNG), los ejecuta vía runtime FLOW, y produce artifacts
deterministas: `ExecutionTrace` (JSON), imágenes, futuros GIFs.

## Arquitectura

```
FLOW core (VM + runtime + trace + CLI)
        ↑ usa como librería
FlowGen    (generadores, experimentos, futuros renderers/GIFs, LLM adapter futuro)
```

FlowGen **NO modifica FLOW**. Usa FLOW como dependencia (`pip install flow`).

## Instalación

```bash
# Requiere FLOW instalado primero
pip install -e ../FLOW
pip install -e .
```

## Uso

```python
from flowgen.core.program_gen import generate_and_run
from pathlib import Path

# Generar programa espiral (vórtice con SPLIT)
res = generate_and_run("spiral", Path("experiments/generated/spiral"), seed=42)
print(f"Programa: {res['program']}")
print(f"Trace: {res['trace']}")

# Generar hello_flow
res = generate_and_run("hello", Path("experiments/generated/hello"), seed=42)
```

## Generadores incluidos

| Tipo | Descripción |
|------|-------------|
| `spiral` | 8 partículas en vórtice con SPLIT + TRACE (estilo `vortex.png`) |
| `hello` | Partícula fluye derecha → INC×5 → WRITE → HALT |

## Outputs

Cada ejecución produce:
- `program.png` — programa FLOW (imagen PNG, el programa ES la imagen)
- `trace.json` — `ExecutionTrace` determinista (metadata, ticks, eventos)
- Metadata en retorno: seed, tipo, trace_metadata

## Tests

```bash
python -m pytest tests/ -v
```

## Roadmap (M2+)

- Renderers: `render/image.py` (PNG final), `render/gif.py` (GIF animado desde trace)
- Split-screen renderer (metadata panel + motion panel)
- LLM adapter (program synthesis via natural language → FLOW PNG)
- ASCII renderer (terminal-style GIFs)

## Licencia

Dominio público / CC0. Mismo espíritu que FLOW.