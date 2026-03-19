from .router import decide_route
from .tools_db import (
    # Originales
    contar_clientes, contar_pagos, contar_pedidos, contar_productos,
    contar_ventas, contar_ventas_desglose, consultar_stock_producto,
    ingresos_mes, ingresos_semana, inventario_total, pedidos_resumen_estados,
    productos_stock_bajo, productos_vendidos_semana, ultimos_usuarios_registrados,
    # PQR
    contar_pqr, pqr_por_tipo, pqr_por_estado, pqr_pendientes,
    # Proveedores
    contar_proveedores, listar_proveedores,
    # Compras
    contar_compras, compras_recientes, gasto_compras_mes,
    # Facturas
    contar_facturas, facturas_pendientes, ingresos_facturas_mes,
    # Administradores
    contar_administradores,
    # Vendedores
    contar_vendedores, listar_vendedores, ranking_vendedores,
    # Categorías y Marcas
    contar_categorias, listar_categorias, contar_marcas, listar_marcas,
    # Ajustes de Inventario
    ultimos_ajustes_inventario, resumen_ajustes_inventario,
    # Análisis y Estadísticas
    resumen_general_sistema, tendencia_ventas_ultimas_semanas,
    top_clientes_por_compras, productos_mas_vendidos, pedidos_presencial_vs_web,
)

# ─────────────────────────────────────────────────────────────────────────────
# MENSAJES LOCALES — sin ninguna API externa
# ─────────────────────────────────────────────────────────────────────────────

_FUERA_ALCANCE = (
    "🚫 Esa pregunta no corresponde al sistema Euphoria.\n\n"
    "Solo puedo responder sobre datos internos del negocio:\n"
    "• Ventas, Clientes, Pedidos, Pagos\n"
    "• Productos, Inventario, Ajustes de stock\n"
    "• PQR (Peticiones, Quejas, Reclamos, Sugerencias)\n"
    "• Proveedores, Compras\n"
    "• Facturas, Administradores\n"
    "• Categorías, Marcas\n"
    "• Estadísticas y tendencias del negocio"
)

_NO_RECONOCIDA = (
    "🤔 No reconocí esa consulta. Solo respondo sobre datos internos del sistema Euphoria.\n\n"
    "Prueba con preguntas como:\n"
    "• '¿Cuántos clientes hay?'\n"
    "• '¿Cuáles son los ingresos del mes?'\n"
    "• '¿Qué productos tienen stock bajo?'\n"
    "• '¿Cuántos PQR pendientes hay?'\n"
    "• 'Dame un resumen general del sistema'\n"
    "• 'Tendencia de ventas últimas semanas'\n"
    "• '¿Cuántas facturas pendientes?'\n"
    "• 'Lista de proveedores'\n"
    "• '¿Cuántos vendedores hay?'\n"
    "• 'Lista de vendedores activos'\n"
    "• 'Ranking de vendedores'\n"
)

# ─────────────────────────────────────────────────────────────────────────────
# MAPA intent → tool local (cero llamadas externas)
# ─────────────────────────────────────────────────────────────────────────────
_INTENT_MAP = {
    "contar_clientes":                  lambda _: contar_clientes.run({}),
    "contar_productos":                 lambda _: contar_productos.run({"solo_activos": True}),
    "contar_ventas":                    lambda _: contar_ventas.run({}),
    "contar_ventas_desglose":           lambda _: contar_ventas_desglose.run({}),
    "ingresos_semana":                  lambda _: ingresos_semana.run({"solo_pagadas": True}),
    "ingresos_mes":                     lambda _: ingresos_mes.run({"solo_pagadas": True}),
    "productos_vendidos_semana":        lambda _: productos_vendidos_semana.run({"top_n": 10}),
    "ultimos_usuarios_registrados":     lambda _: ultimos_usuarios_registrados.run({"limite": 5}),
    "productos_stock_bajo":             lambda _: productos_stock_bajo.run({"umbral": 5, "solo_activos": True, "limite": 20}),
    "contar_pagos":                     lambda _: contar_pagos.run({}),
    "contar_pedidos":                   lambda _: contar_pedidos.run({"solo_activos": True}),
    "pedidos_resumen_estados":          lambda _: pedidos_resumen_estados.run({"solo_activos": True}),
    "inventario_total":                 lambda _: inventario_total.run({"solo_activos": True}),
    "consultar_stock_producto":         lambda arg: consultar_stock_producto.run({"nombre_producto": arg or ""}),
    # PQR
    "contar_pqr":                       lambda _: contar_pqr.run({}),
    "pqr_por_tipo":                     lambda _: pqr_por_tipo.run({}),
    "pqr_por_estado":                   lambda _: pqr_por_estado.run({}),
    "pqr_pendientes":                   lambda _: pqr_pendientes.run({}),
    # Proveedores
    "contar_proveedores":               lambda _: contar_proveedores.run({}),
    "listar_proveedores":               lambda _: listar_proveedores.run({"limite": 20}),
    # Compras
    "contar_compras":                   lambda _: contar_compras.run({}),
    "compras_recientes":                lambda _: compras_recientes.run({"limite": 10}),
    "gasto_compras_mes":                lambda _: gasto_compras_mes.run({}),
    # Facturas
    "contar_facturas":                  lambda _: contar_facturas.run({}),
    "facturas_pendientes":              lambda _: facturas_pendientes.run({"limite": 10}),
    "ingresos_facturas_mes":            lambda _: ingresos_facturas_mes.run({}),
    # Administradores
    "contar_administradores":           lambda _: contar_administradores.run({}),
    # Vendedores
    "contar_vendedores":                lambda _: contar_vendedores.run({}),
    "listar_vendedores":                lambda _: listar_vendedores.run({"limite": 20}),
    "ranking_vendedores":               lambda _: ranking_vendedores.run({"limite": 10}),
    # Categorías y Marcas
    "contar_categorias":                lambda _: contar_categorias.run({}),
    "listar_categorias":                lambda _: listar_categorias.run({}),
    "contar_marcas":                    lambda _: contar_marcas.run({}),
    "listar_marcas":                    lambda _: listar_marcas.run({}),
    # Ajustes de Inventario
    "ultimos_ajustes_inventario":       lambda _: ultimos_ajustes_inventario.run({"limite": 10}),
    "resumen_ajustes_inventario":       lambda _: resumen_ajustes_inventario.run({}),
    # Análisis y Estadísticas
    "resumen_general_sistema":          lambda _: resumen_general_sistema.run({}),
    "tendencia_ventas_ultimas_semanas": lambda _: tendencia_ventas_ultimas_semanas.run({"semanas": 4}),
    "top_clientes_por_compras":         lambda _: top_clientes_por_compras.run({"limite": 5}),
    "productos_mas_vendidos":           lambda _: productos_mas_vendidos.run({"limite": 10}),
    "pedidos_presencial_vs_web":        lambda _: pedidos_presencial_vs_web.run({}),
}


def obtener_respuesta_ia(pregunta: str) -> str:
    """
    Motor 100% LOCAL — cero APIs externas, cero LangChain, cero Grok, cero DeepSeek.
    Consulta directamente la BD interna de Euphoria.
    """
    decision = decide_route(pregunta)

    # Tema externo bloqueado
    if decision.route == "blocked":
        return _FUERA_ALCANCE

    # Consulta interna reconocida → ejecutar tool local
    if decision.route == "db":
        fn = _INTENT_MAP.get(decision.intent)
        if fn:
            try:
                return fn(decision.arg)
            except Exception as e:
                print(f"[IA-LOCAL] Error en intent='{decision.intent}': {e}")
                return "❌ Ocurrió un error al consultar la base de datos. Intenta de nuevo."
        return _NO_RECONOCIDA

    # Ruta "manual" → pregunta del sistema no mapeada aún → respuesta local
    return _NO_RECONOCIDA


# ─────────────────────────────────────────────────────────────────────────────
# INTENTS BLOQUEADOS PARA EL ROL VENDEDOR
# ─────────────────────────────────────────────────────────────────────────────

_INTENTS_BLOQUEADOS_VENDEDOR = {
    "contar_vendedores",
    "listar_vendedores",
    "ranking_vendedores",
    "resumen_general_sistema",
}

_MSG_BLOQUEADO_VENDEDOR = (
    "🔒 Esta opción solo está disponible para Administrador o Superusuario.\n\n"
    "Las siguientes consultas están restringidas exclusivamente al rol de Administrador / Superusuario:\n"
    "• Vendedores (listado, total y ranking)\n"
    "• Resumen general del sistema\n\n"
    "Si necesitas esta información, contacta a tu administrador del sistema."
)


def obtener_respuesta_ia_vendedor(pregunta: str) -> str:
    """
    Igual que obtener_respuesta_ia pero bloquea cualquier consulta
    relacionada con vendedores antes de ejecutar el tool.
    Úsalo exclusivamente para el endpoint del rol Vendedor.
    """
    decision = decide_route(pregunta)

    # Tema externo bloqueado
    if decision.route == "blocked":
        return _FUERA_ALCANCE

    # Consulta interna reconocida
    if decision.route == "db":
        # ── Bloqueo de intents de vendedores ──────────────────────────────
        if decision.intent in _INTENTS_BLOQUEADOS_VENDEDOR:
            return _MSG_BLOQUEADO_VENDEDOR

        fn = _INTENT_MAP.get(decision.intent)
        if fn:
            try:
                return fn(decision.arg)
            except Exception as e:
                print(f"[IA-VENDEDOR] Error en intent='{decision.intent}': {e}")
                return "❌ Ocurrió un error al consultar la base de datos. Intenta de nuevo."
        return _NO_RECONOCIDA

    return _NO_RECONOCIDA

