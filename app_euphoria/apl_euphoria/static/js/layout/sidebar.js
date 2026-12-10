document.addEventListener("DOMContentLoaded", function () {
        const sidebar = document.querySelector(".sidebar");
        const sidebarToggle = document.getElementById("sidebarToggle");
        const mqMobile = window.matchMedia("(max-width: 767px)");


        // Estado inicial: restaurar colapsado en computadpor y en móvil
        const saved = localStorage.getItem("sidebarCollapsed")
        if (saved === "true" && !mqMobile.matches) {
            document.body.classList.add("sidebar-collapsed");
            closeAllSubmenus();
        }

        // En móvil, asegurar que el sidebar empiece cerrado
        if (mqMobile.matches) {
            sidebar.classList.remove("sidebar-open");
            // No manipulamos backdrop ni overflow aquí; el CSS decide la presentación.
            document.body.style.overflow = '';
        }

        // Funciones utilitarias
        function closeAllSubmenus() {
            document
                .querySelectorAll(".sidebar .collapse.show")
                .forEach(function (submenu) {
                    submenu.classList.remove("show");
                });
        }

        function isSidebarCollapsed() {
            return document.body.classList.contains("sidebar-collapsed");
        }

        function expandSidebar() {
            document.body.classList.remove("sidebar-collapsed");
            localStorage.setItem("sidebarCollapsed", "false");
        }

        function collapseSidebar() {
            document.body.classList.add("sidebar-collapsed");
            localStorage.setItem("sidebarCollapsed", "true");
            closeAllSubmenus();
        }

        function openSidebarMobile() {
            sidebar.classList.add("sidebar-open");
            // Evitar scroll del documento cuando el sidebar esté abierto en móvil
            document.body.style.overflow = "hidden";
        }

        function closeSidebarMobile() {
            sidebar.classList.remove("sidebar-open");
            // Restaurar scroll del documento cuando se cierra el sidebar en móvil
            document.body.style.overflow = "";
        }

        //Estilos dinámicos para el sidebar en móviles
        const styleSheet = document.createElement('style');
        styleSheet.textContent = `
    @media (max-width: 767px) {
      .sidebar {
        position: fixed !important;
        left: 0 !important;
        top: 0 !important; /* abrir desde el tope del viewport */
        bottom: 0 !important;
        width: 280px !important;
        z-index: 3000 !important;
        transform: translateX(-100%) !important;
        transition: transform 0.28s ease !important;
        overflow-y: auto !important;
        background-color: var(--sidebar-bg, #0F0F0F) !important;
        height: 100vh !important;
        padding-top: 0 !important;
      }

      /* Cuando esté abierto, lo ponemos en su posición natural (desde la izquierda) */
      .sidebar.sidebar-open {
        transform: translateX(0) !important;
      }

      .dark-mode .sidebar {
        background-color: #0F0F0F !important;
        border-right: 1px solid #2a2a4e !important;
      }

      .main-content {
        margin-left: 0 !important;
        width: 100% !important;
      }

      .dark-mode .main-content {
        background-color: #0F0F0F !important;
      }
    }
  `;
        document.head.appendChild(styleSheet);

        // Toggle sidebar (desktop y móvil)
        if (sidebarToggle) {
            sidebarToggle.addEventListener("click", function (e) {
                if (mqMobile.matches) {
                    e.preventDefault();
                    if (!sidebar.classList.contains("sidebar-open")) {
                        openSidebarMobile();
                    } else {
                        closeSidebarMobile();
                    }
                } else {
                    document.body.classList.toggle("sidebar-collapsed");
                    const isCollapsed = isSidebarCollapsed();
                    localStorage.setItem(
                        "sidebarCollapsed",
                        isCollapsed ? "true" : "false"
                    );
                    if (isCollapsed) closeAllSubmenus();
                }
            });
        }

        // Cerrar sidebar móvil al hacer click fuera
        document.addEventListener("click", function (e) {
            if (mqMobile.matches) {
                if (
                    sidebar.classList.contains("sidebar-open") &&
                    !sidebar.contains(e.target) &&
                    e.target !== sidebarToggle
                ) {
                    closeSidebarMobile();
                }
            }
        });

        // Cerrar sidebar móvil al cambiar tamaño
        window.addEventListener("resize", function () {
            if (!mqMobile.matches) {
                closeSidebarMobile();
            }
        });

        // Manejo de enlaces del sidebar
        document
            .querySelectorAll(".sidebar .nav-link")
            .forEach(function (link) {
                link.addEventListener("click", function (e) {
                    // Si es móvil, no aplicar lógica de expansión automática
                    if (mqMobile.matches) {
                        // Solo manejar submenús en móvil
                        if (link.hasAttribute("data-bs-toggle")) {
                            var target = link.getAttribute("href");
                            if (target && target.startsWith("#")) {
                                var submenu = document.querySelector(target);
                                if (submenu) {
                                    submenu.classList.toggle("show");
                                    e.preventDefault();
                                }
                            }
                        }
                        return;
                    }

                    // Lógica para escritorio
                    if (isSidebarCollapsed()) {
                        expandSidebar();

                        // Si es un enlace con submenú, expandirlo después del sidebar
                        if (link.hasAttribute("data-bs-toggle")) {
                            e.preventDefault();

                            setTimeout(function () {
                                var target = link.getAttribute("href");
                                if (target && target.startsWith("#")) {
                                    var submenu = document.querySelector(target);
                                    if (submenu) {
                                        closeAllSubmenus();
                                        submenu.classList.add("show");
                                    }
                                }
                            }, 150);
                        }
                    } else {
                        // Sidebar expandido: comportamiento normal para submenús
                        if (link.hasAttribute("data-bs-toggle")) {
                            var target = link.getAttribute("href");
                            if (target && target.startsWith("#")) {
                                var submenu = document.querySelector(target);
                                if (submenu) {
                                    // Cerrar otros submenús
                                    document
                                        .querySelectorAll(".sidebar .collapse.show")
                                        .forEach(function (openMenu) {
                                            if (openMenu !== submenu)
                                                openMenu.classList.remove("show");
                                        });
                                    // Toggle del submenú actual
                                    submenu.classList.toggle("show");
                                    e.preventDefault();
                                }
                            }
                        }
                    }
                });
            });

        // Auto-colapsar en móviles después de seleccionar una opción
        if (mqMobile.matches) {
            document
                .querySelectorAll(".sidebar .nav-link:not([data-bs-toggle])")
                .forEach(function (link) {
                    link.addEventListener("click", function () {
                        setTimeout(function () {
                            closeSidebarMobile();
                        }, 300);
                    });
                });
        }

        // Mantener abierto el submenú si una opción está activa al cargar la página
        document
            .querySelectorAll(".sidebar .collapse")
            .forEach(function (submenu) {
                if (submenu.querySelector(".nav-link.active")) {
                    if (!mqMobile.matches) {
                        // Solo en escritorio
                        if (isSidebarCollapsed()) {
                            expandSidebar();
                            setTimeout(function () {
                                submenu.classList.add("show");
                            }, 150);
                        } else {
                            submenu.classList.add("show");
                        }
                    }
                }
            });

        // Remover preload al cargar
        window.addEventListener("load", function () {
            document.body.classList.remove("preload");
        });
    });
