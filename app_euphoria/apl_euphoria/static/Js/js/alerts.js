/* ========================================
   SISTEMA DE ALERTAS CON SWEETALERT2
   Sistema reutilizable para todo el proyecto
   ======================================== */

/**
 * Configuración base para todas las alertas
 */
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

/**
 * Alerta simple con auto-cierre
 * @param {string} message - Mensaje a mostrar
 * @param {string} tag - Tipo: 'success', 'error', 'warning', 'info'
 * @param {number} timer - Tiempo en ms (default: 3000)
 */
function showAlert(message, tag = 'success', timer = 3000) {
    const iconType = {
        'error': 'error',
        'warning': 'warning',
        'info': 'info',
        'success': 'success'
    }[tag] || 'success';

    Swal.fire({
        ...baseConfig,
        icon: iconType,
        title: message,
        showConfirmButton: false,
        timer: timer,
        timerProgressBar: true,
        customClass: {
            ...baseConfig.customClass,
            popup: `alert-popup alert-${tag}`
        }
    });
}

/**
 * Toast notification (esquina superior derecha)
 * @param {string} message - Mensaje a mostrar
 * @param {string} type - Tipo: 'success', 'error', 'warning', 'info'
 * @param {number} timer - Tiempo en ms (default: 3000)
 */
function showToast(message, type = 'success', timer = 3000) {
    const Toast = Swal.mixin({
        toast: true,
        position: 'top-end',
        showConfirmButton: false,
        timer: timer,
        timerProgressBar: true,
        didOpen: (toast) => {
            toast.addEventListener('mouseenter', Swal.stopTimer);
            toast.addEventListener('mouseleave', Swal.resumeTimer);
        }
    });

    Toast.fire({
        icon: type,
        title: message
    });
}

/**
 * Alerta de confirmación con botones SI/NO
 * @param {string} title - Título de la alerta
 * @param {string} text - Texto descriptivo
 * @param {string} confirmText - Texto del botón confirmar (default: 'Sí, continuar')
 * @param {string} cancelText - Texto del botón cancelar (default: 'Cancelar')
 * @returns {Promise<boolean>} - true si confirma, false si cancela
 */
async function showConfirm(title, text, confirmText = 'Sí, continuar', cancelText = 'Cancelar') {
    const result = await Swal.fire({
        ...baseConfig,
        title: title,
        text: text,
        icon: 'question',
        showCancelButton: true,
        confirmButtonText: confirmText,
        cancelButtonText: cancelText,
        reverseButtons: true
    });

    return result.isConfirmed;
}

/**
 * Alerta de confirmación para acciones destructivas (eliminar, etc.)
 * @param {string} title - Título (default: '¿Estás seguro?')
 * @param {string} text - Texto descriptivo
 * @param {string} confirmText - Texto del botón (default: 'Sí, eliminar')
 * @returns {Promise<boolean>}
 */
async function showDeleteConfirm(title = '¿Estás seguro?', text = 'Esta acción no se puede deshacer', confirmText = 'Sí, eliminar') {
    const result = await Swal.fire({
        ...baseConfig,
        title: title,
        text: text,
        icon: 'warning',
        showCancelButton: true,
        confirmButtonText: confirmText,
        cancelButtonText: 'Cancelar',
        reverseButtons: true,
        customClass: {
            ...baseConfig.customClass,
            confirmButton: 'alert-confirm-btn btn-danger'
        }
    });

    return result.isConfirmed;
}

/**
 * Alerta con input de texto
 * @param {string} title - Título de la alerta
 * @param {string} placeholder - Placeholder del input
 * @param {string} inputValue - Valor inicial del input
 * @returns {Promise<string|null>} - Valor ingresado o null si cancela
 */
async function showInputAlert(title, placeholder = '', inputValue = '') {
    const result = await Swal.fire({
        ...baseConfig,
        title: title,
        input: 'text',
        inputValue: inputValue,
        inputPlaceholder: placeholder,
        showCancelButton: true,
        confirmButtonText: 'Aceptar',
        cancelButtonText: 'Cancelar',
        inputValidator: (value) => {
            if (!value) {
                return 'Este campo es obligatorio';
            }
        }
    });

    return result.isConfirmed ? result.value : null;
}

/**
 * Alerta con textarea
 * @param {string} title - Título de la alerta
 * @param {string} placeholder - Placeholder del textarea
 * @returns {Promise<string|null>}
 */
async function showTextareaAlert(title, placeholder = '') {
    const result = await Swal.fire({
        ...baseConfig,
        title: title,
        input: 'textarea',
        inputPlaceholder: placeholder,
        showCancelButton: true,
        confirmButtonText: 'Aceptar',
        cancelButtonText: 'Cancelar',
        inputValidator: (value) => {
            if (!value) {
                return 'Este campo es obligatorio';
            }
        }
    });

    return result.isConfirmed ? result.value : null;
}

/**
 * Alerta con select/dropdown
 * @param {string} title - Título de la alerta
 * @param {Object} options - Objeto con opciones {value: 'label'}
 * @returns {Promise<string|null>}
 */
async function showSelectAlert(title, options) {
    const result = await Swal.fire({
        ...baseConfig,
        title: title,
        input: 'select',
        inputOptions: options,
        showCancelButton: true,
        confirmButtonText: 'Aceptar',
        cancelButtonText: 'Cancelar',
        inputValidator: (value) => {
            if (!value) {
                return 'Debes seleccionar una opción';
            }
        }
    });

    return result.isConfirmed ? result.value : null;
}

/**
 * Alerta de carga/loading
 * @param {string} title - Título (default: 'Procesando...')
 * @param {string} text - Texto descriptivo
 */
function showLoading(title = 'Procesando...', text = 'Por favor espera') {
    Swal.fire({
        ...baseConfig,
        title: title,
        text: text,
        allowOutsideClick: false,
        allowEscapeKey: false,
        showConfirmButton: false,
        didOpen: () => {
            Swal.showLoading();
        }
    });
}

/**
 * Cerrar la alerta de loading
 */
function closeLoading() {
    Swal.close();
}

/**
 * Alerta de éxito con animación
 * @param {string} title - Título
 * @param {string} text - Texto descriptivo
 */
function showSuccess(title, text = '') {
    Swal.fire({
        ...baseConfig,
        icon: 'success',
        title: title,
        text: text,
        showConfirmButton: true,
        confirmButtonText: 'Aceptar',
        timer: 5000,
        timerProgressBar: true
    });
}

/**
 * Alerta de error
 * @param {string} title - Título
 * @param {string} text - Texto descriptivo del error
 */
function showError(title, text = '') {
    Swal.fire({
        ...baseConfig,
        icon: 'error',
        title: title,
        text: text,
        showConfirmButton: true,
        confirmButtonText: 'Entendido'
    });
}

/**
 * Alerta personalizada con HTML
 * @param {string} title - Título
 * @param {string} html - Contenido HTML
 * @param {string} icon - Tipo de icono (opcional)
 */
function showCustomAlert(title, html, icon = null) {
    const config = {
        ...baseConfig,
        title: title,
        html: html,
        showConfirmButton: true,
        confirmButtonText: 'Aceptar'
    };

    if (icon) {
        config.icon = icon;
    }

    Swal.fire(config);
}

/**
 * Procesar mensajes de Django (para integración con messages framework)
 */
function processDjangoMessages() {
    const messageContainer = document.querySelector('.django-messages');
    if (!messageContainer) return;

    const messages = messageContainer.querySelectorAll('.message');
    messages.forEach(msg => {
        const tag = msg.getAttribute('data-tag') || 'info';
        const text = msg.textContent.trim();

        if (text) {
            showAlert(text, tag);
        }
    });

    // Ocultar el contenedor de mensajes
    messageContainer.style.display = 'none';
}

// Auto-procesar mensajes de Django al cargar la página
document.addEventListener('DOMContentLoaded', processDjangoMessages);

// Exportar funciones si se usa módulos ES6
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        showAlert,
        showToast,
        showConfirm,
        showDeleteConfirm,
        showInputAlert,
        showTextareaAlert,
        showSelectAlert,
        showLoading,
        closeLoading,
        showSuccess,
        showError,
        showCustomAlert,
        processDjangoMessages
    };
}
