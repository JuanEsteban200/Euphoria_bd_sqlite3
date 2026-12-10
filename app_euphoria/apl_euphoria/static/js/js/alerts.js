/* SISTEMA DE ALERTAS CON SWEETALERT2
   Sistema reutilizable para todo el proyecto */

/* Configuración base compartida */
const baseConfig = {
    background: '#fff',
    color: '#333',
    customClass: {
        popup: 'alert-popup',
        title: 'alert-title',
        htmlContainer: 'alert-content',
        confirmButton: 'alert-confirm-btn',
        cancelButton: 'alert-cancel-btn',
        timerProgressBar: 'alert-bar',
        icon: 'alert-icon',
        input: 'alert-input'
    },
    buttonsStyling: false
};

/* Helper para crear alertas con botones (Confirmar/Cancelar) */
const alertaConBotones = (title, text, icon = 'question', confirmText = 'Aceptar', confirmClass = '') => {
    return Swal.fire({
        ...baseConfig,
        title,
        text,
        icon,
        showCancelButton: true,
        confirmButtonText: confirmText,
        cancelButtonText: 'Cancelar',
        reverseButtons: true,
        customClass: {
            ...baseConfig.customClass,
            confirmButton: `alert-confirm-btn ${confirmClass}`.trim()
        }
    });
};

/* Helper para alertas con inputs */
const alertaConInput = (title, inputType, placeholder = '', options = '') => {
    return Swal.fire({
        ...baseConfig,
        title,
        input: inputType,
        inputValue: options,
        inputPlaceholder: placeholder,
        inputOptions: options,
        showCancelButton: true,
        confirmButtonText: 'Aceptar',
        cancelButtonText: 'Cancelar',
        inputValidator: (value) => !value && 'Este campo es obligatorio'
    });
};

/* ================= FUNCIONES PRINCIPALES ================= */

/** Alerta simple con auto-cierre (tag: success, error, warning, info) */
function showAlert(message, tag = 'success', timer = 3000) {
    const iconType = ['error', 'warning', 'info', 'success'].includes(tag) ? tag : 'success';
    
    Swal.fire({
        ...baseConfig,
        icon: iconType,
        title: message,
        showConfirmButton: false,
        timer,
        timerProgressBar: true,
        customClass: { ...baseConfig.customClass, popup: `alert-popup alert-${tag}` }
    });
}

/** Toast notification (esquina superior derecha) */
function showToast(message, type = 'success', timer = 3000) {
    const Toast = Swal.mixin({
        toast: true,
        position: 'top-end',
        showConfirmButton: false,
        timer,
        timerProgressBar: true,
        didOpen: (toast) => {
            toast.addEventListener('mouseenter', Swal.stopTimer);
            toast.addEventListener('mouseleave', Swal.resumeTimer);
        }
    });

    Toast.fire({ icon: type, title: message });
}

/** Alerta de confirmación (retorna true/false) */
async function showConfirm(title, text, confirmText = 'Sí, continuar') {
    const result = await alertaConBotones(title, text, 'question', confirmText);
    return result.isConfirmed;
}

/** Alerta para acciones destructivas (retorna true/false) */
async function showDeleteConfirm(title = '¿Estás seguro?', text = 'Esta acción no se puede deshacer', confirmText = 'Sí, eliminar') {
    const result = await alertaConBotones(title, text, 'warning', confirmText, 'btn-danger');
    return result.isConfirmed;
}

/** Alerta con Input de Texto */
async function showInputAlert(title, placeholder = '', inputValue = '') {
    const result = await alertaConInput(title, 'text', placeholder, inputValue);
    return result.isConfirmed ? result.value : null;
}

/** Alerta con Textarea */
async function showTextareaAlert(title, placeholder = '') {
    const result = await alertaConInput(title, 'textarea', placeholder);
    return result.isConfirmed ? result.value : null;
}

/** Alerta con Select/Dropdown */
async function showSelectAlert(title, options) {
    const result = await alertaConInput(title, 'select', '', options);
    return result.isConfirmed ? result.value : null;
}

/** Alerta de carga/loading */
function showLoading(title = 'Procesando...', text = 'Por favor espera') {
    Swal.fire({
        ...baseConfig,
        title,
        text,
        allowOutsideClick: false,
        allowEscapeKey: false,
        showConfirmButton: false,
        didOpen: () => Swal.showLoading()
    });
}

/** Cerrar la alerta de loading */
function closeLoading() {
    Swal.close();
}

/** Alerta de éxito con animación (auto-cierre en 5s) */
function showSuccess(title, text = '') {
    Swal.fire({
        ...baseConfig,
        icon: 'success',
        title,
        text,
        showConfirmButton: true,
        confirmButtonText: 'Aceptar',
        timer: 5000,
        timerProgressBar: true
    });
}

/** Alerta de error */
function showError(title, text = '') {
    Swal.fire({
        ...baseConfig,
        icon: 'error',
        title,
        text,
        showConfirmButton: true,
        confirmButtonText: 'Entendido'
    });
}

/** Alerta personalizada con HTML */
function showCustomAlert(title, html, icon = null) {
    Swal.fire({
        ...baseConfig,
        title,
        html,
        icon,
        showConfirmButton: true,
        confirmButtonText: 'Aceptar'
    });
}

/** Procesar mensajes de Django (messages framework) */
function processDjangoMessages() {
    const container = document.querySelector('.django-messages');
    if (!container) return;

    container.querySelectorAll('.message').forEach(msg => {
        const tag = msg.getAttribute('data-tag') || 'info';
        const text = msg.textContent.trim();
        if (text) showAlert(text, tag);
    });

    container.style.display = 'none';
}

// Auto-procesar mensajes de Django al cargar la página
document.addEventListener('DOMContentLoaded', processDjangoMessages);

// Exportar funciones (si se usa como módulo ES6)
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        showAlert, showToast, showConfirm, showDeleteConfirm,
        showInputAlert, showTextareaAlert, showSelectAlert,
        showLoading, closeLoading, showSuccess, showError,
        showCustomAlert, processDjangoMessages
    };
}