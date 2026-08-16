"""Scanner de repositorio — SOLO LECTURA, con evidencia.

Reglas:
- NUNCA ejecuta código del repositorio.
- NUNCA escribe dentro del repositorio escaneado.
- Los lenguajes se detectan por extensión (evidencia directa).
- Los componentes son directorios de primer nivel (heurística 0.5).
- Las relaciones import se registran como evidencia textual (shallow).
- El core no conoce repositorios concretos: solo extensiones y heurísticas.
"""

from __future__ import annotations

import re
from pathlib import Path

from flowgen.core.model import Component, Observation, RepoModel

IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    ".pytest_cache", ".ruff_cache", "dist", "build", ".idea", ".vscode",
    "target", "vendor", ".mypy_cache", ".tox", "flowgen-output",
}
IGNORED_FILES = {"*.pyc", "*.pyo", "*.so", "*.dll", "*.dylib", "*.class", "*.jar"}

EXT_LANGUAGE = {
    ".py": "python", ".pyi": "python",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript",
    ".jsx": "react", ".rb": "ruby", ".go": "go", ".rs": "rust",
    ".java": "java", ".kt": "kotlin", ".c": "c", ".h": "c",
    ".cpp": "cpp", ".cc": "cpp", ".hpp": "cpp",
    ".cs": "csharp", ".php": "php", ".swift": "swift",
    ".sh": "shell", ".bat": "batch", ".ps1": "powershell",
    ".html": "html", ".css": "css", ".scss": "scss",
    ".sql": "sql", ".md": "markdown", ".json": "json",
    ".yaml": "yaml", ".yml": "yaml", ".toml": "toml", ".xml": "xml",
    ".lua": "lua", ".r": "r", ".scala": "scala", ".zig": "zig",
    ".ex": "elixir", ".exs": "elixir", ".erl": "erlang",
    ".hs": "haskell", ".clj": "clojure", ".fs": "fsharp",
}

ENTRYPOINT_NAMES = {"main.py", "app.py", "index.js", "index.ts", "cli.py",
                    "run.py", "server.py", "manage.py", "main.go", "main.rs",
                    "main.c", "main.cpp", "main.java", "main.cs", "main.ts"}

IMPORT_RE = re.compile(
    r"^\s*(?:import\s+([a-zA-Z_][\w.]*)|from\s+([a-zA-Z_][\w.]*)\s+import)",
    re.MULTILINE,
)


def _is_ignored_dir(name: str) -> bool:
    return name in IGNORED_DIRS


def _is_ignored_file(name: str) -> bool:
    import fnmatch

    return any(fnmatch.fnmatch(name, pat) for pat in IGNORED_FILES)


def scan(root: str | Path) -> RepoModel:
    """Escanea un repositorio SOLO LECTURA y devuelve el modelo con evidencia."""
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(f"no es un directorio: {root}")

    model = RepoModel(root=str(root.resolve()))
    languages: dict[str, int] = {}
    imports: dict[str, list[str]] = {}
    observations: list[Observation] = []
    entrypoints: list[str] = []

    files = sorted(root.rglob("*"))
    for f in files:
        if not f.is_file():
            continue
        if _is_ignored_file(f.name):
            continue
        rel = str(f.relative_to(root)).replace("\\", "/")
        parts = rel.split("/")
        if any(_is_ignored_dir(p) for p in parts[:-1]):
            continue

        ext = f.suffix.lower()
        if ext in EXT_LANGUAGE:
            lang = EXT_LANGUAGE[ext]
            languages[lang] = languages.get(lang, 0) + 1
            observations.append(
                Observation(kind="language", detail=lang, path=rel, confidence=1.0)
            )

        if f.name in ENTRYPOINT_NAMES:
            entrypoints.append(rel)
            observations.append(
                Observation(kind="entrypoint", detail=f.name, path=rel, confidence=1.0)
            )

        if ext in (".py", ".pyi"):
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            deps = set()
            for m in IMPORT_RE.finditer(text):
                target = m.group(1) or m.group(2)
                if target and target.split(".")[0] not in (
                    "__future__", "typing", "os", "sys", "math", "random",
                    "json", "re", "pathlib", "dataclasses",
                ):
                    deps.add(target.split(".")[0])
            if deps:
                imports[rel] = sorted(deps)
                for d in deps:
                    observations.append(
                        Observation(
                            kind="import", detail=d, path=rel, confidence=0.7
                        )
                    )

    # componentes: directorios de primer nivel (heurística 0.5)
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        if _is_ignored_dir(d.name):
            continue
        component = Component(name=d.name, kind="directory")
        component.observations.append(
            Observation(
                kind="directory",
                detail="top-level dir",
                path=d.name,
                confidence=0.5,
            )
        )
        files_inside = [f for f in d.rglob("*") if f.is_file()]
        component.metrics = {
            "files": len(files_inside),
            "bytes": sum(f.stat().st_size for f in files_inside),
        }
        model.components.append(component)

    # archivos de primer nivel también son componentes "file"
    for f in sorted(p for p in root.iterdir() if p.is_file()):
        if _is_ignored_file(f.name):
            continue
        component = Component(name=f.name, kind="file")
        component.observations.append(
            Observation(
                kind="file", detail="top-level file",
                path=f.name, confidence=0.5,
            )
        )
        component.metrics = {"bytes": f.stat().st_size}
        model.components.append(component)

    model.languages = dict(sorted(languages.items(), key=lambda kv: -kv[1]))
    model.entrypoints = entrypoints
    model.observations = observations
    model.imports = imports
    return model


DOC_LANGUAGES = {"markdown", "json", "yaml", "toml", "xml", "html", "css", "sql"}


def describe_repo(model: RepoModel) -> dict[str, object]:
    """Resumen descriptivo del modelo (para el provider determinista)."""
    languages = sorted(
        model.languages.items(),
        key=lambda kv: (-kv[1], kv[0] in DOC_LANGUAGES, kv[0]),
    )
    return {
        "languages": list(model.languages),
        "top_language": languages[0][0] if languages else "unknown",
        "n_components": len(model.components),
        "components": [c.name for c in model.components],
        "n_files": sum(model.languages.values()),
        "entrypoints": model.entrypoints,
        "n_imports": sum(len(v) for v in model.imports.values()),
    }