(function waitForChartDefaults() {
        var attempts = 0;
        var maxAttempts = 25; // ~5 segundos si interval 200ms
        var interval = setInterval(function () {
            attempts++;
            if (window.Chart && window.Chart.defaults) {
                try {
                    // Color global para textos en charts (ejes, ticks, leyenda)
                    window.Chart.defaults.color = '#f7f9fc';
                    // Fuente por defecto (ligeramente mayor para legibilidad)
                    window.Chart.defaults.font = window.Chart.defaults.font || {};
                    window.Chart.defaults.font.size = 12;

                    // Escalas: ticks y grid (soportar varias versiones de Chart.js)
                    try {
                        // Si ya hay escalas definidas, ajustar sus ticks
                        if (window.Chart.defaults.scales && Object.keys(window.Chart.defaults.scales).length) {
                            Object.keys(window.Chart.defaults.scales).forEach(function (scaleKey) {
                                var scale = window.Chart.defaults.scales[scaleKey] || {};
                                scale.ticks = scale.ticks || {};
                                scale.ticks.color = '#f7f9fc';
                                scale.grid = scale.grid || {};
                                scale.grid.color = 'rgba(255,255,255,0.04)';
                                window.Chart.defaults.scales[scaleKey] = scale;
                            });
                        }

                        // Fallback: forzar configuración común para ejes x/y si no existen (compatibilidad)
                        ['x', 'y', 'xAxes', 'yAxes', 'xAxis', 'yAxis'].forEach(function (key) {
                            window.Chart.defaults.scales = window.Chart.defaults.scales || {};
                            var s = window.Chart.defaults.scales[key] || {};
                            s.ticks = s.ticks || {};
                            s.ticks.color = '#f7f9fc';
                            s.grid = s.grid || {};
                            s.grid.color = 'rgba(255,255,255,0.04)';
                            window.Chart.defaults.scales[key] = s;
                        });

                        // Elementos: puntos y líneas para mejorar contraste en datos
                        window.Chart.defaults.elements = window.Chart.defaults.elements || {};
                        window.Chart.defaults.elements.point = window.Chart.defaults.elements.point || {};
                        window.Chart.defaults.elements.point.backgroundColor = window.Chart.defaults.elements.point.backgroundColor || '#f7f9fc';
                        window.Chart.defaults.elements.point.borderColor = window.Chart.defaults.elements.point.borderColor || '#f7f9fc';
                        window.Chart.defaults.elements.line = window.Chart.defaults.elements.line || {};
                        window.Chart.defaults.elements.line.borderColor = window.Chart.defaults.elements.line.borderColor || 'rgba(247,249,252,0.9)';
                    } catch (e) {
                        console.warn('Chart scales fallback failed:', e);
                    }

                    // Leyenda y elementos
                    if (window.Chart.defaults.plugins) {
                        window.Chart.defaults.plugins.legend = window.Chart.defaults.plugins.legend || {};
                        window.Chart.defaults.plugins.legend.labels = window.Chart.defaults.plugins.legend.labels || {};
                        window.Chart.defaults.plugins.legend.labels.color = '#f7f9fc';
                    }
                } catch (e) {
                    console.warn('Could not apply Chart defaults:', e);
                }
                clearInterval(interval);
            }
            if (attempts >= maxAttempts) clearInterval(interval);
        }, 200);
    })();
