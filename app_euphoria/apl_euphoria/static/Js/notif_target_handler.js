/**
 * notif_target_handler.js
 *
 * Script reutilizable para consumir parámetros de navegación desde notificaciones.
 * Se encarga de:
 * 1. Leer query params (notif_id, notif_pk, notif_model, from_notif)
 * 2. Aplicar filtro/búsqueda automático
 * 3. Resaltar el registro objetivo
 *
 * Uso: Incluir en el template base o en cada página de gestión/listado
 * <script src="{% static 'js/notif_target_handler.js' %}"></script>
 */

(function () {
  "use strict";

  function qs(id) { return document.getElementById(id); }
  function qsa(sel) { return document.querySelectorAll(sel); }

  // Ajusta estos selectores a tus módulos (en orden de prioridad)
  var SEARCH_SELECTORS = [
    "#searchInput",           // Buscador principal
    "input[name='q']",
    "input[type='search']",
    ".search-input"
  ];

  var ROW_SELECTORS = [
    "[data-pk]",              // Recomendado: filas/cards con data-pk
    "[data-id]",
    "tr[data-id]",
    ".card[data-id]",
    ".table tbody tr"
  ];

  function getParam(name) {
    return new URLSearchParams(window.location.search).get(name);
  }

  function findFirst(selectors) {
    for (var i = 0; i < selectors.length; i++) {
      var el = document.querySelector(selectors[i]);
      if (el) return el;
    }
    return null;
  }

  function triggerInput(el) {
    if (!el) return;

    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));

    // Si el módulo usa DataTables
    if (window.$ && $.fn.dataTable) {
      try {
        var table = $(el).closest(".table").DataTable();
        if (table) {
          table.search(el.value).draw();
        }
      } catch (e) {}
    }

    // Si el módulo usa submit manual
    if (el.form) {
      el.form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    }
  }

  function highlightElement(el) {
    if (!el) return;

    // Scroll suave hacia el elemento
    el.scrollIntoView({ behavior: "smooth", block: "center" });

    // Aplicar clase de resaltado
    el.classList.add("notif-highlight-row");

    // Remover después de 3.5 segundos
    setTimeout(function () {
      el.classList.remove("notif-highlight-row");
    }, 3500);
  }

  function findTargetRow(pk) {
    if (!pk) return null;

    // 1) por data-pk exacto
    var byPk = document.querySelector("[data-pk='" + pk + "']");
    if (byPk) return byPk;

    // 2) por data-id exacto
    var byId = document.querySelector("[data-id='" + pk + "']");
    if (byId) return byId;

    // 3) en tabla: busca el pk en la primera columna
    var rows = document.querySelectorAll("tr");
    for (var i = 0; i < rows.length; i++) {
      var first = rows[i].querySelector("td");
      if (first && first.textContent.trim() === String(pk)) return rows[i];
    }

    // 4) en cards: busca elemento que contenga el pk
    var cards = document.querySelectorAll(".card");
    for (var j = 0; j < cards.length; j++) {
      if (cards[j].textContent.includes(String(pk))) return cards[j];
    }

    return null;
  }

  function applyNotifContext() {
    var fromNotif = getParam("from_notif");
    var notifPk = getParam("notif_pk");
    var notifModel = getParam("notif_model");
    var notifId = getParam("notif_id");

    // Si no viene desde notificación, salir
    if (!fromNotif) return;

    console.log("[notif_target_handler] Aplicando contexto de notificación", {
      notifId: notifId,
      notifPk: notifPk,
      notifModel: notifModel
    });

    // 1) Aplicar filtro/búsqueda si tenemos pk
    if (notifPk) {
      var searchEl = findFirst(SEARCH_SELECTORS);
      if (searchEl) {
        console.log("[notif_target_handler] Búsqueda encontrada, filtrando por:", notifPk);
        searchEl.value = notifPk;
        triggerInput(searchEl);
      }
    }

    // 2) Esperar render y resaltar
    // En páginas con DataTables, esperamos a que dibuje
    setTimeout(function () {
      var row = findTargetRow(notifPk);
      if (row) {
        console.log("[notif_target_handler] Elemento encontrado, resaltando...");
        highlightElement(row);
      } else {
        console.warn("[notif_target_handler] Elemento no encontrado para pk:", notifPk);
      }
    }, 300);

    // 3) Limpiar params para no repetir efecto al refrescar
    setTimeout(function () {
      var url = new URL(window.location.href);
      url.searchParams.delete("from_notif");
      url.searchParams.delete("notif_id");
      url.searchParams.delete("notif_pk");
      url.searchParams.delete("notif_model");
      window.history.replaceState({}, document.title, url.toString());
    }, 500);
  }

  // Ejecutar al cargar la página
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyNotifContext);
  } else {
    applyNotifContext();
  }
})();

