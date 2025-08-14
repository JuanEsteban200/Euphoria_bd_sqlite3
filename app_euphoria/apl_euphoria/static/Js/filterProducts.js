<<<<<<< HEAD
function filterProducts(category) {
            const products = document.querySelectorAll('.product-card');
            
            products.forEach(product => {
                if (category === 'todos' || product.classList.contains(category)) {
                    product.style.display = 'block';
                } else {
                    product.style.display = 'none';
                }
            });
        } 

    // Datos de los productos (simulados)
        const products = {
            1: {
                name: "Cremas Ponds",
                description: "Diseñadas para ofrecer protección y cuidado de la piel con estándares de alta calidad, ideales para una rutina diaria.",
                price: "$45.000 COP",
                image: "{% static 'img-pagina/cremas_ponds.jpg' %}",
                features: [
                    "Hidratación intensa",
                    "Protección contra rayos UV",
                    "Textura ligera",
                    "Apto para pieles mixtas",
                    "Sin fragancias artificiales"
                ],
                badge: '<span class="product-badge">Recomendado</span>'
            },
            2: {
                name: "Crema Hidratante",
                description: "Formulada para mantener tu piel radiante con ingredientes naturales que nutren en profundidad.",
                price: "$25.000 COP",
                image: "{% static 'img-pagina/cremas.jpg' %}",
                features: [
                    "Hidratación de 24 horas",
                    "Ingredientes naturales",
                    "Textura no pegajosa",
                    "Ideal para piel seca",
                    "Sin parabenos"
                ],
                badge: ''
            },
            3: {
                name: "Skincare Kaloe",
                description: "Productos de kaloe que transforman tu rutina de cuidado facial para una piel impecable y saludable.",
                price: "$32.000 COP",
                image: "{% static 'img-pagina/skincare kaloe.jpg' %}",
                features: [
                    "Aloe vera puro",
                    "Reducción de poros",
                    "Efecto calmante",
                    "Hidratación ligera",
                    "Sin alcohol"
                ],
                badge: ''
            },
            4: {
                name: "Cerum Garnier de Vitamina c",
                description: "Hidratación profunda con aceite de rosa mosqueta que renueva y regenera la piel afectada.",
                price: "$38.000 COP",
                image: "{% static 'img-pagina/protector garnier.jpg' %}",
                features: [
                    "Regeneración celular",
                    "Reducción de cicatrices",
                    "Hidratación prolongada",
                    "Textura suave",
                    "Sin sulfatos"
                ],
                badge: '<span class="product-badge">Recomendado</span>'
            },
            5: {
                name: "Protector Solar SPF 50",
                description: "Ofrece protección avanzada contra los rayos UVA y UVB para una piel más sana y protegida.",
                price: "$42.000 COP",
                image: "{% static 'img-pagina/skin protected.jpg' %}",
                features: [
                    "SPF 50 de alta protección",
                    "Resistente al agua",
                    "No comedogénico",
                    "Textura ligera",
                    "Apto para rostro y cuerpo"
                ],
                badge: ''
            },
            6: {
                name: "Protector Solar Trendy",
                description: "Protección solar efectiva con un acabado moderno y agradable para todo tipo de piel.",
                price: "$32.000 COP",
                image: "{% static 'img-pagina/trendy.jpg' %}",
                features: [
                    "SPF 30",
                    "Fácil aplicación",
                    "Hidratación adicional",
                    "Sin residuos blancos",
                    "Ideal para diario"
                ],
                badge: ''
            },
            7: {
                name: "Esmaltes Magio",
                description: "Colores vibrantes y duraderos para lucir uñas espectaculares en cualquier ocasión.",
                price: "$5.000 COP",
                image: "{% static 'img-pagina/esmaltes.jpg' %}",
                features: [
                    "Secado rápido",
                    "Colores variados",
                    "Duración de 5 días",
                    "Fácil aplicación",
                    "Sin tolueno"
                ],
                badge: ''
            },
            8: {
                name: "Fijador de Maquillaje Nava",
                description: "Fijador flexible que asegura un maquillaje impecable por hasta 8 horas sin retoques.",
                price: "$12.000 COP",
                image: "{% static 'img-pagina/fijador de maquillaje.jpg' %}",
                features: [
                    "Duración de 8 horas",
                    "Textura ligera",
                    "Sin aroma fuerte",
                    "No obstruye poros",
                    "Apto para todo tipo de piel"
                ],
                badge: ''
            },
            9: {
                name: "Lápiz Rimel Esika",
                description: "Diseñado para fortalecer y alargar tus pestañas con un acabado negro intenso.",
                price: "$8.000 COP",
                image: "{% static 'img-pagina/lapiz negro.jpg' %}",
                features: [
                    "Volumen instantáneo",
                    "Fórmula resistente al agua",
                    "Aplazamiento fácil",
                    "Sin grumos",
                    "Sin irritación"
                ],
                badge: ''
            },
            10: {
                name: "Lápiz Rimel Bardot",
                description: "Potencia tus pestañas con este rimel de larga duración y efecto natural.",
                price: "$10.000 COP",
                image: "{% static 'img-pagina/bardot.jpg' %}",
                features: [
                    "Efecto natural",
                    "Resistente a la humedad",
                    "Cepillo preciso",
                    "Sin descamación",
                    "Fácil de retirar"
                ],
                badge: ''
            },
            11: {
                name: "Lápiz Rimel Vogue Curvas Perfectas",
                description: "Rimel que curva y fortalece tus pestañas para un look impactante.",
                price: "$11.000 COP",
                image: "{% static 'img-pagina/curvas.jpg' %}",
                features: [
                    "Curvatura definida",
                    "Fórmula enriquecida",
                    "Resistente al sudor",
                    "Cepillo ergonómico",
                    "Sin alergias"
                ],
                badge: ''
            },
            12: {
                name: "Cel para pestañas Prosa",
                description: "Usa este producto para un tratamiento a tus pestañas y luciran mas largas y bellas.",
                price: "$55.000 COP",
                image: "{% static 'img-pagina/tratamiento pestañas.jpg' %}",
                features: [
                    "Suavidad extrema",
                    "Protección térmica",
                    "Nutrición profunda",
                    "Sin maltratar la pestaña",
                    "Apto para pestañas secas"
                ],
                badge: ''
            },
            13: {
                name: "Pestañas Postizas Atenea",
                description: "Pestañas postizas de alta calidad para un look dramático y duradero.",
                price: "$20.000 COP",
                image: "{% static 'img-pagina/atenea pestañas.jpg' %}",
                features: [
                    "Diseño natural",
                    "Fácil aplicación",
                    "Duración de 24 horas",
                    "Ligeras y cómodas",
                    "Incluye pegamento"
                ],
                badge: ''
            },
            14: {
                name: "Bases de 35 Colores Magestic",
                description: "Una amplia gama de colores para encontrar la base perfecta para tu tono de piel.",
                price: "$35.000 COP",
                image: "{% static 'img-pagina/magestic.jpg' %}",
                features: [
                    "35 tonos disponibles",
                    "Cobertura media",
                    "Acabado mate",
                    "Sin aceite",
                    "Duración de 12 horas"
                ],
                badge: ''
            },
            15: {
                name: "Rubor Crema Marca Happy",
                description: "Añade un toque de color natural a tus mejillas con esta crema de fácil aplicación.",
                price: "$15.000 COP",
                image: "{% static 'img-pagina/happy rubor.jpg' %}",
                features: [
                    "Efecto natural",
                    "Hidratación ligera",
                    "Fácil de difuminar",
                    "Sin brillos",
                    "Apto para piel sensible"
                ],
                badge: ''
            },
            16: {
                name: "Labial Marca Bonita",
                description: "Labial hidratante que embellece y protege tus labios todo el día.",
                price: "$5.000 COP",
                image: "{% static 'img-pagina/labial bonita.jpg' %}",
                features: [
                    "Hidratación intensa",
                    "Colores vibrantes",
                    "Duración de 6 horas",
                    "Textura cremosa",
                    "Sin crueldad animal"
                ],
                badge: ''
            },
            17: {
                name: "Labial Gloss Oil",
                description: "Gloss hidratante que da un brillo espectacular a tus labios con efecto duradero.",
                price: "$28.000 COP",
                image: "{% static 'img-pagina/labios oil.jpg' %}",
                features: [
                    "Brillo intenso",
                    "Hidratación prolongada",
                    "Fácil aplicación",
                    "Sin pegajosidad",
                    "Nutrientes naturales"
                ],
                badge: ''
            },
            18: {
                name: "Mascarilla Facial",
                description: "Renueva tu piel con esta mascarilla que limpia y revitaliza profundamente.",
                price: "$32.000 COP",
                image: "{% static 'img-pagina/mascarilla.jpg' %}",
                features: [
                    "Limpieza profunda",
                    "Efecto rejuvenecedor",
                    "Ingredientes naturales",
                    "Textura refrescante",
                    "Apto para piel grasa"
                ],
                badge: ''
            },
            19: {
                name: "Tratamiento Keratina",
                description: "Transforma tu cabello con este tratamiento de keratina para un acabado liso y brillante.",
                price: "$60.000 COP",
                image: "{% static 'img-pagina/keratina.jpg' %}",
                features: [
                    "Efecto liso duradero",
                    "Reparación profunda",
                    "Protección contra calor",
                    "Sin formol",
                    "Cabello suave al tacto"
                ],
                badge: ''
            },
            20: {
                name: "Kit Maquillaje Minimalista",
                description: "Kit completo para un maquillaje natural y fresco, perfecto para el día a día.",
                price: "$67.000 COP",
                oldPrice: "$99.000 COP",
                image: "{% static 'img-pagina/bases.jpg' %}",
                features: [
                    "Incluye base, rubor y labial",
                    "Textura ligera",
                    "Duración de 12 horas",
                    "Fácil de transportar",
                    "No comedogénico"
                ],
                badge: '<span class="product-badge">Recomendado</span>'
            },
            21: {
                name: "Acondicionador para el Cabello Marca Salon",
                description: "Acondicionador que revitaliza y da juventud a tu cabello con ingredientes de calidad.",
                price: "$20.000 COP",
                image: "{% static 'img-pagina/salon.jpg' %}",
                features: [
                    "Hidratación intensa",
                    "Reparación de puntas",
                    "Textura ligera",
                    "Sin enjuague",
                    "Aroma agradable"
                ],
                badge: ''
            },
            22: {
                name: "Gel Rizos",
                description: "Gel que define y moldea tus rizos para un estilo único y definido.",
                price: "$22.000 COP",
                image: "{% static 'img-pagina/rizos.jpg' %}",
                features: [
                    "Definición de rizos",
                    "Fijación media",
                    "Sin residuos",
                    "Hidratación ligera",
                    "Apto para cabello rizado"
                ],
                badge: ''
            },
            23: {
                name: "Miel para el Cabello",
                description: "Producto natural que aporta brillo y sedosidad a tu cabello con extracto de miel.",
                price: "$32.000 COP",
                image: "{% static 'img-pagina/miel para cabello.jpg' %}",
                features: [
                    "Brillo natural",
                    "Nutrición profunda",
                    "Textura suave",
                    "Sin sulfatos",
                    "Ideal para cabello seco"
                ],
                badge: ''
            },
            24: {
                name: "Serum Iluminador",
                description: "Serum que ilumina tu cabello con un brillo instantáneo para todo tipo de cabello.",
                price: "$48.000 COP",
                image: "{% static 'img-pagina/sublime cabello.jpg' %}",
                features: [
                    "Brillo instantáneo",
                    "Protección UV",
                    "Fácil aplicación",
                    "Sin peso",
                    "Apto para uso diario"
                ],
                badge: ''
            },
            25: {
                name: "Minoxidil Marca Kaba",
                description: "Tratamiento capilar que promueve el crecimiento y fortalece el cabello.",
                price: "$42.000 COP",
                image: "{% static 'img-pagina/kaba minoxidil.jpg' %}",
                features: [
                    "Estimula crecimiento",
                    "Fortalecimiento capilar",
                    "Fácil absorción",
                    "Sin irritación",
                    "Uso tópico"
                ],
                badge: ''
            }
        };
  function filterProducts(category) {
            const products = document.querySelectorAll('.product-card');
            
            products.forEach(product => {
                if (category === 'todos' || product.classList.contains(category)) {
                    product.style.display = 'block';
                } else {
                    product.style.display = 'none';
                }
            });
        }

        // Funciones para controlar la cantidad
        function increaseQuantity(productId) {
            const input = document.getElementById(`quantity-${productId}`);
            if (parseInt(input.value) < 10) {
                input.value = parseInt(input.value) + 1;
            }
        }

        function decreaseQuantity(productId) {
            const input = document.getElementById(`quantity-${productId}`);
            if (parseInt(input.value) > 1) {
                input.value = parseInt(input.value) - 1;
            }
        }

        function increaseModalQuantity() {
            const input = document.getElementById('modalQuantity');
            if (parseInt(input.value) < 10) {
                input.value = parseInt(input.value) + 1;
            }
        }

        function decreaseModalQuantity() {
            const input = document.getElementById('modalQuantity');
            if (parseInt(input.value) > 1) {
                input.value = parseInt(input.value) - 1;
            }
        }

        // Funciones para el modal
        function openProductModal(productId) {
            const product = products[productId];
            const modal = document.getElementById('productModal');
            
            document.getElementById('modalProductName').textContent = product.name;
            document.getElementById('modalProductImg').src = product.image;
            document.getElementById('modalProductImg').alt = product.name;
            document.getElementById('modalProductDesc').textContent = product.description;
            document.getElementById('modalProductBadge').innerHTML = product.badge;
            
            if (product.oldPrice) {
                document.getElementById('modalProductPrice').innerHTML = 
                    `<span class="old-price">${product.oldPrice}</span> ${product.price}`;
            } else {
                document.getElementById('modalProductPrice').textContent = product.price;
            }
            
            const featuresList = document.getElementById('modalProductFeatures');
            featuresList.innerHTML = '';
            product.features.forEach(feature => {
                const li = document.createElement('li');
                li.textContent = feature;
                featuresList.appendChild(li);
            });
            
            document.getElementById('modalQuantity').value = document.getElementById(`quantity-${productId}`).value;
            modal.dataset.productId = productId;
            
            modal.style.display = 'block';
            document.body.style.overflow = 'hidden';
        }

        function closeProductModal() {
            document.getElementById('productModal').style.display = 'none';
            document.body.style.overflow = 'auto';
        }

        // Cerrar modal al hacer clic fuera del contenido
        window.onclick = function(event) {
            const modal = document.getElementById('productModal');
            if (event.target === modal) {
                closeProductModal();
            }
        }

        // Funciones del carrito
        function addToCart(productId) {
            const quantity = document.getElementById(`quantity-${productId}`).value;
            // Aquí iría la lógica para añadir al carrito
            alert(`Añadido al carrito: ${products[productId].name} x ${quantity}`);
        }

        function addToCartFromModal() {
            const productId = document.getElementById('productModal').dataset.productId;
            const quantity = document.getElementById('modalQuantity').value;
            document.getElementById(`quantity-${productId}`).value = quantity;
            addToCart(productId);
            closeProductModal();
        }

        // Actualizar cantidad en el modal cuando cambia en la tarjeta
        document.querySelectorAll('.quantity-input').forEach(input => {
            input.addEventListener('change', function() {
                if (this.value < 1) this.value = 1;
                if (this.value > 10) this.value = 10;
            });
        });

        document.getElementById('modalQuantity').addEventListener('change', function() {
            if (this.value < 1) this.value = 1;
            if (this.value > 10) this.value = 10;
        });
=======
// Función para filtrar productos según la categoría seleccionada
function filterProducts(category) {
    const products = document.querySelectorAll('.producto'); // Selecciona todos los productos
    products.forEach(product => {
        // Muestra u oculta productos según la categoría
        if (category === 'todos' || product.classList.contains(category)) {
            product.style.display = 'block';
        } else {
            product.style.display = 'none';
        }
    });
}

  var swiper = new Swiper(".mySwiper", {
    loop: true,
    autoplay: {
      delay: 3000,
      disableOnInteraction: false,
    },
    pagination: {
      el: ".swiper-pagination",
      clickable: true,
    },
    navigation: {
      nextEl: ".swiper-button-next",
      prevEl: ".swiper-button-prev",
    },
  });


>>>>>>> uni
