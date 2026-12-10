// Dentro de tu función de enviar mensaje:
const url = `/ia/ayuda/?pregunta=${encodeURIComponent(texto_usuario)}`;
// Asegúrate de que termine en / antes del ?

fetch(url)
    .then(response => response.json())
    .then(data => {
        // Renderizar respuesta
    })
    .catch(error => console.error('Error:', error));

/* ─── Asistente IA Euphoria — motor 100% local ─── */
(function () {
    'use strict';

    /* ── Constantes ── */
    var STORAGE_KEY  = 'eup_superuser_chat_{{ request.user.id }}';
    var MAX_MENSAJES = 60;
    var URL_IA       = '/ia/ayuda/';
    var TAB_ACTIVO   = 'eup_tab_superuser_{{ request.user.id }}';

    /* ── Estado ── */
    let tabActual = sessionStorage.getItem(TAB_ACTIVO) || 'chat';
    let ventanaAbierta = false;

    /* ── Elementos DOM ── */
    const win      = () => document.getElementById('eup-window');
    const chatBody = () => document.getElementById('eup-chat-body');
    const input    = () => document.getElementById('eup-input');
    const sendBtn  = () => document.getElementById('eup-send');
    const badge    = () => document.getElementById('eup-badge');

    /* HISTORIAL PERSISTENTE (sessionStorage — aislado por rol/usuario)*/
    function cargarHistorial() {
        try {
            return JSON.parse(sessionStorage.getItem(STORAGE_KEY) || '[]');
        } catch { return []; }
    }

    function guardarHistorial(msgs) {
        try {
            // Mantener solo los últimos MAX_MENSAJES
            const recortado = msgs.slice(-MAX_MENSAJES);
            sessionStorage.setItem(STORAGE_KEY, JSON.stringify(recortado));
        } catch {}
    }

    function agregarAlHistorial(tipo, texto) {
        const msgs = cargarHistorial();
        msgs.push({ tipo, texto, ts: Date.now() });
        guardarHistorial(msgs);
    }

    /* RENDERIZADO DE BURBUJAS */
    function crearBurbuja(tipo, texto) {
        const div = document.createElement('div');
        div.className = 'eup-msg ' + (tipo === 'user' ? 'eup-user' : 'eup-bot');
        // Convertir \n en <br> para las respuestas del bot
        div.innerHTML = tipo === 'bot'
            ? texto.replace(/\n/g, '<br>')
            : escHtml(texto);
        return div;
    }

    function escHtml(s) {
        return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }

    function renderizarTodo() {
        const body = chatBody();
        body.innerHTML = '';
        const msgs = cargarHistorial();
        if (msgs.length === 0) {
            body.appendChild(crearBurbuja('bot',
                '👋 ¡Hola! Soy el Asistente IA de <strong>Euphoria</strong>.\n' +
                'Consulta datos internos del sistema desde la pestaña 📋 o escribe tu pregunta.\n' +
                'Tu historial se guarda automáticamente.'
            ));
        } else {
            msgs.forEach(m => body.appendChild(crearBurbuja(m.tipo, m.texto)));
        }
        body.scrollTop = body.scrollHeight;
    }

    /* TABS  — expuesto en window para onclick */
    window.eupTabSwitch = function (tab) {
        tabActual = tab;
        sessionStorage.setItem(TAB_ACTIVO, tab);

        const tabChat     = document.getElementById('tab-chat');
        const tabConsult  = document.getElementById('tab-consultas');
        const chatPanel   = chatBody();
        const footerPanel = document.getElementById('eup-footer');
        const consPanel   = document.getElementById('eup-panel-consultas');

        if (!chatPanel || !footerPanel || !consPanel) return;

        if (tabChat)    tabChat.classList.toggle('active',    tab === 'chat');
        if (tabConsult) tabConsult.classList.toggle('active', tab === 'consultas');

        if (tab === 'chat') {
            chatPanel.style.display   = 'flex';
            footerPanel.style.display = 'flex';
            consPanel.style.display   = 'none';
            chatPanel.scrollTop = chatPanel.scrollHeight;
        } else {
            chatPanel.style.display   = 'none';
            footerPanel.style.display = 'none';
            consPanel.style.display   = 'flex';
        }
    };

    /* ABRIR / CERRAR */
    window.eupToggle = function () {
        ventanaAbierta = !ventanaAbierta;
        win().style.display = ventanaAbierta ? 'flex' : 'none';
        if (ventanaAbierta) {
            ocultarBadge();
            renderizarTodo();
            window.eupTabSwitch(tabActual);
            setTimeout(function() { var i = input(); if(i) i.focus(); }, 80);
        }
    };

    /* ENVIAR PREGUNTA */
    function eupEnviarTexto(texto) {
        if (!texto.trim()) return;

        // Cambiar a tab chat si estamos en consultas
        if (tabActual !== 'chat') window.eupTabSwitch('chat');

        // Mostrar mensaje usuario
        const body = chatBody();
        const burbuja = crearBurbuja('user', texto);
        body.appendChild(burbuja);
        agregarAlHistorial('user', texto);
        body.scrollTop = body.scrollHeight;

        // Indicador "escribiendo..."
        const typing = document.createElement('div');
        typing.className = 'eup-msg eup-typing';
        typing.id = 'eup-typing';
        typing.textContent = '⏳ Consultando...';
        body.appendChild(typing);
        body.scrollTop = body.scrollHeight;

        // Deshabilitar botón
        sendBtn().disabled = true;

        fetch(`${URL_IA}?pregunta=${encodeURIComponent(texto)}`)
            .then(r => r.json())
            .then(data => {
                document.getElementById('eup-typing')?.remove();
                const respuesta = data.respuesta || 'Sin respuesta.';
                body.appendChild(crearBurbuja('bot', respuesta));
                agregarAlHistorial('bot', respuesta);
                body.scrollTop = body.scrollHeight;
                // Mostrar badge si la ventana estaba cerrada
                if (!ventanaAbierta) mostrarBadge();
            })
            .catch(() => {
                document.getElementById('eup-typing')?.remove();
                const err = '❌ Error de conexión con el servidor.';
                body.appendChild(crearBurbuja('bot', err));
                agregarAlHistorial('bot', err);
                body.scrollTop = body.scrollHeight;
            })
            .finally(() => {
                sendBtn().disabled = false;
            });
    }

    /* Llamado desde botones de chips */
    window.eupEnviar = function (texto) {
        window.eupTabSwitch('chat');
        eupEnviarTexto(texto);
    };

    /* Llamado desde botón Enviar / Enter */
    window.eupEnviarInput = function () {
        const inp = input();
        const texto = inp.value.trim();
        if (!texto) return;
        inp.value = '';
        eupEnviarTexto(texto);
    };

    /* LIMPIAR HISTORIAL (con confirmación visual) */
    window.eupConfirmarLimpiar = function () {
        // Mini confirmación inline en el chat
        if (tabActual !== 'chat') window.eupTabSwitch('chat');
        const body = chatBody();

        // Si ya hay un banner de confirmación, no duplicar
        if (document.getElementById('eup-confirm-banner')) return;

        const isDark = document.body.classList.contains('dark-mode') ||
                       document.documentElement.classList.contains('dark-mode');

        const banner = document.createElement('div');
        banner.id = 'eup-confirm-banner';
        banner.style.cssText =
            'border-radius:10px; padding:10px 12px; font-size:12.5px;' +
            'display:flex; flex-direction:column; gap:7px; align-self:stretch;' +
            'background:' + (isDark ? '#201e30' : '#f3f0ff') + ';' +
            'border:1px solid ' + (isDark ? '#4a3a80' : '#7c3aed') + ';' +
            'color:' + (isDark ? '#c8b0f5' : '#4c2d9a') + ';';
        banner.innerHTML = `
            <span>🗑️ ¿Eliminar todo el historial del chat?</span>
            <div style="display:flex;gap:8px">
                <button onclick="eupLimpiarConfirmado()" style="
                    flex:1; background:#dc3545; color:#fff; border:none;
                    border-radius:7px; padding:5px; font-size:12px; cursor:pointer;">
                    Sí, eliminar
                </button>
                <button onclick="document.getElementById('eup-confirm-banner')?.remove()" style="
                    flex:1; background:#6c757d; color:#fff; border:none;
                    border-radius:7px; padding:5px; font-size:12px; cursor:pointer;">
                    Cancelar
                </button>
            </div>`;
        body.appendChild(banner);
        body.scrollTop = body.scrollHeight;
    };

    window.eupLimpiarConfirmado = function () {
        sessionStorage.removeItem(STORAGE_KEY);
        renderizarTodo();
        mostrarToast('✅ Historial eliminado correctamente');
    };

    /* BADGE Y TOAST */
    function mostrarBadge() {
        const b = badge();
        b.style.display = 'flex';
        b.textContent = '!';
    }
    function ocultarBadge() {
        const b = badge();
        b.style.display = 'none';
    }
    function mostrarToast(msg) {
        const t = document.getElementById('eup-toast');
        t.textContent = msg;
        t.classList.add('show');
        setTimeout(() => t.classList.remove('show'), 2800);
    }

    /* INICIALIZACION */
    function eupInit() {
        // Aplicar tab guardado (sin abrir la ventana)
        window.eupTabSwitch(tabActual);

        // Enter en el input
        var inp = input();
        if (inp && !inp._eupBound) {
            inp._eupBound = true;
            inp.addEventListener('keypress', function(e) {
                if (e.key === 'Enter') eupEnviarInput();
            });
        }

        // Cerrar si se hace clic fuera de la ventana
        if (!window._eupOutsideClick) {
            window._eupOutsideClick = true;
            document.addEventListener('click', function(e) {
                var w = win();
                var launcher = document.getElementById('eup-launcher');
                if (ventanaAbierta && w && launcher &&
                    !w.contains(e.target) && !launcher.contains(e.target)) {
                    ventanaAbierta = false;
                    w.style.display = 'none';
                }
            });
        }
    }

    // Ejecutar cuando el DOM este listo (funciona si ya cargo o esta cargando)
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', eupInit);
    } else {
        eupInit();
    }

})();
