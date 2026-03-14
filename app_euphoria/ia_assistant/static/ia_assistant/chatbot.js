// Dentro de tu función de enviar mensaje:
const url = `/ia/ayuda/?pregunta=${encodeURIComponent(texto_usuario)}`;
// Asegúrate de que termine en / antes del ?

fetch(url)
    .then(response => response.json())
    .then(data => {
        // Renderizar respuesta
    })
    .catch(error => console.error('Error:', error));