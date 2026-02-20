/*
  datatables-uniform-zoom.js
  Objetivo: mantener tablas DataTables alineadas (thead/tbody) y Responsive recalculado
  cuando el viewport cambia por zoom del navegador, resize, sidebar toggle o cambios de layout.

  Se aplica a TODAS las instancias ya inicializadas en la página.
*/

(function () {
  function forEachDataTable(cb) {
    if (!window.jQuery || !jQuery.fn || !jQuery.fn.dataTable) return;

    try {
      jQuery.fn.dataTable.tables({ visible: true, api: true }).each(function () {
        cb(this);
      });
    } catch (e) {
      // No-op
    }
  }

  function adjustAll() {
    forEachDataTable(function (dt) {
      try {
        dt.columns.adjust();
        if (dt.responsive && typeof dt.responsive.recalc === 'function') {
          dt.responsive.recalc();
        }
      } catch (e) {
        // No-op
      }
    });
  }

  // Debounce simple
  function debounce(fn, wait) {
    var t;
    return function () {
      clearTimeout(t);
      var args = arguments;
      t = setTimeout(function () {
        fn.apply(null, args);
      }, wait);
    };
  }

  var debouncedAdjust = debounce(adjustAll, 120);

  // 1) Resize (incluye cambios por zoom en la mayoría de navegadores)
  window.addEventListener('resize', debouncedAdjust);

  // 2) Zoom en algunos casos cambia devicePixelRatio sin resize consistente
  var lastDpr = window.devicePixelRatio;
  setInterval(function () {
    if (window.devicePixelRatio !== lastDpr) {
      lastDpr = window.devicePixelRatio;
      debouncedAdjust();
    }
  }, 400);

  // 3) Cuando el DOM termina de cargar
  document.addEventListener('DOMContentLoaded', function () {
    setTimeout(adjustAll, 50);
    setTimeout(adjustAll, 300);
  });

  // 4) Cuando Bootstrap abre/cierra modales (cambio de scrollbar/ancho)
  document.addEventListener('shown.bs.modal', function () {
    setTimeout(adjustAll, 50);
  });

  // 5) Sidebar toggle (tu botón ya existe en body.html)
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t) return;
    var btn = t.closest ? t.closest('#sidebarToggle') : null;
    if (btn) {
      setTimeout(adjustAll, 220);
    }
  });

  // Exponer por si algún template quiere llamarlo manualmente
  window.__dtAdjustAll = adjustAll;
})();

