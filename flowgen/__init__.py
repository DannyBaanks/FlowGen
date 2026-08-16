"""FlowGen — capa experimental encima de FLOW.

Pipeline M0:
    scan (solo lectura) -> RepoModel (evidencia) -> VisualSpec (validado)
    -> programa FLOW (PNG) -> ejecución REAL (trace) -> preview/GIF.

FlowGen NO modifica FLOW: lo usa como librería.
"""

__version__ = "0.1.0"