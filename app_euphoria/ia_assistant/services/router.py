from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RouteDecision:
    route: str          # 'db' | 'manual' | 'blocked'
    intent: Optional[str] = None
    arg: Optional[str] = None


# Temas completamente ajenos al sistema
_OUT_OF_SCOPE_PATTERNS = [
    r"\bclima\b", r"\btemperatura\b", r"\bnoticias?\b",
    r"\bdolar(es)?\b", r"\beuro(s)?\b", r"\bbitcoin\b", r"\bcriptomoned",
    r"\btrafico\b", r"\bgoogle\b", r"\bwikipedia\b", r"\byoutube\b",
    r"\bfacebook\b", r"\binstagram\b", r"\btiktok\b", r"\btwitter\b",
    r"\bchiste\b", r"\bpoema\b", r"\breceta\b", r"\bdeporte\b",
    r"\bfutbol\b", r"\bpolitica\b", r"\belecciones?\b",
    r"\bcomo\s+(cocinar|hacer|preparar)\b",
    r"\bque\s+es\s+(la|el|un|una)\b",
    r"\bexplica(me)?\s+(la|el|un|una)\b",
    r"\btraduce\b", r"\ben\s+ingles\b",
]


def _norm(s: str) -> str:
    """Normaliza: minúsculas, sin tildes, espacios simples."""
    s = " ".join((s or "").strip().split()).lower()
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def _out_of_scope(qn: str) -> bool:
    return any(re.search(p, qn) for p in _OUT_OF_SCOPE_PATTERNS)


def decide_route(question: str) -> RouteDecision:
    q  = " ".join((question or "").strip().split())   # original limpio
    qn = _norm(q)                                      # normalizado

    if not qn:
        return RouteDecision(route="blocked")

    if _out_of_scope(qn):
        return RouteDecision(route="blocked")

    # ── RESUMEN / ESTADÍSTICAS GENERALES ─────────────────────────────────────
    if any(t in qn for t in (
        "resumen general", "resumen del sistema", "dame un resumen",
        "estadistica", "estadisticas", "panorama general",
        "estado del sistema", "como va el negocio", "como esta el negocio",
        "informe general", "reporte general",
    )):
        return RouteDecision(route="db", intent="resumen_general_sistema")

    # ── TENDENCIAS ────────────────────────────────────────────────────────────
    if any(t in qn for t in ("tendencia", "tendencias", "ultimas semanas", "por semana")):
        if any(t in qn for t in ("venta", "ventas", "ingreso", "ingresos", "ganancia")):
            return RouteDecision(route="db", intent="tendencia_ventas_ultimas_semanas")

    # ── INGRESOS / GANANCIAS ──────────────────────────────────────────────────
    if any(t in qn for t in ("ingreso", "ingresos", "recaudo", "recaudado", "ganancia", "ganancias", "dinero", "facturado")):
        if any(t in qn for t in ("semana", "esta semana", "semanal")):
            return RouteDecision(route="db", intent="ingresos_semana")
        if any(t in qn for t in ("mes", "este mes", "mensual")):
            return RouteDecision(route="db", intent="ingresos_mes")
        # Si no especifica, dar el del mes
        return RouteDecision(route="db", intent="ingresos_mes")

    # ── PRODUCTOS MÁS VENDIDOS ────────────────────────────────────────────────
    if any(t in qn for t in ("mas vendido", "mas vendidos", "producto mas", "productos mas",
                              "top producto", "top productos", "mejor vendido")):
        return RouteDecision(route="db", intent="productos_mas_vendidos")

    # ── PRODUCTOS VENDIDOS SEMANA ─────────────────────────────────────────────
    if any(t in qn for t in ("vendido", "vendidos")) and "producto" in qn and "semana" in qn:
        return RouteDecision(route="db", intent="productos_vendidos_semana")

    # ── TOP CLIENTES ──────────────────────────────────────────────────────────
    if any(t in qn for t in ("top cliente", "top clientes", "mejor cliente", "mejores clientes",
                              "cliente que mas", "clientes que mas", "mayor compra", "mas fiel")):
        return RouteDecision(route="db", intent="top_clientes_por_compras")

    # ── CANAL PRESENCIAL VS WEB ───────────────────────────────────────────────
    if any(t in qn for t in ("presencial", "canal", "canales", "origen")):
        if any(t in qn for t in ("venta", "ventas", "pedido", "pedidos")):
            return RouteDecision(route="db", intent="pedidos_presencial_vs_web")

    # ── STOCK / INVENTARIO ────────────────────────────────────────────────────
    if any(t in qn for t in ("stock", "existencia", "existencias")):
        if any(t in qn for t in ("bajo", "bajos", "poco", "pocos", "minimo", "escaso", "agotando")):
            return RouteDecision(route="db", intent="productos_stock_bajo")
        if any(t in qn for t in ("total", "totales", "general", "global", "todo")):
            return RouteDecision(route="db", intent="inventario_total")
        m = re.search(
            r"(?:stock|existencias?)\s+(?:del?\s+)?(?:producto\s+)?(.+)$", q, re.IGNORECASE
        )
        arg = m.group(1).strip() if m else None
        return RouteDecision(route="db", intent="consultar_stock_producto", arg=arg or "")

    if "inventario" in qn:
        if any(t in qn for t in ("total", "general", "global", "todo", "completo")):
            return RouteDecision(route="db", intent="inventario_total")
        return RouteDecision(route="db", intent="inventario_total")

    # ── AJUSTES DE INVENTARIO ─────────────────────────────────────────────────
    if "ajuste" in qn or "ajustes" in qn:
        if any(t in qn for t in ("ultimo", "ultimos", "reciente", "recientes", "historial")):
            return RouteDecision(route="db", intent="ultimos_ajustes_inventario")
        return RouteDecision(route="db", intent="resumen_ajustes_inventario")

    # ── NUEVOS CLIENTES / USUARIOS ────────────────────────────────────────────
    if any(t in qn for t in ("ultimo", "ultimos", "reciente", "recientes", "nuevo", "nuevos")):
        if any(t in qn for t in ("cliente", "clientes", "usuario", "usuarios", "registrado")):
            return RouteDecision(route="db", intent="ultimos_usuarios_registrados")

    # ── CLIENTES ──────────────────────────────────────────────────────────────
    if "cliente" in qn or "clientes" in qn:
        return RouteDecision(route="db", intent="contar_clientes")

    # ── VENTAS ────────────────────────────────────────────────────────────────
    if "venta" in qn or "ventas" in qn:
        if any(t in qn for t in ("presencial", "web", "desglose", "separar", "canal")):
            return RouteDecision(route="db", intent="contar_ventas_desglose")
        return RouteDecision(route="db", intent="contar_ventas")

    # ── PEDIDOS ───────────────────────────────────────────────────────────────
    if any(t in qn for t in ("pedido", "pedidos", "orden", "ordenes")):
        if any(t in qn for t in ("estado", "estados", "pendiente", "transito", "entregado", "cancelado")):
            return RouteDecision(route="db", intent="pedidos_resumen_estados")
        return RouteDecision(route="db", intent="contar_pedidos")

    # ── PAGOS ─────────────────────────────────────────────────────────────────
    if any(t in qn for t in ("pago", "pagos", "abono", "abonos", "cobro", "cobros")):
        return RouteDecision(route="db", intent="contar_pagos")

    # ── PRODUCTOS ─────────────────────────────────────────────────────────────
    if "producto" in qn or "productos" in qn:
        return RouteDecision(route="db", intent="contar_productos")

    # ── PQR ───────────────────────────────────────────────────────────────────
    if any(t in qn for t in ("pqr", "peticion", "peticiones", "queja", "quejas",
                              "reclamo", "reclamos", "sugerencia", "sugerencias",
                              "atencion al cliente", "solicitud", "solicitudes")):
        if any(t in qn for t in ("pendiente", "pendientes", "sin atender", "sin responder", "abierto")):
            return RouteDecision(route="db", intent="pqr_pendientes")
        if any(t in qn for t in ("tipo", "tipos", "clase", "clases", "por tipo")):
            return RouteDecision(route="db", intent="pqr_por_tipo")
        if any(t in qn for t in ("estado", "estados", "por estado")):
            return RouteDecision(route="db", intent="pqr_por_estado")
        return RouteDecision(route="db", intent="contar_pqr")

    # ── PROVEEDORES ───────────────────────────────────────────────────────────
    if "proveedor" in qn or "proveedores" in qn:
        if any(t in qn for t in ("lista", "listar", "ver", "mostrar", "cuales", "quienes", "nombre")):
            return RouteDecision(route="db", intent="listar_proveedores")
        return RouteDecision(route="db", intent="contar_proveedores")

    # ── COMPRAS ───────────────────────────────────────────────────────────────
    if "compra" in qn or "compras" in qn:
        if any(t in qn for t in ("reciente", "recientes", "ultima", "ultimas", "ultimo")):
            return RouteDecision(route="db", intent="compras_recientes")
        if any(t in qn for t in ("gasto", "gastos", "costo", "cuanto", "total")):
            return RouteDecision(route="db", intent="gasto_compras_mes")
        return RouteDecision(route="db", intent="contar_compras")

    # ── FACTURAS ─────────────────────────────────────────────────────────────
    if "factura" in qn or "facturas" in qn:
        if any(t in qn for t in ("pendiente", "pendientes", "sin enviar")):
            return RouteDecision(route="db", intent="facturas_pendientes")
        if any(t in qn for t in ("total", "ingreso", "ingresos", "mes", "cuanto")):
            return RouteDecision(route="db", intent="ingresos_facturas_mes")
        return RouteDecision(route="db", intent="contar_facturas")

    # ── VENDEDORES ────────────────────────────────────────────────────────────
    if "vendedor" in qn or "vendedores" in qn:
        if any(t in qn for t in ("ranking", "mejor", "mejores", "top", "mas vende", "mas ventas", "rendimiento")):
            return RouteDecision(route="db", intent="ranking_vendedores")
        if any(t in qn for t in ("lista", "listar", "ver", "mostrar", "activo", "activos", "nombre")):
            return RouteDecision(route="db", intent="listar_vendedores")
        return RouteDecision(route="db", intent="contar_vendedores")

    # ── ADMINISTRADORES ───────────────────────────────────────────────────────
    if any(t in qn for t in ("administrador", "administradores")):
        return RouteDecision(route="db", intent="contar_administradores")


    # ── CATEGORÍAS ────────────────────────────────────────────────────────────
    if "categoria" in qn or "categorias" in qn:
        if any(t in qn for t in ("lista", "listar", "ver", "mostrar", "cuales", "nombre")):
            return RouteDecision(route="db", intent="listar_categorias")
        return RouteDecision(route="db", intent="contar_categorias")

    # ── MARCAS ────────────────────────────────────────────────────────────────
    if "marca" in qn or "marcas" in qn:
        if any(t in qn for t in ("lista", "listar", "ver", "mostrar", "cuales", "nombre")):
            return RouteDecision(route="db", intent="listar_marcas")
        return RouteDecision(route="db", intent="contar_marcas")

    # ── CONTEOS GENÉRICOS (cuántos / cuántas / total / hay) ───────────────────
    _CONTEO = ("cuanto", "cuantos", "cuanta", "cuantas", "total de", "numero de", "hay")
    if any(t in qn for t in _CONTEO):
        if "cliente" in qn:   return RouteDecision(route="db", intent="contar_clientes")
        if "producto" in qn:  return RouteDecision(route="db", intent="contar_productos")
        if "venta" in qn:     return RouteDecision(route="db", intent="contar_ventas")
        if "pago" in qn:      return RouteDecision(route="db", intent="contar_pagos")
        if "pedido" in qn:    return RouteDecision(route="db", intent="contar_pedidos")
        if "proveedor" in qn: return RouteDecision(route="db", intent="contar_proveedores")
        if "factura" in qn:   return RouteDecision(route="db", intent="contar_facturas")
        if any(t in qn for t in ("pqr", "queja", "reclamo", "peticion", "sugerencia")):
            return RouteDecision(route="db", intent="contar_pqr")
        if "vendedor" in qn:      return RouteDecision(route="db", intent="contar_vendedores")
        if "categoria" in qn:     return RouteDecision(route="db", intent="contar_categorias")
        if "marca" in qn:         return RouteDecision(route="db", intent="contar_marcas")
        if "ajuste" in qn:        return RouteDecision(route="db", intent="resumen_ajustes_inventario")
        if "administrador" in qn: return RouteDecision(route="db", intent="contar_administradores")
        if "compra" in qn:        return RouteDecision(route="db", intent="contar_compras")

    # No reconocido → ruta "manual" (el agente devolverá mensaje local)
    return RouteDecision(route="manual")
