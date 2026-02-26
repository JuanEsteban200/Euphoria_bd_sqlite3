/* ========================================
   INTERCEPTOR GLOBAL DE SWEETALERT2
   Aplica automáticamente estilos personalizados
   a TODAS las alertas Swal.fire()
   ======================================== */

// Guardar la función original de Swal.fire
const SwalOriginal = Swal.fire;

/**
 * Wrapper que intercepta TODOS los Swal.fire()
 * y aplica automáticamente los estilos personalizados
 * si no tienen customClass definido
 */
Swal.fire = function(...args) {
    let config = args[0];

    // Si no es un objeto o ya tiene customClass, usarlo como está
    if (!config || typeof config !== 'object' || config.customClass) {
        return SwalOriginal.apply(this, args);
    }

    // Aplicar customClass automáticamente
    const baseClasses = {
        popup: 'alert-popup',
        title: 'alert-title',
        htmlContainer: 'alert-content',
        confirmButton: 'alert-confirm-btn',
        cancelButton: 'alert-cancel-btn',
        timerProgressBar: 'alert-bar',
        icon: 'alert-icon',
        input: 'alert-input'
    };

    config.customClass = config.customClass || {};

    // Mergear clases existentes con las nuevas
    Object.keys(baseClasses).forEach(key => {
        if (!config.customClass[key]) {
            config.customClass[key] = baseClasses[key];
        }
    });

    // Asegurar que buttonsStyling sea false
    if (config.buttonsStyling === undefined) {
        config.buttonsStyling = false;
    }

    // Retornar el Swal.fire con la configuración mejorada
    return SwalOriginal.call(this, config);
};

console.log('✅ Interceptor SweetAlert2 cargado - Todos los Swal.fire() usarán estilos personalizados automáticamente');
