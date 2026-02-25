// static/js/sidebar.js
document.addEventListener('DOMContentLoaded', function() {
    const sidebar = document.getElementById('sidebar');
    const toggleBtn = document.getElementById('toggleBtn');
    const mainContent = document.getElementById('mainContent');
    const tooltip = document.getElementById('tooltip');
    const navLinks = document.querySelectorAll('.nav-link');

    // Toggle sidebar
    if (toggleBtn) {
        toggleBtn.addEventListener('click', function() {
            sidebar.classList.toggle('collapsed');
            
            // Ajustar contenido principal
            if (mainContent) {
                if (sidebar.classList.contains('collapsed')) {
                    mainContent.classList.add('sidebar-collapsed');
                } else {
                    mainContent.classList.remove('sidebar-collapsed');
                }
            }

            // Guardar estado en localStorage
            localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
        });
    }

    // Restaurar estado del sidebar desde localStorage
    const sidebarCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    if (sidebarCollapsed) {
        sidebar.classList.add('collapsed');
        if (mainContent) {
            mainContent.classList.add('sidebar-collapsed');
        }
    }

    // Active link management
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            // Solo para links que no son dropdowns
            if (!this.hasAttribute('data-bs-toggle')) {
                // Remover active de todos los links principales
                document.querySelectorAll('.nav-link:not(.submenu .nav-link)').forEach(l => {
                    l.classList.remove('active');
                });
                
                // Si es un submenu link, también remover active de otros submenu links
                if (this.closest('.submenu')) {
                    document.querySelectorAll('.submenu .nav-link').forEach(l => {
                        l.classList.remove('active');
                    });
                }
                
                this.classList.add('active');
                
                // Guardar link activo en localStorage
                localStorage.setItem('activeLink', this.getAttribute('href') || '');
            }
        });
    });

    // Restaurar link activo desde localStorage
    const activeLink = localStorage.getItem('activeLink');
    if (activeLink) {
        const linkToActivate = document.querySelector(`[href="${activeLink}"]`);
        if (linkToActivate) {
            linkToActivate.classList.add('active');
        }
    }

    // Tooltip para sidebar colapsado
    if (tooltip) {
        navLinks.forEach(link => {
            link.addEventListener('mouseenter', function(e) {
                if (sidebar.classList.contains('collapsed')) {
                    const tooltipText = this.getAttribute('data-tooltip');
                    if (tooltipText) {
                        tooltip.textContent = tooltipText;
                        tooltip.style.left = '80px';
                        tooltip.style.top = this.getBoundingClientRect().top + 'px';
                        tooltip.classList.add('show');
                    }
                }
            });

            link.addEventListener('mouseleave', function() {
                tooltip.classList.remove('show');
            });
        });
    }

    // Auto-collapse submenus when sidebar collapses
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.type === 'attributes' && mutation.attributeName === 'class') {
                if (sidebar.classList.contains('collapsed')) {
                    // Collapse all submenus
                    document.querySelectorAll('.collapse.show').forEach(submenu => {
                        const collapseInstance = bootstrap.Collapse.getInstance(submenu);
                        if (collapseInstance) {
                            collapseInstance.hide();
                        }
                    });
                }
            }
        });
    });

    observer.observe(sidebar, { attributes: true });

    // Smooth scrolling para el menu
    const sidebarMenu = sidebar.querySelector('.sidebar-menu');
    if (sidebarMenu) {
        sidebarMenu.addEventListener('wheel', function(e) {
            e.preventDefault();
            this.scrollTop += e.deltaY;
        });
    }

    // Responsive behavior
    function handleResize() {
        if (window.innerWidth <= 768) {
            // En mobile, siempre ocultar sidebar por defecto
            sidebar.classList.add('mobile');
            if (mainContent) {
                mainContent.style.marginLeft = '0';
            }
        } else {
            sidebar.classList.remove('mobile');
            if (mainContent) {
                if (sidebar.classList.contains('collapsed')) {
                    mainContent.classList.add('sidebar-collapsed');
                } else {
                    mainContent.classList.remove('sidebar-collapsed');
                }
            }
        }
    }

    window.addEventListener('resize', handleResize);
    handleResize();

    // Toggle mobile menu
    const mobileToggle = document.getElementById('mobileMenuToggle');
    if (mobileToggle) {
        mobileToggle.addEventListener('click', function() {
            sidebar.classList.toggle('show');
        });
    }

    // Close sidebar when clicking outside on mobile
    document.addEventListener('click', function(e) {
        if (window.innerWidth <= 768) {
            if (!sidebar.contains(e.target) && !e.target.matches('#mobileMenuToggle') && !e.target.closest('#mobileMenuToggle')) {
                sidebar.classList.remove('show');
            }
        }
    });

    // Mantener submenús abiertos basado en la página actual
    function setActiveMenuFromURL() {
        const currentPath = window.location.pathname;
        const currentNavLink = document.querySelector(`[href="${currentPath}"]`);
        
        if (currentNavLink) {
            // Activar el link
            currentNavLink.classList.add('active');
            
            // Si está en un submenu, abrir el menú padre
            const parentSubmenu = currentNavLink.closest('.submenu');
            if (parentSubmenu) {
                const parentToggle = document.querySelector(`[href="#${parentSubmenu.id}"]`);
                if (parentToggle) {
                    const collapse = new bootstrap.Collapse(parentSubmenu, {
                        show: true
                    });
                }
            }
        }
    }

    // Ejecutar al cargar la página
    setActiveMenuFromURL();

    // Función para actualizar badges de notificaciones
    window.updateNotificationBadge = function(elementId, count) {
        const badge = document.querySelector(`#${elementId} .badge-notification`);
        if (badge) {
            if (count > 0) {
                badge.textContent = count;
                badge.style.display = 'inline-block';
            } else {
                badge.style.display = 'none';
            }
        }
    };

    // Función para actualizar indicadores de estado
    window.updateStatusIndicator = function(elementId, status) {
        const indicator = document.querySelector(`#${elementId} .status-indicator`);
        if (indicator) {
            indicator.className = 'status-indicator ' + status; // online, warning, offline
        }
    };
});

// Función para inicializar tooltips de Bootstrap si están disponibles
document.addEventListener('DOMContentLoaded', function() {
    if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
        var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }
});