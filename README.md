# FlowGen

![FlowGen visualizando FLOW](flowgen-flow.gif)

**FlowGen** — capa experimental encima de **FLOW** (Image-as-Vector-Field Esolang).

Pipeline M0: escanea un repositorio (solo lectura, con evidencia) → genera un
`VisualSpec` validado → lo compila a un programa FLOW (PNG) → lo ejecuta en la
VM REAL de FLOW → produce `ExecutionTrace` + preview + GIF animado.

```
repo (solo lectura)
    ↓ scan (evidencia, nunca ejecuta código)
RepoModel
    ↓ provider (determinista; LLM = stub M1+)
VisualSpec (schema validado, nunca texto libre al renderer)
    ↓ compile
program.flow (PNG — el programa ES la imagen)
    ↓ ejecución REAL
execution.trace.json
    ↓ renderers FLOW (consumen SOLO el trace)
preview.png + session.gif
```

FlowGen **NO modifica FLOW**: lo usa como librería.

## Instalación

```bash
pip install -e ../FLOW
pip install -e .
```

## CLI

```bash
# Escanear un repo (solo lectura) -> modelo JSON
flowgen scan <repo> --output model.json

# Pipeline completo
flowgen visualize <repo> --output flowgen-output --provider deterministic --seed 42

# Validar un VisualSpec
flowgen validate spec.json
```

## Outputs de `visualize`

| Archivo | Contenido |
|---------|-----------|
| `visual-spec.json` | Spec validado (schema v1) |
| `program.flow` | Programa FLOW (bytes PNG) |
| `execution.trace.json` | ExecutionTrace de la VM real |
| `preview.png` | Render estático |
| `session.gif` | GIF animado (frames = eventos reales) |
| `manifest.json` | Rutas + metadata + modelo del repo |

## Determinismo

Mismo repo + mismo seed ⇒ mismos artifacts (programa byte a byte, trace
semánticamente idéntico). El spec NO depende del seed (solo RAND lo usa).

## Providers

| Provider | Estado |
|----------|--------|
| `deterministic` | Deriva el spec de la evidencia del scan (lenguajes, componentes, imports, entrypoints) |
| `llm` | Stub — `NotImplementedError` en M0. Siempre pasará por `validate_spec` |

## Tests

```bash
python -m pytest tests/ -v
```

- scan: solo lectura, evidencia, ignorar VCS/caches, lenguajes, imports
- spec: validación de schema (layout/acciones/colores/arena), providers
- pipeline: artifacts completos, programa PNG, trace real ordenado, GIF >= 2
  frames, determinismo (mismo seed), independencia del spec del seed
- cli: scan / visualize / validate

## Licencia

Dominio público / CC0. Mismo espíritu que FLOW.

---

### Meta: FlowGen visualizando a sí mismo

![FlowGen self-visualizing](flowgen-self.gif)

*Generado con `flowgen visualize . --provider deterministic --seed 420`*
