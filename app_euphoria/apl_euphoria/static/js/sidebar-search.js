// Busca en los elementos del sidebar y muestra/oculta items según el texto
document.addEventListener('DOMContentLoaded', function () {
    const input = document.querySelector('.sidebar-search-input');
    if (!input) return;

    // Selector para items que contienen texto visible (tanto enlaces principales como subitems)
    const itemSelector = '.sidebar-menu .nav-link, .sidebar-menu li > a';

    function normalize(str) {
        if (!str) return '';
        // Trim, lowercase, and remove diacritics (áéíóúñ -> aeioun)
        return str.toString().trim().toLowerCase()
            .normalize('NFD')
            .replace(/\p{Diacritic}/gu, '')
            .replace(/\s+/g, ' ');
    }

    function getTextFromItem(el) {
        // obtener texto visible del item (incluye spans dentro)
        return normalize(el.textContent);
    }

    function collapseAllSubmenus() {
        const openCollapses = document.querySelectorAll('.sidebar .collapse.show');
        openCollapses.forEach(c => {
            // si usan bootstrap collapse, quitar la clase 'show'
            c.classList.remove('show');
            // también colapsar aria-expanded
            const trigger = document.querySelector(`[href="#${c.id}"]`);
            if (trigger) trigger.setAttribute('aria-expanded', 'false');
        });
    }

    function showMatching(query) {
        const q = normalize(query);
        const items = document.querySelectorAll('.sidebar-menu li');
        let anyMatch = false;

        // Limpiar resaltados previos
        document.querySelectorAll('.sidebar .search-match').forEach(el => el.classList.remove('search-match'));

        items.forEach(li => {
            const link = li.querySelector('a');
            const text = link ? getTextFromItem(link) : normalize(li.textContent);
            // If query is empty, show everything
            if (!q) {
                li.style.display = '';
                // limpiar clases de resaltado en hijos
                if (link) link.classList.remove('search-match');
                const submenu = li.querySelector('.collapse');
                if (submenu) submenu.classList.remove('show');
                return;
            }

            if (text.includes(q)) {
                li.style.display = '';
                anyMatch = true;
                if (link) link.classList.add('search-match');
                // If this li is inside a collapsed parent, ensure parent is open
                const parentCollapse = li.closest('.collapse');
                if (parentCollapse) {
                    parentCollapse.classList.add('show');
                    const trigger = document.querySelector(`[href="#${parentCollapse.id}"]`);
                    if (trigger) trigger.setAttribute('aria-expanded', 'true');
                }
            } else {
                // If this li has submenu, check children
                const childrenLinks = li.querySelectorAll('.collapse li a');
                let childMatch = false;
                childrenLinks.forEach(ch => {
                    if (getTextFromItem(ch).includes(q)) {
                        childMatch = true;
                        ch.classList.add('search-match');
                    } else {
                        ch.classList.remove('search-match');
                    }
                });
                if (childMatch) {
                    li.style.display = '';
                    anyMatch = true;
                    const submenu = li.querySelector('.collapse');
                    if (submenu) {
                        submenu.classList.add('show');
                        const trigger = document.querySelector(`[href="#${submenu.id}"]`);
                        if (trigger) trigger.setAttribute('aria-expanded', 'true');
                    }
                } else {
                    li.style.display = 'none';
                    if (link) link.classList.remove('search-match');
                }
            }
        });

        // If nothing matches, optionally show a small 'no results' row
        let noRow = document.querySelector('.sidebar .no-search-results');
        if (!anyMatch && q) {
            if (!noRow) {
                noRow = document.createElement('div');
                noRow.className = 'no-search-results';
                noRow.style.padding = '12px 20px';
                noRow.style.color = '#cfcfe0';
                noRow.textContent = 'No se encontraron resultados.';
                const menu = document.querySelector('.sidebar-menu');
                menu.parentNode.insertBefore(noRow, menu);
            }
        } else if (noRow) {
            noRow.remove();
        }
    }

    // Debounce para evitar ejecutarlo en cada tecla muy frecuentemente
    let timer = null;
    input.addEventListener('input', function (e) {
        clearTimeout(timer);
        timer = setTimeout(() => showMatching(e.target.value), 180);
    });

    // Atajo: tecla / para enfocar búsqueda
    document.addEventListener('keydown', function (e) {
        if (e.key === '/') {
            const active = document.activeElement;
            if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA')) return;
            e.preventDefault();
            input.focus();
            input.select && input.select();
        }
    });

    // Clear on ESC
    input.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
            input.value = '';
            showMatching('');
            input.blur();
        }
    });
});
