/**
 * notif_target_handler.js
 *
 * Lee parámetros de navegación desde notificaciones y resalta el registro objetivo.
 * Params soportados: notif_id, notif_pk, notif_model, from_notif
 * También soporta sessionStorage: notification_highlight = { pk, model }
 */

(function () {
  "use strict";

  var SEARCH_SELECTORS = [
    "#searchInput",
    "input[name='q']",
    "input[type='search']",
    ".search-input"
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

    if (window.$ && $.fn.dataTable) {
      try {
        var table = $(el).closest(".table").DataTable();
        if (table) {
          table.search(el.value).draw();
        }
      } catch (e) {}
    }

    if (el.form) {
      el.form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    }
  }

  function highlightElement(el) {
    if (!el) return;

    el.scrollIntoView({ behavior: "smooth", block: "center" });
    el.classList.add("notif-highlight-row");

    setTimeout(function () {
      el.classList.remove("notif-highlight-row");
    }, 3500);
  }

  function findTargetRow(pk) {
    if (!pk) return null;

    var byPk = document.querySelector("[data-pk='" + pk + "']");
    if (byPk) return byPk;

    var byId = document.querySelector("[data-id='" + pk + "']");
    if (byId) return byId;

    var rows = document.querySelectorAll("tr");
    for (var i = 0; i < rows.length; i++) {
      var first = rows[i].querySelector("td");
      if (first && first.textContent.trim() === String(pk)) return rows[i];
    }

    var cards = document.querySelectorAll(".card");
    for (var j = 0; j < cards.length; j++) {
      if (cards[j].textContent.includes(String(pk))) return cards[j];
    }

    return null;
  }

  function getHighlightFromSession() {
    try {
      var raw = sessionStorage.getItem("notification_highlight");
      if (!raw) return null;
      var obj = JSON.parse(raw);
      return obj && (obj.pk || obj.model) ? obj : null;
    } catch (e) {
      return null;
    }
  }

  function applyNotifContext() {
    var fromNotif = getParam("from_notif");
    var session = getHighlightFromSession();

    var notifPk = getParam("notif_pk") || (session && session.pk);
    var notifModel = getParam("notif_model") || (session && session.model);
    var notifId = getParam("notif_id");

    if (!fromNotif && !session) return;

    if (notifPk) {
      var searchEl = findFirst(SEARCH_SELECTORS);
      if (searchEl) {
        searchEl.value = notifPk;
        triggerInput(searchEl);
      }
    }

    setTimeout(function () {
      var row = findTargetRow(notifPk);
      if (row) {
        highlightElement(row);
      }
    }, 300);

    setTimeout(function () {
      try {
        sessionStorage.removeItem("notification_highlight");
      } catch (e) {}

      var url = new URL(window.location.href);
      url.searchParams.delete("from_notif");
      url.searchParams.delete("notif_id");
      url.searchParams.delete("notif_pk");
      url.searchParams.delete("notif_model");
      window.history.replaceState({}, document.title, url.toString());
    }, 500);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyNotifContext);
  } else {
    applyNotifContext();
  }
})();