"""Baustein-Editor: Bilder aus verbundenen Bausteinen statt aus Code.

Ein Graph (JSON) wird in eine normale plotart-Skizze übersetzt. Seed, Regler, Varianten und alle
Exporte funktionieren deshalb unverändert. Der Graph steckt als Kommentar am Ende der .py-Datei,
so lässt sich die Skizze später wieder als Bausteine öffnen.

    from plotart.nodes import compile_graph, open_source
    out = compile_graph(graph)       # {"source", "lines", "animated", "warnings"} oder {"error", "node"}
"""
from .catalog import NODES, catalog
from .compiler import GraphError, compile_graph, open_source

__all__ = ["NODES", "GraphError", "catalog", "compile_graph", "open_source"]
