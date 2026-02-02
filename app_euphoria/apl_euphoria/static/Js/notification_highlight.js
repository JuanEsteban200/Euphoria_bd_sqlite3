(function(){
  // Este script debe incluirse en las páginas que muestran tablas.
  // Lee sessionStorage 'notification_highlight' o query params highlight_pk/highlight_model
  function getHighlightFromSession(){
    try{
      const raw = sessionStorage.getItem('notification_highlight');
      if(!raw) return null;
      const obj = JSON.parse(raw);
      return obj && (obj.pk || obj.model) ? obj : null;
    }catch(e){return null}
  }

  function clearHighlight(){
    try{ sessionStorage.removeItem('notification_highlight'); }catch(e){}
  }

  function highlightRow(model, pk){
    // Convención: cada fila de tabla debe tener data-model y data-pk o id con pattern model-<pk>
    if(!pk) return;
    const selector1 = `[data-pk="${pk}"][data-model="${model}"]`;
    const selector2 = `#${model}-${pk}`;
    const el = document.querySelector(selector1) || document.querySelector(selector2) || document.querySelector(`[data-pk="${pk}"]`);
    if(!el) return;

    // Añadir clase, desplazar suavemente y mantener hasta que el usuario haga click en el elemento o navegue
    el.classList.add('notification-highlight');
    el.scrollIntoView({behavior:'smooth', block:'center'});

    // Poner botón pequeño para limpiar el highlight
    let btn = document.createElement('button');
    btn.className = 'btn btn-sm btn-outline-secondary notification-unhighlight-btn';
    btn.textContent = 'Quitar resalte';
    btn.style.marginLeft = '8px';
    btn.addEventListener('click', function(ev){
      ev.stopPropagation();
      el.classList.remove('notification-highlight');
      btn.remove();
      clearHighlight();
    });

    // Insertar el botón al final de la fila (si es tr) o dentro (si es otro contenedor)
    if(el.tagName.toLowerCase() === 'tr'){
      // buscar la última celda
      const lastTd = el.querySelector('td:last-child');
      if(lastTd){ lastTd.appendChild(btn); }
      else { el.appendChild(btn); }
    } else {
      el.appendChild(btn);
    }
  }

  // Ejecutar en DOMContentLoaded
  document.addEventListener('DOMContentLoaded', function(){
    const fromSession = getHighlightFromSession();
    // también soportar query params
    const params = new URLSearchParams(window.location.search);
    let pk = params.get('highlight_pk') || (fromSession && fromSession.pk);
    let model = params.get('highlight_model') || (fromSession && fromSession.model);

    if(pk){
      highlightRow(model || '', pk);
      // no borrar automáticamente: dejamos que el botón lo haga o que navegar quite el resalte
    }
  });
})();

