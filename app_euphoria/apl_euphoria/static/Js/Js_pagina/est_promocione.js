function actualizarEstados() {
  const ahora = new Date();

  document.querySelectorAll("td.estado").forEach((celda) => {
    const inicio = new Date(celda.dataset.inicio);
    const fin = new Date(celda.dataset.fin);

    if (!isNaN(inicio) && !isNaN(fin)) {
      if (ahora >= inicio && ahora <= fin) {
        celda.innerHTML = `<span class="estado activa">Activa (hasta ${fin.toLocaleString('es-ES', { hour: '2-digit', minute: '2-digit', hour12: true, day: '2-digit', month: '2-digit', year: 'numeric' })})</span>`;
      } else {
        celda.innerHTML = `<span class="estado expirada">Expirada</span>`;
      }
    } else {
      celda.innerHTML = `<span class="estado sin-fecha">Sin fecha</span>`;
    }
  });
}

// Ejecutar al cargar
document.addEventListener("DOMContentLoaded", actualizarEstados);

// Actualizar la promocion
setInterval(actualizarEstados, 10000);
