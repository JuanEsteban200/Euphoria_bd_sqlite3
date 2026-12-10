// Función global para expandir/contraer descripciones en tablas
    // Debe estar en el scope global para funcionar con onclick inline
    window.toggleDescripcion = function (descripcionId, button) {
        console.log('toggleDescripcion llamada para:', descripcionId); // Debug

        const descripcionDiv = document.querySelector(`[data-descripcion-id="${descripcionId}"]`);
        const textoBtn = button.querySelector('.texto-btn');
        const iconoBtn = button.querySelector('i');

        if (!descripcionDiv) {
            console.error('No se encontró el elemento con data-descripcion-id:', descripcionId);
            return;
        }

        console.log('Elemento encontrado, clases actuales:', descripcionDiv.className);

        if (descripcionDiv.classList.contains('truncado')) {
            // Expandir
            descripcionDiv.classList.remove('truncado');
            descripcionDiv.classList.add('expandido');
            if (textoBtn) textoBtn.textContent = 'Ver menos';
            button.classList.add('expandido');
            console.log('Descripción expandida');
        } else {
            // Contraer
            descripcionDiv.classList.remove('expandido');
            descripcionDiv.classList.add('truncado');
            if (textoBtn) textoBtn.textContent = 'Ver más';
            button.classList.remove('expandido');
            console.log('Descripción contraída');
        }

        // Animar scroll suave si el elemento expandido está parcialmente oculto
        if (descripcionDiv.classList.contains('expandido')) {
            setTimeout(() => {
                const rect = descripcionDiv.getBoundingClientRect();
                const isInViewport = (
                    rect.top >= 0 &&
                    rect.bottom <= (window.innerHeight || document.documentElement.clientHeight)
                );

                if (!isInViewport) {
                    descripcionDiv.scrollIntoView({
                        behavior: 'smooth',
                        block: 'nearest'
                    });
                }
            }, 100);
        }
    };

    // Script para mejorar la experiencia de tablas responsivas
    document.addEventListener('DOMContentLoaded', function () {
        // Detectar scroll en tablas para ocultar indicador
        const tableResponsiveContainers = document.querySelectorAll('.table-responsive');

        tableResponsiveContainers.forEach(container => {
            // Agregar clase para indicador de scroll
            if (container.scrollWidth > container.clientWidth) {
                container.classList.add('table-scroll-indicator');
            }

            // Detectar cuando se hace scroll
            container.addEventListener('scroll', function () {
                if (this.scrollLeft > 10) {
                    this.classList.add('scrolled');
                } else {
                    this.classList.remove('scrolled');
                }
            });
        });

        // Observador para manejar descripciones en filas expandidas de DataTables
        const observer = new MutationObserver(function (mutations) {
            mutations.forEach(function (mutation) {
                if (mutation.addedNodes.length) {
                    mutation.addedNodes.forEach(function (node) {
                        // Verificar si es una fila expandida de DataTables
                        if (node.nodeType === 1 && node.classList && node.classList.contains('child')) {
                            // Buscar descripciones en la fila expandida y expandirlas automáticamente
                            const descripcionesEnFila = node.querySelectorAll('.descripcion-texto.truncado');
                            descripcionesEnFila.forEach(desc => {
                                // En modo móvil expandido, mostrar descripción completa por defecto
                                if (window.innerWidth <= 768) {
                                    desc.classList.remove('truncado');
                                    desc.classList.add('expandido');

                                    // Actualizar botón si existe
                                    const wrapper = desc.closest('.descripcion-wrapper');
                                    if (wrapper) {
                                        const boton = wrapper.querySelector('.btn-ver-mas');
                                        if (boton) {
                                            const textoBtn = boton.querySelector('.texto-btn');
                                            if (textoBtn) textoBtn.textContent = 'Ver menos';
                                            boton.classList.add('expandido');
                                        }
                                    }
                                }
                            });
                        }
                    });
                }
            });
        });

        // Observar cambios en el tbody de las tablas
        document.querySelectorAll('.table tbody').forEach(tbody => {
            observer.observe(tbody, {
                childList: true,
                subtree: true
            });
        });

        // Event delegation con jQuery para botones "Ver más" (funciona con DataTables)
        $(document).on('click', '.btn-ver-mas', function (e) {
            e.preventDefault();
            e.stopPropagation();

            console.log('=== CLICK EN VER MÁS ===');

            const button = this;
            const wrapper = $(button).closest('.descripcion-wrapper');
            const descripcionDiv = wrapper.find('.descripcion-texto')[0];
            const textoBtn = button.querySelector('.texto-btn');
            const iconoBtn = button.querySelector('i');

            if (!descripcionDiv) {
                console.error('❌ No se encontró .descripcion-texto');
                return;
            }

            console.log('📍 Elemento encontrado:', descripcionDiv);
            console.log('📊 Clases actuales:', descripcionDiv.className);
            console.log('📏 Ancho ventana:', window.innerWidth + 'px');

            const esTruncado = descripcionDiv.classList.contains('truncado');
            const esExpandido = descripcionDiv.classList.contains('expandido');

            console.log('🔍 Estado actual:', {
                truncado: esTruncado,
                expandido: esExpandido,
                estilosComputados: window.getComputedStyle(descripcionDiv).display,
                webkitLineClamp: window.getComputedStyle(descripcionDiv).webkitLineClamp
            });

            if (esTruncado) {
                // Expandir
                console.log('⬆️ Expandiendo descripción...');
                descripcionDiv.classList.remove('truncado');
                descripcionDiv.classList.add('expandido');
                if (textoBtn) textoBtn.textContent = 'Ver menos';
                button.classList.add('expandido');

                // Rotar icono manualmente como backup
                if (iconoBtn) {
                    iconoBtn.style.transform = 'rotate(180deg)';
                }

                // Verificar cambio
                setTimeout(() => {
                    console.log('✅ Después de expandir:', {
                        clases: descripcionDiv.className,
                        display: window.getComputedStyle(descripcionDiv).display,
                        webkitLineClamp: window.getComputedStyle(descripcionDiv).webkitLineClamp
                    });
                }, 50);

            } else {
                // Contraer
                console.log('⬇️ Contrayendo descripción...');
                descripcionDiv.classList.remove('expandido');
                descripcionDiv.classList.add('truncado');
                if (textoBtn) textoBtn.textContent = 'Ver más';
                button.classList.remove('expandido');

                // Restaurar icono manualmente como backup
                if (iconoBtn) {
                    iconoBtn.style.transform = 'rotate(0deg)';
                }

                // Verificar cambio
                setTimeout(() => {
                    console.log('✅ Después de contraer:', {
                        clases: descripcionDiv.className,
                        display: window.getComputedStyle(descripcionDiv).display,
                        webkitLineClamp: window.getComputedStyle(descripcionDiv).webkitLineClamp
                    });
                }, 50);
            }

            // Scroll suave si es necesario
            if (descripcionDiv.classList.contains('expandido')) {
                setTimeout(() => {
                    const rect = descripcionDiv.getBoundingClientRect();
                    const isInViewport = (
                        rect.top >= 0 &&
                        rect.bottom <= (window.innerHeight || document.documentElement.clientHeight)
                    );

                    if (!isInViewport) {
                        console.log('📜 Haciendo scroll...');
                        descripcionDiv.scrollIntoView({
                            behavior: 'smooth',
                            block: 'nearest'
                        });
                    }
                }, 100);
            }

            console.log('=== FIN CLICK ===\n');
        });

        // Mejorar tooltips en dispositivos móviles
        if (window.innerWidth <= 768) {
            const tooltipElements = document.querySelectorAll('[title]');
            tooltipElements.forEach(element => {
                element.addEventListener('click', function (e) {
                    if (this.getAttribute('title')) {
                        e.preventDefault();
                        const title = this.getAttribute('title');
                        // Crear un pequeño toast/mensaje temporal
                        const toast = document.createElement('div');
                        toast.className = 'mobile-tooltip';
                        toast.textContent = title;
                        toast.style.cssText = `
                        position: fixed;
                        top: 50%;
                        left: 50%;
                        transform: translate(-50%, -50%);
                        background: rgba(0, 0, 0, 0.8);
                        color: white;
                        padding: 10px 20px;
                        border-radius: 8px;
                        z-index: 9999;
                        max-width: 80%;
                        text-align: center;
                        font-size: 14px;
                    `;
                        document.body.appendChild(toast);

                        setTimeout(() => {
                            toast.style.opacity = '0';
                            toast.style.transition = 'opacity 0.3s';
                            setTimeout(() => toast.remove(), 300);
                        }, 2000);
                    }
                });
            });
        }
    });
