from django import forms
from django.core.validators import RegexValidator
from .models import PedidoCarrito

class CheckoutForm(forms.ModelForm):
  
    METODOS_PAGO = [
        ('CO', 'Contraentrega (pago al recibir)'),
        ('TR', 'Transferencia / Nequi / Daviplata'),
    ]

    metodo_pago = forms.ChoiceField(
        choices=METODOS_PAGO,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Método de Pago",
        initial='CO',
        required=True
    )
    
    requiere_factura_fisica = forms.BooleanField(
        required=False,
        label="¿Deseas factura física?",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    # 🔹 Nuevo campo para departamento como select
    departamento = forms.ChoiceField(
        choices=[],  # Se llenará dinámicamente
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'departamento'}),
        label="Departamento *",
        required=True
    )
    
    # 🔹 Nuevo campo para municipio como select
    municipio = forms.ChoiceField(
        choices=[],  # Se llenará dinámicamente
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'municipio', 'disabled': True}),
        label="Municipio *",
        required=True
    )

    # 🔹 NUEVO: Validación personalizada para el teléfono
    telefono = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Ej: 3001234567 o 6041234567',
            'required': True,
            'pattern': '[0-9]*',  # HTML5 validation
            'title': 'Solo se permiten números',
            'inputmode': 'numeric'  # Mejor teclado en móviles
        }),
        label="Teléfono *",
        validators=[
            RegexValidator(
                regex=r'^[0-9]{7,15}$',
                message='El teléfono debe contener solo números (7-15 dígitos)'
            )
        ]
    )
    
    # 🔹 NUEVO: Validación personalizada para el email
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control', 
            'placeholder': 'correo@ejemplo.com',
            'required': True,
            'pattern': '[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
            'title': 'Formato: usuario@dominio.com'
        }),
        label="Correo Electrónico *",
        error_messages={
            'required': 'El correo electrónico es obligatorio',
            'invalid': 'Por favor ingresa un correo electrónico válido'
        }
    )

    class Meta:
        model = PedidoCarrito
        fields = [
            'nombre_completo',
            'telefono',
            'email',
            'direccion',
            'direccion_secundaria',
            'departamento',
            'municipio',
            'codigo_postal',
            'notas',
            'metodo_pago',
            'requiere_factura_fisica'
        ]

        widgets = {
            'nombre_completo': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Nombre completo',
                'required': True
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Dirección principal',
                'required': True
            }),
            'direccion_secundaria': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Dirección secundaria (opcional)'
            }),
            'codigo_postal': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Código postal (opcional)'
            }),
            'notas': forms.Textarea(attrs={
                'class': 'form-control', 
                'placeholder': 'Notas adicionales (opcional)',
                'rows': 3
            }),
        }

        labels = {
            'nombre_completo': 'Nombre Completo',
            'telefono': 'Teléfono',
            'email': 'Correo Electrónico',
            'direccion': 'Dirección Principal',
            'direccion_secundaria': 'Dirección Secundaria (opcional)',
            'codigo_postal': 'Código Postal',
            'notas': 'Notas Adicionales',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # 🔹 DATOS COMPLETOS de todos los departamentos y municipios de Colombia
        self.departamentos_municipios = {
            # =========== DEPARTAMENTOS COLOMBIA ===========
            "Amazonas": [
                "Leticia", "Puerto Nariño", "El Encanto", "La Chorrera", 
                "La Pedrera", "La Victoria", "Mirití-Paraná", "Puerto Alegría", 
                "Puerto Arica", "Puerto Santander", "Tarapacá"
            ],
            
            "Antioquia": [
                "Medellín", "Abejorral", "Abriaquí", "Alejandría", "Amagá", "Amalfi", 
                "Andes", "Angelópolis", "Angostura", "Anorí", "Anzá", "Apartadó", 
                "Arboletes", "Argelia", "Armenia", "Barbosa", "Bello", "Belmira", 
                "Betania", "Betulia", "Briceño", "Buriticá", "Cáceres", "Caicedo", 
                "Caldas", "Campamento", "Cañasgordas", "Caracolí", "Caramanta", 
                "Carepa", "Carolina", "Caucasia", "Chigorodó", "Cisneros", 
                "Ciudad Bolívar", "Cocorná", "Concepción", "Concordia", "Copacabana", 
                "Dabeiba", "Don Matías", "Ebéjico", "El Bagre", "El Carmen de Viboral", 
                "El Peñol", "El Retiro", "El Santuario", "Entrerríos", "Envigado", 
                "Fredonia", "Frontino", "Giraldo", "Girardota", "Gómez Plata", 
                "Granada", "Guadalupe", "Guarne", "Guatapé", "Heliconia", 
                "Hispania", "Itagüí", "Ituango", "Jardín", "Jericó", "La Ceja", 
                "La Estrella", "La Pintada", "La Unión", "Liborina", "Maceo", 
                "Marinilla", "Medellín", "Montebello", "Murindó", "Mutatá", 
                "Nariño", "Nechí", "Necoclí", "Olaya", "Peque", "Pueblorrico", 
                "Puerto Berrío", "Puerto Nare", "Puerto Triunfo", "Remedios", 
                "Retiro", "Rionegro", "Sabanalarga", "Sabaneta", "Salgar", 
                "San Andrés de Cuerquia", "San Carlos", "San Francisco", 
                "San Jerónimo", "San José de la Montaña", "San Juan de Urabá", 
                "San Luis", "San Pedro de Urabá", "San Pedro de los Milagros", 
                "San Rafael", "San Roque", "San Vicente", "Santa Bárbara", 
                "Santa Fe de Antioquia", "Santa Rosa de Osos", "Santo Domingo", 
                "Segovia", "Sonsón", "Sopetrán", "Támesis", "Tarazá", "Tarso", 
                "Titiribí", "Toledo", "Turbo", "Uramita", "Urrao", "Valdivia", 
                "Valparaíso", "Vegachí", "Venecia", "Vigía del Fuerte", 
                "Yalí", "Yarumal", "Yolombó", "Yondó", "Zaragoza"
            ],
            
            "Arauca": [
                "Arauca", "Arauquita", "Cravo Norte", "Fortul", "Puerto Rondón", 
                "Saravena", "Tame"
            ],
            
            "Atlántico": [
                "Barranquilla", "Baranoa", "Campo de la Cruz", "Candelaria", 
                "Galapa", "Juan de Acosta", "Luruaco", "Malambo", "Manatí", 
                "Palmar de Varela", "Piojó", "Polonuevo", "Ponedera", 
                "Puerto Colombia", "Repelón", "Sabanagrande", "Sabanalarga", 
                "Santa Lucía", "Santo Tomás", "Soledad", "Suán", "Tubará", 
                "Usiacurí"
            ],
            
            "Bogotá D.C.": ["Bogotá"],
            
            "Bolívar": [
                "Cartagena", "Achí", "Altos del Rosario", "Arenal", "Arjona", 
                "Arroyohondo", "Barranco de Loba", "Brazuelo de Papayal", 
                "Calamar", "Cantagallo", "Carmen de Bolívar", "Cicuco", 
                "Clemencia", "Córdoba", "El Carmen de Bolívar", "El Guamo", 
                "El Peñón", "Hatillo de Loba", "Magangué", "Mahates", 
                "Margarita", "María la Baja", "Mompós", "Montecristo", 
                "Morales", "Norosí", "Pinillos", "Regidor", "Río Viejo", 
                "San Cristóbal", "San Estanislao", "San Fernando", 
                "San Jacinto", "San Jacinto del Cauca", "San Juan Nepomuceno", 
                "San Martín de Loba", "San Pablo", "Santa Catalina", 
                "Santa Rosa", "Santa Rosa del Sur", "Simití", "Soplaviento", 
                "Talaigua Nuevo", "Tiquisio", "Turbaco", "Turbaná", 
                "Villanueva", "Zambrano"
            ],
            
            "Boyacá": [
                "Tunja", "Almeida", "Aquitania", "Arcabuco", "Belén", "Berbeo", 
                "Betéitiva", "Boavita", "Boyacá", "Briceño", "Buenavista", 
                "Busbanzá", "Caldas", "Campohermoso", "Cerinza", "Chinavita", 
                "Chiquinquirá", "Chíquiza", "Chiscas", "Chita", "Chitaraque", 
                "Chivatá", "Ciénega", "Cómbita", "Coper", "Corrales", 
                "Covarachía", "Cubará", "Cucaita", "Cuítiva", "Chíquiza", 
                "Chivor", "Duitama", "El Cocuy", "El Espino", "Firavitoba", 
                "Floresta", "Gachantivá", "Gámeza", "Garagoa", "Guacamayas", 
                "Guateque", "Guayatá", "Güicán", "Iza", "Jenesano", "Jericó", 
                "La Capilla", "La Uvita", "La Victoria", "Labranzagrande", 
                "Macanal", "Maripí", "Miraflores", "Mongua", "Monguí", 
                "Moniquirá", "Motavita", "Muzo", "Nobsa", "Nuevo Colón", 
                "Oicatá", "Otanche", "Pachavita", "Páez", "Paipa", "Pajarito", 
                "Panqueba", "Pauna", "Paya", "Paz de Río", "Pesca", "Pisba", 
                "Puerto Boyacá", "Quípama", "Ramiriquí", "Ráquira", "Rondón", 
                "Saboyá", "Sáchica", "Samacá", "San Eduardo", "San José de Pare", 
                "San Luis de Gaceno", "San Mateo", "San Miguel de Sema", 
                "San Pablo de Borbur", "Santa María", "Santa Rosa de Viterbo", 
                "Santa Sofía", "Santana", "Sativanorte", "Sativasur", 
                "Siachoque", "Soatá", "Socha", "Socotá", "Sogamoso", 
                "Somondoco", "Sora", "Soracá", "Sotaquirá", "Susacón", 
                "Sutamarchán", "Sutatenza", "Tasco", "Tenza", "Tibaná", 
                "Tibasosa", "Tinjacá", "Tipacoque", "Toca", "Togüí", 
                "Tópaga", "Tota", "Tununguá", "Turmequé", "Tuta", "Tutazá", 
                "Umbita", "Ventaquemada", "Villa de Leyva", "Viracachá", 
                "Zetaquira"
            ],
            
            "Caldas": [
                "Manizales", "Aguadas", "Anserma", "Aranzazu", "Belalcázar", 
                "Chinchiná", "Filadelfia", "La Dorada", "La Merced", 
                "Manzanares", "Marmato", "Marquetalia", "Marulanda", 
                "Neira", "Norcasia", "Pácora", "Palestina", "Pensilvania", 
                "Riosucio", "Risaralda", "Salamina", "Samaná", "San José", 
                "Supía", "Victoria", "Villamaría", "Viterbo"
            ],
            
            "Caquetá": [
                "Florencia", "Albania", "Belén de los Andaquíes", "Cartagena del Chairá", 
                "Curillo", "El Doncello", "El Paujil", "La Montañita", "Milán", 
                "Morelia", "Puerto Rico", "San José del Fragua", "San Vicente del Caguán", 
                "Solano", "Solita", "Valparaíso"
            ],
            
            "Casanare": [
                "Yopal", "Aguazul", "Chámeza", "Hato Corozal", "La Salina", 
                "Maní", "Monterrey", "Nunchía", "Orocué", "Paz de Ariporo", 
                "Pore", "Recetor", "Sabanalarga", "Sácama", "San Luis de Palenque", 
                "Támara", "Tauramena", "Trinidad", "Villanueva"
            ],
            
            "Cauca": [
                "Popayán", "Almaguer", "Argelia", "Balboa", "Bolívar", "Buenos Aires", 
                "Cajibío", "Caldono", "Caloto", "Corinto", "El Tambo", "Florencia", 
                "Guachené", "Guapí", "Inzá", "Jambaló", "La Sierra", "La Vega", 
                "López de Micay", "Mercaderes", "Miranda", "Morales", "Padilla", 
                "Páez", "Patía", "Piamonte", "Piendamó", "Puerto Tejada", 
                "Puracé", "Rosas", "San Sebastián", "Santa Rosa", "Santander de Quilichao", 
                "Silvia", "Sotará", "Suárez", "Sucre", "Timbío", "Timbiquí", 
                "Toribío", "Totoró", "Villa Rica"
            ],
            
            "Cesar": [
                "Valledupar", "Aguachica", "Agustín Codazzi", "Astrea", "Becerril", 
                "Bosconia", "Chimichagua", "Chiriguaná", "Curumaní", "El Copey", 
                "El Paso", "Gamarra", "González", "La Gloria", "La Jagua de Ibirico", 
                "La Paz", "Manaure", "Pailitas", "Pelaya", "Pueblo Bello", 
                "Río de Oro", "San Alberto", "San Diego", "San Martín", 
                "Tamalameque"
            ],
            
            "Chocó": [
                "Quibdó", "Acandí", "Alto Baudó", "Atrato", "Bagadó", 
                "Bahía Solano", "Bajo Baudó", "Bojayá", "Cértegui", "Condoto", 
                "El Cantón de San Pablo", "El Carmen de Atrato", "El Carmen del Darién", 
                "Istmina", "Juradó", "Litoral de San Juan", "Lloró", "Medio Atrato", 
                "Medio Baudó", "Medio San Juan", "Nóvita", "Nuquí", "Río Iró", 
                "Río Quito", "Riosucio", "San José del Palmar", "Sipí", "Tadó", 
                "Unguía", "Unión Panamericana"
            ],
            
            "Córdoba": [
                "Montería", "Ayapel", "Buenavista", "Canalete", "Cereté", 
                "Chimá", "Chinú", "Ciénaga de Oro", "Cotorra", "La Apartada", 
                "Lorica", "Los Córdobas", "Momil", "Montelíbano", "Moñitos", 
                "Planeta Rica", "Pueblo Nuevo", "Puerto Escondido", "Puerto Libertador", 
                "Purísima", "Sahagún", "San Andrés de Sotavento", "San Antero", 
                "San Bernardo del Viento", "San Carlos", "San José de Uré", 
                "San Pelayo", "Santa Cruz de Lorica", "Tierralta", "Tuchín", 
                "Valencia"
            ],
            
            "Cundinamarca": [
                "Soacha", "Agua de Dios", "Albán", "Anapoima", "Anolaima", 
                "Apulo", "Arbeláez", "Beltrán", "Bituima", "Bojacá", "Cabrera", 
                "Cachipay", "Cajicá", "Caparrapí", "Cáqueza", "Carmen de Carupa", 
                "Chaguaní", "Chía", "Chipaque", "Choachí", "Chocontá", 
                "Cogua", "Cota", "Cucunubá", "El Colegio", "El Peñón", 
                "El Rosal", "Facatativá", "Fómeque", "Fosca", "Funza", 
                "Fúquene", "Fusagasugá", "Gachalá", "Gachancipá", "Gachetá", 
                "Gama", "Girardot", "Granada", "Guachetá", "Guaduas", 
                "Guasca", "Guataquí", "Guatavita", "Guayabal de Síquima", 
                "Guayabetal", "Gutiérrez", "Jerusalén", "Junín", "La Calera", 
                "La Mesa", "La Palma", "La Peña", "La Vega", "Lenguazaque", 
                "Machetá", "Madrid", "Manta", "Medina", "Mosquera", 
                "Nariño", "Nemocón", "Nilo", "Nimaima", "Nocaima", 
                "Pacho", "Paime", "Pandi", "Paratebueno", "Pasca", 
                "Puerto Salgar", "Pulí", "Quebradanegra", "Quetame", 
                "Quipile", "Ricaurte", "San Antonio del Tequendama", 
                "San Bernardo", "San Cayetano", "San Francisco", 
                "San Juan de Rioseco", "Sasaima", "Sesquilé", "Sibaté", 
                "Silvania", "Simijaca", "Soacha", "Sopó", "Subachoque", 
                "Suesca", "Supatá", "Susa", "Sutatausa", "Tabio", 
                "Tausa", "Tena", "Tenjo", "Tibacuy", "Tibirita", 
                "Tocaima", "Tocancipá", "Topaipí", "Ubalá", "Ubaque", 
                "Ubaté", "Une", "Útica", "Venecia", "Vergara", "Vianí", 
                "Villagómez", "Villapinzón", "Villeta", "Viotá", 
                "Yacopí", "Zipacón", "Zipaquirá"
            ],
            
            "Guainía": [
                "Inírida", "Barranco Minas", "Cacahual", "La Guadalupe", 
                "Morichal", "Pana Pana", "Puerto Colombia", "San Felipe"
            ],
            
            "Guaviare": [
                "San José del Guaviare", "Calamar", "El Retorno", "Miraflores"
            ],
            
            "Huila": [
                "Neiva", "Acevedo", "Agrado", "Aipe", "Algeciras", "Altamira", 
                "Baraya", "Campoalegre", "Colombia", "Elías", "Garzón", 
                "Gigante", "Guadalupe", "Hobo", "Íquira", "Isnos", "La Argentina", 
                "La Plata", "Nátaga", "Oporapa", "Paicol", "Palermo", "Palestina", 
                "Pital", "Pitalito", "Rivera", "Saladoblanco", "San Agustín", 
                "Santa María", "Suaza", "Tarqui", "Tello", "Teruel", "Tesalia", 
                "Timaná", "Villavieja", "Yaguará"
            ],
            
            "La Guajira": [
                "Riohacha", "Albania", "Barrancas", "Dibulla", "Distracción", 
                "El Molino", "Fonseca", "Hatonuevo", "La Jagua del Pilar", 
                "Maicao", "Manaure", "San Juan del Cesar", "Uribia", "Urumita", 
                "Villanueva"
            ],
            
            "Magdalena": [
                "Santa Marta", "Algarrobo", "Aracataca", "Ariguaní", "Cerro de San Antonio", 
                "Chibolo", "Chibolo", "Ciénaga", "Concordia", "El Banco", 
                "El Piñón", "El Retén", "Fundación", "Guamal", "Nueva Granada", 
                "Pedraza", "Pijiño del Carmen", "Pivijay", "Plato", "Pueblo Viejo", 
                "Remolino", "Sabanas de San Ángel", "Salamina", "San Sebastián de Buenavista", 
                "San Zenón", "Santa Ana", "Santa Bárbara de Pinto", "Sitionuevo", 
                "Tenerife", "Zapayán", "Zona Bananera"
            ],
            
            "Meta": [
                "Villavicencio", "Acacías", "Barranca de Upía", "Cabuyaro", 
                "Castilla la Nueva", "Cumaral", "El Calvario", "El Castillo", 
                "El Dorado", "Fuente de Oro", "Granada", "Guamal", "Mapiripán", 
                "Mesetas", "La Macarena", "La Uribe", "Lejanías", "Puerto Concordia", 
                "Puerto Gaitán", "Puerto López", "Puerto Lleras", "Puerto Rico", 
                "Restrepo", "San Carlos de Guaroa", "San Juan de Arama", 
                "San Juanito", "San Martín", "Vista Hermosa"
            ],
            
            "Nariño": [
                "Pasto", "Albán", "Aldana", "Ancuyá", "Arboleda", "Barbacoas", 
                "Belén", "Buesaco", "Colón", "Consacá", "Contadero", "Córdoba", 
                "Cuaspud", "Cumbal", "Cumbitara", "Chachagüí", "El Charco", 
                "El Peñol", "El Rosario", "El Tablón de Gómez", "El Tambo", 
                "Francisco Pizarro", "Funes", "Guachucal", "Guaitarilla", 
                "Gualmatán", "Iles", "Imués", "Ipiales", "La Cruz", 
                "La Florida", "La Llanada", "La Tola", "La Unión", "Leiva", 
                "Linares", "Los Andes", "Magüí", "Mallama", "Mosquera", 
                "Nariño", "Olaya Herrera", "Ospina", "Policarpa", "Potosí", 
                "Providencia", "Puerres", "Pupiales", "Ricaurte", "Roberto Payán", 
                "Samaniego", "San Bernardo", "San Lorenzo", "San Pablo", 
                "San Pedro de Cartago", "Sandoná", "Santa Bárbara", 
                "Santacruz", "Sapuyes", "Taminango", "Tangua", "Tumaco", 
                "Túquerres", "Yacuanquer"
            ],
            
            "Norte de Santander": [
                "Cúcuta", "Ábrego", "Arboledas", "Bochalema", "Bucarasica", 
                "Cáchira", "Cácota", "Chinácota", "Chitagá", "Convención", 
                "Cucutilla", "Durania", "El Carmen", "El Tarra", "El Zulia", 
                "Gramalote", "Hacarí", "Herrán", "La Esperanza", "La Playa", 
                "Labateca", "Los Patios", "Lourdes", "Mutiscua", "Ocaña", 
                "Pamplona", "Pamplonita", "Puerto Santander", "Ragonvalia", 
                "Salazar", "San Calixto", "San Cayetano", "Santiago", 
                "Sardinata", "Silos", "Teorama", "Tibú", "Toledo", 
                "Villa Caro", "Villa del Rosario"
            ],
            
            "Putumayo": [
                "Mocoa", "Colón", "Orito", "Puerto Asís", "Puerto Caicedo", 
                "Puerto Guzmán", "Puerto Leguízamo", "San Francisco", 
                "San Miguel", "Santiago", "Sibundoy", "Valle del Guamuez", 
                "Villagarzón"
            ],
            
            "Quindío": [
                "Armenia", "Buenavista", "Calarcá", "Circasia", "Córdoba", 
                "Filandia", "Génova", "La Tebaida", "Montenegro", "Pijao", 
                "Quimbaya", "Salento"
            ],
            
            "Risaralda": [
                "Pereira", "Apía", "Balboa", "Belén de Umbría", "Dosquebradas", 
                "Guática", "La Celia", "La Virginia", "Marsella", "Mistrató", 
                "Pueblo Rico", "Quinchía", "Santuario", "Santa Rosa de Cabal"
            ],
            
            "San Andrés y Providencia": [
                "San Andrés", "Providencia", "Santa Catalina"
            ],
            
            "Santander": [
                "Bucaramanga", "Aguada", "Albania", "Aratoca", "Barbosa", 
                "Barichara", "Barrancabermeja", "Betulia", "Bolívar", 
                "Cabrera", "California", "Capitanejo", "Carcasí", "Cepitá", 
                "Cerrito", "Charalá", "Charta", "Chima", "Chipatá", "Cimitarra", 
                "Concepción", "Confines", "Contratación", "Coromoro", "Curití", 
                "El Carmen de Chucurí", "El Guacamayo", "El Peñón", "El Playón", 
                "Encino", "Enciso", "Florián", "Floridablanca", "Galán", 
                "Gámbita", "Girón", "Guaca", "Guadalupe", "Guapotá", 
                "Guavatá", "Güepsa", "Hato", "Jesús María", "Jordán", 
                "La Belleza", "La Paz", "Landázuri", "Lebrija", "Los Santos", 
                "Macaravita", "Málaga", "Matanza", "Mogotes", "Molagavita", 
                "Ocamonte", "Oiba", "Onzaga", "Palmar", "Palmas del Socorro", 
                "Páramo", "Piedecuesta", "Pinchote", "Puente Nacional", 
                "Puerto Parra", "Puerto Wilches", "Rionegro", "Sabana de Torres", 
                "San Andrés", "San Benito", "San Gil", "San Joaquín", 
                "San José de Miranda", "San Miguel", "San Vicente de Chucurí", 
                "Santa Bárbara", "Santa Helena del Opón", "Simacota", 
                "Suaita", "Sucre", "Suratá", "Tona", "Valle de San José", 
                "Vélez", "Vetas", "Villanueva", "Zapatoca"
            ],
            
            "Sucre": [
                "Sincelejo", "Buenavista", "Caimito", "Colosó", "Coveñas", 
                "Chalán", "El Roble", "Galeras", "Guaranda", "La Unión", 
                "Los Palmitos", "Majagual", "Morroa", "Ovejas", "Palmito", 
                "Sampués", "San Benito Abad", "San Juan de Betulia", 
                "San Marcos", "San Onofre", "San Pedro", "Santiago de Tolú", 
                "Sincé", "Sucre", "Tolú", "Tolú Viejo"
            ],
            
            "Tolima": [
                "Ibagué", "Alpujarra", "Alvarado", "Ambalema", "Anzoátegui", 
                "Armero", "Ataco", "Cajamarca", "Carmen de Apicalá", "Casabianca", 
                "Chaparral", "Coello", "Coyaima", "Cunday", "Dolores", 
                "El Espino", "Falan", "Flandes", "Fresno", "Guamo", 
                "Herveo", "Honda", "Icononzo", "Lérida", "Líbano", "Mariquita", 
                "Melgar", "Murillo", "Natagaima", "Ortega", "Palocabildo", 
                "Piedras", "Planadas", "Prado", "Purificación", "Rioblanco", 
                "Roncesvalles", "Rovira", "Saldaña", "San Antonio", 
                "San Luis", "Santa Isabel", "Suárez", "Valle de San Juan", 
                "Venadillo", "Villahermosa", "Villarrica"
            ],
            
            "Valle del Cauca": [
                "Cali", "Alcalá", "Andalucía", "Ansermanuevo", "Argelia", 
                "Bolívar", "Buenaventura", "Buga", "Bugalagrande", "Caicedonia", 
                "Candelaria", "Cartago", "Dagua", "El Águila", "El Cairo", 
                "El Cerrito", "El Dovio", "Florida", "Ginebra", "Guacarí", 
                "Guadalajara de Buga", "Jamundí", "La Cumbre", "La Unión", 
                "La Victoria", "Obando", "Palmira", "Pradera", "Restrepo", 
                "Riofrío", "Roldanillo", "San Pedro", "Sevilla", "Toro", 
                "Trujillo", "Tuluá", "Ulloa", "Versalles", "Vijes", "Yotoco", 
                "Yumbo", "Zarzal"
            ],
            
            "Vaupés": [
                "Mitú", "Carurú", "Pacoa", "Papunahua", "Taraira", "Yavaraté"
            ],
            
            "Vichada": [
                "Puerto Carreño", "Cumaribo", "La Primavera", "Santa Rosalía"
            ]
        }
        
        # 🔹 Ordenar departamentos alfabéticamente
        departamentos_ordenados = sorted(self.departamentos_municipios.keys())
        self.fields['departamento'].choices = [('', 'Seleccione un departamento')] + [(d, d) for d in departamentos_ordenados]
        
        # 🔹 CORRECCIÓN: Cargar municipios SIEMPRE que haya un departamento seleccionado
        # Primero verificar si hay datos en el formulario (POST)
        if self.data and 'departamento' in self.data:
            departamento_seleccionado = self.data.get('departamento')
        # Si no, verificar si hay datos iniciales
        elif self.initial and 'departamento' in self.initial:
            departamento_seleccionado = self.initial.get('departamento')
        # Si no, verificar si hay una instancia (edición)
        elif self.instance and self.instance.departamento:
            departamento_seleccionado = self.instance.departamento
        else:
            departamento_seleccionado = None
        
        # 🔹 Cargar municipios si hay un departamento seleccionado
        if departamento_seleccionado and departamento_seleccionado in self.departamentos_municipios:
            municipios = self.departamentos_municipios.get(departamento_seleccionado, [])
            municipios_ordenados = sorted(municipios)
            
            self.fields['municipio'].choices = [('', 'Seleccione un municipio')] + [(m, m) for m in municipios_ordenados]
            self.fields['municipio'].widget.attrs['disabled'] = False
        else:
            self.fields['municipio'].choices = [('', 'Primero seleccione un departamento')]
            self.fields['municipio'].widget.attrs['disabled'] = True
    
    # 🔹 VALIDACIÓN PERSONALIZADA PARA MUNICIPIO
    def clean_municipio(self):
        municipio = self.cleaned_data.get('municipio')
        departamento = self.cleaned_data.get('departamento')
        
        if departamento and municipio:
            # Verificar que el municipio pertenece al departamento
            municipios_validos = self.departamentos_municipios.get(departamento, [])
            if municipio not in municipios_validos:
                raise forms.ValidationError(
                    f"El municipio '{municipio}' no pertenece al departamento '{departamento}'."
                )
        
        return municipio
    
    # 🔹 NUEVO: Validación personalizada para el teléfono
    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        
        if telefono:
            # Remover espacios, guiones, paréntesis
            telefono_limpio = ''.join(c for c in telefono if c.isdigit())
            
            # Validar longitud
            if len(telefono_limpio) < 7 or len(telefono_limpio) > 15:
                raise forms.ValidationError('El teléfono debe tener entre 7 y 15 dígitos.')
            
            # Validar que comience con un código válido para Colombia
            # Códigos de celular: 3[0-9]{9}
            # Códigos fijos: [1-8][0-9]{6,7}
            if not (telefono_limpio.startswith('3') or 
                    (telefono_limpio[0] in '12345678' and len(telefono_limpio) <= 10)):
                raise forms.ValidationError('Número de teléfono no válido para Colombia.')
        
        return telefono_limpio if telefono else telefono
    
    # 🔹 NUEVO: Validación personalizada para el email
    def clean_email(self):
        email = self.cleaned_data.get('email')
        
        if email:
            # Validar formato básico
            if '@' not in email or '.' not in email.split('@')[1]:
                raise forms.ValidationError('Por favor ingresa un correo electrónico válido.')
            
            # Validar que no sea un dominio temporal o inválido
            dominios_invalidos = ['example.com', 'test.com', 'mailinator.com', 'tempmail.com']
            dominio = email.split('@')[1].lower()
            
            if dominio in dominios_invalidos:
                raise forms.ValidationError('Por favor usa un correo electrónico válido.')
        
        return email

    # 🔹 Para compatibilidad con datos antiguos
    @property
    def ciudad(self):
        return self.cleaned_data.get('municipio', '')


# ============================================================
# ADMIN FORM — ACTUALIZADO CON LA OPCIÓN CANCELADO
# ============================================================
class PedidoCarritoAdminForm(forms.ModelForm):
    class Meta:
        model = PedidoCarrito
        fields = [
            'numero_guia',
            'empresa_envio',
            'estado_envio',
            'estado_pago',
            'motivo_cancelacion',
        ]