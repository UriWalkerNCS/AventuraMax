# CONFIGURACION GENERAL DE LA VENTANA Y DEL JUEGO
WIDTH_WINDOW = 900
HEIGHT_WINDOW = 700
COLOR_FONDO = (0,50,150)
FPS = 60
VELOCIDAD = 5

# CONFIGURACION DE VIDA, DANIO, CURACION Y PICOS
VIDA_MAXIMA = 150
DANO_PICOS = 10
CURACION_BEBIDA = 25
TIEMPO_DANO_PICOS = 500
TIEMPO_INVULNERABLE = 700
TIEMPO_REAPARICION = 1000

# CONFIGURACION DE LOS PERSONAJES JUGABLES
PERSONAJES = {
    "caballero": {
        "nombre": "Caballero",
        "descripcion": [
            "Guerrero equilibrado.",
            "ESPACIO: espada",
            "F: arco a distancia",
        ],
    },
    "max": {
        "nombre": "Max",
        "descripcion": [
            "Espadachin veloz.",
            "ESPACIO: espada",
            "F: arco a distancia",
        ],
    },
    "mago": {
        "nombre": "Mago",
        "descripcion": [
            "Hechicero a distancia.",
            "ESPACIO: magia",
            "Q: escudo, E: pocion",
        ],
    },
}
ORDEN_PERSONAJES = ["caballero", "max", "mago"]

# RETRATOS PARA LA PANTALLA DE SELECCION DE PERSONAJE
RETRATOS_PERSONAJES = {
    "caballero": "assets/Image/CaballeroPrincipal.png",
    "max": "assets/Image/MaxPrincipal.png",
    "mago": "assets/Image/MagoPrincipal.png",
}

# CONTROLES COMUNES A TODOS LOS PERSONAJES
MULTIPLICADOR_CORRER = 1.6
VELOCIDAD_SALTO = 9
ENFRIAMIENTO_SALTO = 650
TIEMPO_INVULNERABLE_SALTO = 350


# CONFIGURACION DE LOS SLIMES
CANTIDAD_SLIMES = 5
CANTIDAD_SLIMES_NIVEL_2 = 5
CANTIDAD_SLIMES_NIVEL_3 = 10
VIDA_SLIME = 30
VIDA_SLIME_CHICO = 50
DANO_SLIME = 10
DANO_SLIME_CHICO = 50
VELOCIDAD_SLIME = 1
VELOCIDAD_SLIME_CHICO = 1
RANGO_ATAQUE_SLIME = 42
RANGO_ATAQUE_SLIME_CHICO = 28
TIEMPO_ENTRE_ATAQUES_SLIME = 900
ANCHO_SLIME = 72
ALTO_SLIME = 56
ANCHO_SLIME_CHICO = 40
ALTO_SLIME_CHICO = 32
CANTIDAD_HIJOS_SLIME = 20

# CONFIGURACION DEL GOLEM (JEFE FINAL DEL NIVEL 4)
ANCHO_GOLEM = 110
ALTO_GOLEM = 110
VIDA_GOLEM = 600
DANO_GOLEM = 25
VELOCIDAD_GOLEM = 2
RANGO_ATAQUE_GOLEM = 60
HITBOX_ANCHO_GOLEM = 54
HITBOX_ALTO_GOLEM = 46
TIEMPO_ENTRE_ATAQUES_GOLEM = 1100

# Enemigos: slime original, cosmico, slime dark y hielo.
TIPOS_ENEMIGO = [
    {
        "id": "slime",
        "archivo": "slimeattak_sheet.png",
        "es_sheet": True,
        "cantidad_frames": 12,
        "ancho": ANCHO_SLIME,
        "alto": ALTO_SLIME,
        "vida": VIDA_SLIME,
        "dano": DANO_SLIME,
        "velocidad": VELOCIDAD_SLIME,
        "rango": RANGO_ATAQUE_SLIME,
        "hitbox_ancho": 32,
        "hitbox_alto": 24,
        "divide": True,
        "color_barra": (80, 210, 90),
    },
    {
        "id": "cosmico",
        "archivo": "cosmico.png",
        "es_sheet": True,
        "cantidad_frames": 8,
        "frames_idle": 8,
        "golpe_inicio": 3,
        "golpe_fin": 6,
        "ancho": 80,
        "alto": 80,
        "vida": 42,
        "dano": 14,
        "velocidad": 2,
        "rango": 46,
        "hitbox_ancho": 34,
        "hitbox_alto": 30,
        "divide": True,
        "color_barra": (170, 90, 255),
    },
    {
        "id": "slime_dark",
        "archivo": "slime_dark.png",
        "ancho": 68,
        "alto": 56,
        "vida": 40,
        "dano": 12,
        "velocidad": 2,
        "rango": 42,
        "hitbox_ancho": 32,
        "hitbox_alto": 24,
        "divide": True,
        "color_barra": (120, 70, 180),
    },
    {
        "id": "hielo",
        "archivo": "hielo_sheet.png",
        "es_sheet": True,
        "cantidad_frames": 12,
        "ancho": 72,
        "alto": 72,
        "vida": 38,
        "dano": 13,
        "velocidad": 2,
        "rango": 44,
        "hitbox_ancho": 32,
        "hitbox_alto": 28,
        "divide": True,
        "color_barra": (120, 210, 255),
    },
]

# NIVELES
# Para agregar otro nivel, copia un bloque { ... } dentro de esta lista.
# archivo: mapa .tmx de la carpeta assets/tiles
# cantidad_slimes: cuántos slimes grandes salen
# inicio: tile (columna, fila) donde aparece el jugador
NIVELES = [
    {
        "archivo": "assets/tiles/MapaPuntosEstorbos.tmx",
        "cantidad_slimes": CANTIDAD_SLIMES,
        "inicio": (2, 10),
    },
    {
        "archivo": "assets/tiles/MapaPuntosEstorbos.tmx",
        "cantidad_slimes": CANTIDAD_SLIMES_NIVEL_2,
        "inicio": (2, 10),
    },
    {
        "archivo": "assets/tiles/MapaGrande_Puntos.tmx",
        "cantidad_slimes": 1,
        "vida": 300,
        "inicio": (2, 10),
        "jefe": "slime",
    },
    {
        "archivo": "assets/tiles/Mapa_escenario_grande.tmx",
        "cantidad_slimes": CANTIDAD_SLIMES_NIVEL_3,
        "inicio": (2, 10),
    },
    {
        "archivo": "assets/tiles/MapaGrande_Puntos.tmx",
        "cantidad_slimes": 1,
        "vida": 480,
        "inicio": (2, 10),
        "jefe": "slime",
        "rescate": "max",
        "nombre": "Rescate de Max",
    },
    {
        "archivo": "assets/tiles/Mapa_escenario_grande.tmx",
        "cantidad_slimes": 12,
        "inicio": (2, 10),
        "nombre": "Bosque de los slimes",
    },
    {
        "archivo": "assets/tiles/MapaPuntosEstorbos.tmx",
        "cantidad_slimes": 15,
        "inicio": (2, 10),
        "nombre": "Ruinas infestadas",
    },
    {
        "archivo": "assets/tiles/MapaGrande_Puntos.tmx",
        "cantidad_slimes": 1,
        "vida": 520,
        "inicio": (2, 10),
        "jefe": "hielo",
        "rescate": "mago",
        "nombre": "Rescate del Mago",
    },
    {
        "archivo": "assets/tiles/Mapa_escenario_grande.tmx",
        "cantidad_slimes": 18,
        "inicio": (2, 10),
        "nombre": "Camino congelado",
    },
    {
        "archivo": "assets/tiles/MapaGrande_Puntos.tmx",
        "cantidad_slimes": 0,
        "inicio": (2, 10),
        "jefe": "golem",
        "nombre": "Jefe final",
    },
    {
        "archivo": "assets/tiles/Mapa_escenario_grande.tmx",
        "cantidad_slimes": 0,
        "inicio": (3, 15),
        "tienda": True,
        "nombre": "Tienda del vendedor",
    },
]