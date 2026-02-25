from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RouteDecision:
    route: str  # 'db' | 'manual' | 'blocked'
    intent: Optional[str] = None
    arg: Optional[str] = None


_OUT_OF_SCOPE_PATTERNS = [
    r"\bclima\b",
    r"\btiempo\b",
    r"\btemperatura\b",
    r"\bnoticias\b",
    r"\bdolar\b",
    r"\beuro\b",
    r"\bbitcoin\b",
    r"\btr[aá]fico\b",
    r"\bgoogle\b",
    r"\bwikipedia\b",
]


def _norm(s: str) -> str:
    s = " ".join((s or "").strip().split())
    s = s.lower()
    # quitar tildes para robustez: cuántos == cuantos
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s


def is_out_of_scope(question: str) -> bool:
    q = _norm(question)
    return any(re.search(p, q) for p in _OUT_OF_SCOPE_PATTERNS)


def decide_route(question: str) -> RouteDecision:
    q = " ".join((question or "").strip().split())
    qn = _norm(q)

    if not qn:
        return RouteDecision(route="blocked")

    # Bloquear temas externos
    if is_out_of_scope(q):
        return RouteDecision(route="blocked")

    # Intenciones DB (conteos)
    tokens_conteo = ("cuanto", "cuantos", "cantidad", "total", "numero")
    if any(t in qn for t in tokens_conteo):
        if "cliente" in qn:
            return RouteDecision(route="db", intent="contar_clientes")
        if "producto" in qn:
            return RouteDecision(route="db", intent="contar_productos")
        if "venta" in qn:
            return RouteDecision(route="db", intent="contar_ventas")

    # Stock
    if ("stock" in qn or "existencia" in qn or "inventario" in qn) and "producto" in qn:
        # Intentar extraer nombre: "stock del producto X" / "existencias de X"
        m = re.search(r"(?:stock|existencias|inventario)\s+(?:del\s+|de\s+)?(?:producto\s+)?(.+)$", q, re.IGNORECASE)
        arg = m.group(1).strip() if m else None
        return RouteDecision(route="db", intent="consultar_stock_producto", arg=arg)

    # Por defecto: manual / RAG
    return RouteDecision(route="manual")
