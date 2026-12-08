import json
import math
import os
import random
import sys

import pygame

from player import Player
from mapa import Mapa
from cofre import (
    CapsulaRescate,
    Cofre,
    MonedaTirada,
    ObjetoRompible,
    PuertaNivel,
)
from slime import crear_slimes
from jefe import crear_jefe
import constantes as const


pygame.init()
if not pygame.mixer.get_init():
    pygame.mixer.init()

sonido_espada = pygame.mixer.Sound("assets/sounds/sword.5.ogg")
sonido_victoria = pygame.mixer.Sound("assets/sounds/Victory.mp3")
sonido_arco = pygame.mixer.Sound("assets/sounds/arco.wav")
sonido_pocion = pygame.mixer.Sound("assets/sounds/drinkwater.mp3")
sonido_curacion_mago = pygame.mixer.Sound("assets/sounds/Cure1.wav")
sonido_ataque_slime = pygame.mixer.Sound("assets/sounds/SlimeAttk.wav")
sonido_salto = pygame.mixer.Sound("assets/sounds/SplashJump.wav")
sonido_muerte = pygame.mixer.Sound("assets/sounds/Died.wav")
MUSICA_NORMAL = "assets/sounds/Woodland Fantasy.mp3"
MUSICA_JEFE_FINAL = "assets/sounds/main_theme.ogg"
musica_actual = None
musica_activada = True


def reproducir_musica(ruta):
    global musica_actual

    if not musica_activada:
        pygame.mixer.music.stop()
        musica_actual = None
        return

    if musica_actual != ruta or not pygame.mixer.music.get_busy():
        pygame.mixer.music.load(ruta)
        pygame.mixer.music.play(-1)
        musica_actual = ruta


def actualizar_musica_nivel(indice):
    ruta = (
        MUSICA_JEFE_FINAL
        if const.NIVELES[indice].get("jefe")
        else MUSICA_NORMAL
    )
    reproducir_musica(ruta)


def recibir_dano_jugador(dano, ignorar_escudo=False):
    estaba_muriendo = player1.muriendo
    recibio_dano = player1.recibir_dano(
        dano,
        ignorar_escudo=ignorar_escudo,
    )
    if recibio_dano and not estaba_muriendo and player1.muriendo:
        sonido_muerte.play()
    return recibio_dano


# =========================================================
# VENTANA
# =========================================================

window = pygame.display.set_mode(
    (1200, 700),
    pygame.RESIZABLE
)

reloj = pygame.time.Clock()

pygame.display.set_caption("AventuraMax")
reproducir_musica(MUSICA_NORMAL)

# =========================================================
# MAPA Y NIVELES
# =========================================================

indice_nivel = 0
nivel_maximo_desbloqueado = 0
juego_ganado = False
juego_perdido = False
en_pausa = False
error_guardado_victoria = ""
fuente_hud = pygame.font.Font(None, 32)
fuente_titulo = pygame.font.Font(None, 64)
fuente_menu = pygame.font.Font(None, 36)
fuente_pequena = pygame.font.Font(None, 24)
DIRECTORIO_DATOS = (
    os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
        "AventuraMax",
    )
    if getattr(sys, "frozen", False)
    else os.path.dirname(os.path.abspath(__file__))
)
CARPETA_GUARDADO = os.path.join(DIRECTORIO_DATOS, "Guard")
ARCHIVO_GUARDADO = os.path.join(
    CARPETA_GUARDADO,
    "partida_guardada.json",
)
ARCHIVO_GUARDADO_ANTERIOR = os.path.join(
    DIRECTORIO_DATOS,
    "partida_guardada.json",
)
DIFICULTADES = (
    ("Normal", 1.0),
    ("Difícil", 1.5),
    ("Imposible", 2.0),
)
dificultad_actual = DIFICULTADES[0][1]
nivel_inicio = 0
nivel_antes_taberna = None
VENDEDOR_POS = None
MISIONES_POS = None
COFRE_ACTUAL = None
MONEDAS_TIRADAS = []
OBJETOS_ROMPIBLES = []
PUERTA_ACTUAL = None
llave_obtenida = False
llave_generada = False
CAPSULA_ACTUAL = None
rescate_activo = False
mensaje_jefe_final_activo = False
personaje_rescatado = None
personajes_desbloqueados = {"caballero"}
mensaje_cofre = ""
mensaje_cofre_hasta = 0
TIENDA_ITEMS = (
    {
        "nombre": "Pocion roja",
        "descripcion": "Recupera 50 puntos de vida.",
        "tipo": "pocion",
        "clave": "roja",
        "costo": 30,
        "moneda": "plata",
        "imagen": "assets/Objetos/PosionRoja.png",
    },
    {
        "nombre": "Pocion azul",
        "descripcion": "Inmunidad durante 8 segundos.",
        "tipo": "pocion",
        "clave": "azul",
        "costo": 4,
        "moneda": "oro",
        "imagen": "assets/Objetos/PosionAzul.png",
    },
    {
        "nombre": "Pocion verde",
        "descripcion": "Velocidad extra durante 8 segundos.",
        "tipo": "pocion",
        "clave": "verde",
        "costo": 35,
        "moneda": "plata",
        "imagen": "assets/Objetos/PosionVerde.png",
    },
    {
        "nombre": "Pocion amarilla",
        "descripcion": "Doble dano durante 8 segundos.",
        "tipo": "pocion",
        "clave": "amarilla",
        "costo": 4,
        "moneda": "oro",
        "imagen": "assets/Objetos/PosionAmarilla.png",
    },
    {
        "nombre": "Mejora de dano",
        "descripcion": "Aumenta el dano en 5 puntos.",
        "tipo": "mejora",
        "clave": "dano",
        "costo": 5,
        "moneda": "diamantes",
        "maximo": 3,
    },
    {
        "nombre": "Mejora de velocidad",
        "descripcion": "Aumenta la velocidad en 1 punto.",
        "tipo": "mejora",
        "clave": "velocidad",
        "costo": 5,
        "moneda": "diamantes",
        "maximo": 3,
    },
    {
        "nombre": "Inmunidad permanente",
        "descripcion": "El personaje ya no recibe dano.",
        "tipo": "mejora",
        "clave": "inmune",
        "costo": 10,
        "moneda": "diamantes",
        "maximo": 1,
    },
    {
        "nombre": "Mejora de vida",
        "descripcion": "Aumenta la vida maxima en 30.",
        "tipo": "mejora",
        "clave": "vida",
        "costo": 4,
        "moneda": "diamantes",
        "maximo": 3,
    },
)
IMAGENES_POCIONES = {
    item["clave"]: pygame.image.load(item["imagen"]).convert_alpha()
    for item in TIENDA_ITEMS
    if item["tipo"] == "pocion"
}
IMAGENES_MONEDAS = {
    "oro": pygame.image.load("assets/Objetos/MonedaOro.png").convert_alpha(),
    "plata": pygame.image.load("assets/Objetos/MonedaaPlata.png").convert_alpha(),
    "diamantes": pygame.image.load("assets/Objetos/Diamante.png").convert_alpha(),
}
IMAGENES_MEJORAS = {
    "vida": pygame.image.load("assets/Objetos/Corazon.png").convert_alpha(),
    "velocidad": pygame.image.load("assets/Objetos/Velocidad.png").convert_alpha(),
    "inmune": pygame.image.load("assets/Objetos/Escudo.png").convert_alpha(),
    "dano": pygame.image.load("assets/Objetos/Espada.png").convert_alpha(),
}
IMAGEN_VENDEDOR = pygame.image.load(
    "assets/Objetos/VendedorMisterioso.png"
).convert_alpha()
IMAGEN_MISIONES_ESTANTE = pygame.image.load(
    "assets/Objetos/MisionesEstante.png"
).convert_alpha()
IMAGEN_ICONO_MISIONES = pygame.image.load(
    "assets/Objetos/Misiones.png"
).convert_alpha()
IMAGEN_EXPERIENCIA = pygame.image.load(
    "assets/Objetos/Experiencia.png"
).convert_alpha()
IMAGEN_LLAVE = pygame.image.load(
    "assets/Objetos/llave.png"
).convert_alpha()
IMAGENES_RESCATADOS = {
    "max": pygame.image.load(
        "assets/salvados/MaxSalvado.png"
    ).convert_alpha(),
    "mago": pygame.image.load(
        "assets/salvados/MagoSalvado.png"
    ).convert_alpha(),
}
tienda_abierta = False
misiones_abiertas = False
tienda_seleccion = 0
mensaje_tienda = ""
mensaje_tienda_hasta = 0


# =========================================================
# PANTALLA DE SELECCION DE PERSONAJE
# =========================================================

def pantalla_historia_principal(ventana):
    global window

    directorio = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "assets",
        "Origen",
    )
    archivos = [
        nombre
        for nombre in os.listdir(directorio)
        if os.path.splitext(nombre)[1].lower() in (".jpg", ".jpeg", ".png")
    ]

    def orden_historia(nombre):
        episodio = os.path.splitext(nombre)[0]
        if episodio.lower().startswith("episodio"):
            numero = episodio[len("episodio"):]
            if numero.isdigit():
                return 0, int(numero), nombre.casefold()
            if numero.lower() == "final":
                return 1, 0, nombre.casefold()
        return 2, 0, nombre.casefold()

    archivos.sort(key=orden_historia)
    if not archivos:
        raise RuntimeError(
            f"No se encontraron imágenes de historia en {directorio}."
        )

    imagenes = [
        pygame.image.load(os.path.join(directorio, nombre)).convert()
        for nombre in archivos
    ]
    indice = 0
    esperando_soltar_enter = False
    tamano_ventana = None
    imagen_escalada = None

    while indice < len(imagenes):
        reloj.tick(const.FPS)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if evento.type == pygame.VIDEORESIZE:
                ventana = pygame.display.set_mode(
                    (evento.w, evento.h),
                    pygame.RESIZABLE,
                )
                window = ventana
                tamano_ventana = None
            elif evento.type == pygame.KEYUP and evento.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
            ):
                esperando_soltar_enter = False
            elif evento.type == pygame.KEYDOWN and evento.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
            ) and not esperando_soltar_enter:
                indice += 1
                esperando_soltar_enter = True
                tamano_ventana = None

        if indice >= len(imagenes):
            break

        if tamano_ventana != ventana.get_size():
            imagen = imagenes[indice]
            escala = min(
                ventana.get_width() / imagen.get_width(),
                ventana.get_height() / imagen.get_height(),
            )
            tamano = (
                max(1, round(imagen.get_width() * escala)),
                max(1, round(imagen.get_height() * escala)),
            )
            imagen_escalada = pygame.transform.smoothscale(imagen, tamano)
            tamano_ventana = ventana.get_size()

        ventana.fill((0, 0, 0))
        ventana.blit(
            imagen_escalada,
            imagen_escalada.get_rect(
                center=(ventana.get_width() // 2, ventana.get_height() // 2)
            ),
        )
        barra = pygame.Rect(0, ventana.get_height() - 48, ventana.get_width(), 48)
        pygame.draw.rect(ventana, (0, 0, 0), barra)
        texto_instruccion = (
            "EPISODIO FINAL - ENTER para empezar la aventura"
            if indice == len(imagenes) - 1
            else f"ENTER para continuar  ({indice + 1}/{len(imagenes)})"
        )
        instruccion = fuente_pequena.render(
            texto_instruccion,
            True,
            (255, 255, 255),
        )
        ventana.blit(
            instruccion,
            instruccion.get_rect(
                center=(ventana.get_width() // 2, barra.centery)
            ),
        )
        pygame.display.flip()


def pantalla_seleccion_personaje(ventana):
    global window

    seleccion = 0
    opciones = const.ORDEN_PERSONAJES
    esperando = True

    retratos = {}
    for tipo in opciones:
        imagen = pygame.image.load(const.RETRATOS_PERSONAJES[tipo]).convert_alpha()
        retratos[tipo] = imagen

    while esperando:

        reloj.tick(const.FPS)

        for evento in pygame.event.get():

            if evento.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit

            elif evento.type == pygame.VIDEORESIZE:
                ventana = pygame.display.set_mode(
                    (evento.w, evento.h),
                    pygame.RESIZABLE
                )
                window = ventana

            elif evento.type == pygame.KEYDOWN:

                if evento.key in (pygame.K_LEFT, pygame.K_a):
                    seleccion = (seleccion - 1) % len(opciones)

                elif evento.key in (pygame.K_RIGHT, pygame.K_d):
                    seleccion = (seleccion + 1) % len(opciones)

                elif evento.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    tipo_seleccionado = opciones[seleccion]
                    if tipo_seleccionado in personajes_desbloqueados:
                        return tipo_seleccionado

        ventana.fill(const.COLOR_FONDO)

        titulo = fuente_titulo.render("Elige tu personaje", True, (255, 220, 80))
        ventana.blit(
            titulo,
            (ventana.get_width() // 2 - titulo.get_width() // 2, 60)
        )

        ancho_carta = 260
        alto_carta = 420
        espacio = 40
        ancho_total = len(opciones) * ancho_carta + (len(opciones) - 1) * espacio
        inicio_x = ventana.get_width() // 2 - ancho_total // 2
        y_carta = ventana.get_height() // 2 - alto_carta // 2

        for indice, tipo in enumerate(opciones):
            datos = const.PERSONAJES[tipo]
            x_carta = inicio_x + indice * (ancho_carta + espacio)
            resaltado = indice == seleccion
            bloqueado = tipo not in personajes_desbloqueados

            color_borde = (255, 220, 80) if resaltado else (120, 120, 140)
            color_fondo = (40, 60, 110) if resaltado else (25, 35, 60)

            carta = pygame.Rect(x_carta, y_carta, ancho_carta, alto_carta)
            pygame.draw.rect(ventana, color_fondo, carta, border_radius=12)
            pygame.draw.rect(ventana, color_borde, carta, width=3, border_radius=12)

            retrato = retratos[tipo]
            alto_retrato = 220
            ancho_retrato = int(
                retrato.get_width() * (alto_retrato / retrato.get_height())
            )
            ancho_retrato = min(ancho_retrato, ancho_carta - 30)
            retrato_escalado = pygame.transform.smoothscale(
                retrato, (ancho_retrato, alto_retrato)
            )
            ventana.blit(
                retrato_escalado,
                (carta.centerx - ancho_retrato // 2, carta.y + 16)
            )
            if bloqueado:
                area_retrato = pygame.Rect(
                    carta.centerx - ancho_retrato // 2,
                    carta.y + 16,
                    ancho_retrato,
                    alto_retrato,
                )
                sombra = pygame.Surface(area_retrato.size, pygame.SRCALPHA)
                sombra.fill((0, 0, 0, 175))
                ventana.blit(sombra, area_retrato)
                etiqueta_bloqueado = fuente_menu.render(
                    "BLOQUEADO",
                    True,
                    (255, 185, 150),
                )
                ventana.blit(
                    etiqueta_bloqueado,
                    etiqueta_bloqueado.get_rect(center=area_retrato.center),
                )

            nombre = fuente_menu.render(
                datos["nombre"],
                True,
                (150, 150, 160) if bloqueado else (240, 240, 240),
            )
            ventana.blit(
                nombre,
                (carta.centerx - nombre.get_width() // 2, carta.y + 16 + alto_retrato + 10)
            )

            for linea_indice, linea in enumerate(datos["descripcion"]):
                texto = fuente_pequena.render(linea, True, (210, 210, 220))
                ventana.blit(
                    texto,
                    (
                        carta.centerx - texto.get_width() // 2,
                        carta.y + 16 + alto_retrato + 50 + linea_indice * 26
                    )
                )

            if bloqueado:
                nivel_rescate = 5 if tipo == "max" else 8
                texto_rescate = fuente_pequena.render(
                    f"Rescatalo en el nivel {nivel_rescate}",
                    True,
                    (255, 190, 160),
                )
                ventana.blit(
                    texto_rescate,
                    texto_rescate.get_rect(
                        center=(carta.centerx, carta.bottom - 24)
                    ),
                )

        instrucciones = fuente_pequena.render(
            "Flechas / A D para elegir   -   ENTER para confirmar personaje desbloqueado",
            True,
            (230, 230, 230)
        )
        ventana.blit(
            instrucciones,
            (ventana.get_width() // 2 - instrucciones.get_width() // 2, ventana.get_height() - 60)
        )

        pygame.display.update()

    return opciones[0]


def pantalla_configuracion_partida(ventana):
    global window

    niveles_disponibles = [
        indice
        for indice, datos in enumerate(const.NIVELES)
        if not datos.get("tienda") and indice <= nivel_maximo_desbloqueado
    ]
    if not niveles_disponibles:
        raise RuntimeError("No hay niveles jugables configurados.")

    nivel_seleccionado = (
        niveles_disponibles.index(indice_nivel)
        if indice_nivel in niveles_disponibles
        else 0
    )
    dificultad_seleccionada = next(
        (
            indice
            for indice, (_, multiplicador) in enumerate(DIFICULTADES)
            if multiplicador == dificultad_actual
        ),
        0,
    )
    musica_seleccionada = musica_activada
    previsualizaciones = {}
    esperando = True

    while esperando:
        reloj.tick(const.FPS)

        ancho_panel = min(700, ventana.get_width() - 40)
        alto_panel = min(600, ventana.get_height() - 40)
        panel = pygame.Rect(
            (ventana.get_width() - ancho_panel) // 2,
            (ventana.get_height() - alto_panel) // 2,
            ancho_panel,
            alto_panel,
        )
        ancho_dificultad = (panel.width - 80) // len(DIFICULTADES)
        botones_dificultad = [
            pygame.Rect(
                panel.x + 30 + indice * (ancho_dificultad + 10),
                panel.y + 105,
                ancho_dificultad,
                48,
            )
            for indice in range(len(DIFICULTADES))
        ]
        vista_mapa = pygame.Rect(
            panel.centerx - min(400, panel.width - 100) // 2,
            panel.y + 210,
            min(400, panel.width - 100),
            min(155, max(100, panel.height // 4)),
        )
        boton_anterior = pygame.Rect(vista_mapa.x - 42, vista_mapa.centery - 22, 34, 44)
        boton_siguiente = pygame.Rect(vista_mapa.right + 8, vista_mapa.centery - 22, 34, 44)
        boton_iniciar = pygame.Rect(
            panel.centerx - 110,
            panel.bottom - 78,
            220,
            48,
        )
        botones_musica = [
            pygame.Rect(
                panel.centerx - 100 + indice * 110,
                panel.bottom - 125,
                90,
                38,
            )
            for indice in range(2)
        ]

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit

            if evento.type == pygame.VIDEORESIZE:
                ventana = pygame.display.set_mode(
                    (evento.w, evento.h),
                    pygame.RESIZABLE,
                )
                window = ventana
                continue

            if evento.type == pygame.KEYDOWN:
                if evento.key in (pygame.K_LEFT, pygame.K_a):
                    nivel_seleccionado = (
                        nivel_seleccionado - 1
                    ) % len(niveles_disponibles)
                elif evento.key in (pygame.K_RIGHT, pygame.K_d):
                    nivel_seleccionado = (
                        nivel_seleccionado + 1
                    ) % len(niveles_disponibles)
                elif evento.key in (pygame.K_UP, pygame.K_w):
                    dificultad_seleccionada = (
                        dificultad_seleccionada - 1
                    ) % len(DIFICULTADES)
                elif evento.key in (pygame.K_DOWN, pygame.K_s):
                    dificultad_seleccionada = (
                        dificultad_seleccionada + 1
                    ) % len(DIFICULTADES)
                elif evento.key in (
                    pygame.K_RETURN,
                    pygame.K_SPACE,
                    pygame.K_KP_ENTER,
                ):
                    esperando = False
                elif evento.key == pygame.K_m:
                    musica_seleccionada = not musica_seleccionada

            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                for indice, boton in enumerate(botones_dificultad):
                    if boton.collidepoint(evento.pos):
                        dificultad_seleccionada = indice
                        break
                for indice, boton in enumerate(botones_musica):
                    if boton.collidepoint(evento.pos):
                        musica_seleccionada = indice == 0
                if boton_anterior.collidepoint(evento.pos):
                    nivel_seleccionado = (
                        nivel_seleccionado - 1
                    ) % len(niveles_disponibles)
                elif boton_siguiente.collidepoint(evento.pos):
                    nivel_seleccionado = (
                        nivel_seleccionado + 1
                    ) % len(niveles_disponibles)
                elif boton_iniciar.collidepoint(evento.pos):
                    esperando = False

        if not esperando:
            break

        ventana.fill(const.COLOR_FONDO)
        pygame.draw.rect(ventana, (25, 35, 60), panel, border_radius=18)
        pygame.draw.rect(
            ventana,
            (255, 220, 80),
            panel,
            width=3,
            border_radius=18,
        )

        titulo = fuente_titulo.render(
            "Configura tu partida",
            True,
            (255, 220, 80),
        )
        ventana.blit(
            titulo,
            (panel.centerx - titulo.get_width() // 2, panel.y + 20),
        )

        texto_dificultad = fuente_menu.render(
            "Dificultad",
            True,
            (240, 240, 240),
        )
        ventana.blit(
            texto_dificultad,
            (panel.centerx - texto_dificultad.get_width() // 2, panel.y + 72),
        )

        for indice, (nombre, _) in enumerate(DIFICULTADES):
            boton = botones_dificultad[indice]
            seleccionado = indice == dificultad_seleccionada
            pygame.draw.rect(
                ventana,
                (75, 90, 135) if seleccionado else (40, 50, 80),
                boton,
                border_radius=8,
            )
            pygame.draw.rect(
                ventana,
                (255, 220, 80) if seleccionado else (120, 120, 140),
                boton,
                width=2,
                border_radius=8,
            )
            texto = fuente_pequena.render(nombre, True, (245, 245, 245))
            ventana.blit(
                texto,
                (boton.centerx - texto.get_width() // 2,
                 boton.centery - texto.get_height() // 2),
            )

        texto_mapa = fuente_menu.render(
            "Selecciona un nivel",
            True,
            (240, 240, 240),
        )
        ventana.blit(
            texto_mapa,
            (panel.centerx - texto_mapa.get_width() // 2, panel.y + 165),
        )

        indice_nivel_vista = niveles_disponibles[nivel_seleccionado]
        ruta_mapa = const.NIVELES[indice_nivel_vista]["archivo"]
        if ruta_mapa not in previsualizaciones:
            mapa_previo = Mapa(archivo=ruta_mapa)
            previsualizaciones[ruta_mapa] = mapa_previo.surface.copy()

        imagen_mapa = previsualizaciones[ruta_mapa]
        escala_previa = min(
            vista_mapa.width / imagen_mapa.get_width(),
            vista_mapa.height / imagen_mapa.get_height(),
        )
        tamano_previo = (
            max(1, int(imagen_mapa.get_width() * escala_previa)),
            max(1, int(imagen_mapa.get_height() * escala_previa)),
        )
        imagen_escalada = pygame.transform.smoothscale(
            imagen_mapa,
            tamano_previo,
        )
        pygame.draw.rect(ventana, (10, 15, 30), vista_mapa, border_radius=8)
        ventana.blit(
            imagen_escalada,
            (
                vista_mapa.centerx - imagen_escalada.get_width() // 2,
                vista_mapa.centery - imagen_escalada.get_height() // 2,
            ),
        )
        pygame.draw.rect(
            ventana,
            (255, 220, 80),
            vista_mapa,
            width=2,
            border_radius=8,
        )

        for boton, simbolo in (
            (boton_anterior, "<"),
            (boton_siguiente, ">"),
        ):
            pygame.draw.rect(ventana, (55, 70, 105), boton, border_radius=6)
            pygame.draw.rect(
                ventana,
                (255, 220, 80),
                boton,
                width=2,
                border_radius=6,
            )
            texto = fuente_menu.render(simbolo, True, (255, 255, 255))
            ventana.blit(
                texto,
                (boton.centerx - texto.get_width() // 2,
                 boton.centery - texto.get_height() // 2),
            )

        nombre_nivel = fuente_menu.render(
            const.NIVELES[indice_nivel_vista].get(
                "nombre",
                f"Nivel {indice_nivel_vista + 1}",
            ),
            True,
            (255, 220, 80),
        )
        ventana.blit(
            nombre_nivel,
            (panel.centerx - nombre_nivel.get_width() // 2, vista_mapa.bottom + 10),
        )

        texto_musica = fuente_pequena.render(
            "Música de fondo",
            True,
            (240, 240, 240),
        )
        ventana.blit(
            texto_musica,
            (
                panel.centerx - texto_musica.get_width() // 2,
                panel.bottom - 155,
            ),
        )
        for indice, etiqueta in enumerate(("Sí", "No")):
            boton = botones_musica[indice]
            seleccionado = musica_seleccionada == (indice == 0)
            pygame.draw.rect(
                ventana,
                (75, 90, 135) if seleccionado else (40, 50, 80),
                boton,
                border_radius=8,
            )
            pygame.draw.rect(
                ventana,
                (255, 220, 80) if seleccionado else (120, 120, 140),
                boton,
                width=2,
                border_radius=8,
            )
            texto = fuente_pequena.render(etiqueta, True, (245, 245, 245))
            ventana.blit(
                texto,
                (
                    boton.centerx - texto.get_width() // 2,
                    boton.centery - texto.get_height() // 2,
                ),
            )

        pygame.draw.rect(
            ventana,
            (70, 120, 75),
            boton_iniciar,
            border_radius=9,
        )
        pygame.draw.rect(
            ventana,
            (190, 230, 170),
            boton_iniciar,
            width=2,
            border_radius=9,
        )
        texto_iniciar = fuente_menu.render("Iniciar", True, (255, 255, 255))
        ventana.blit(
            texto_iniciar,
            (boton_iniciar.centerx - texto_iniciar.get_width() // 2,
             boton_iniciar.centery - texto_iniciar.get_height() // 2),
        )

        instrucciones = fuente_pequena.render(
            "Flechas: nivel / dificultad   -   ENTER: iniciar",
            True,
            (220, 220, 230),
        )
        ventana.blit(
            instrucciones,
            (
                panel.centerx - instrucciones.get_width() // 2,
                panel.bottom - 25,
            ),
        )
        pygame.display.update()

    return (
        niveles_disponibles[nivel_seleccionado],
        DIFICULTADES[dificultad_seleccionada][1],
        musica_seleccionada,
    )


def leer_partida_guardada():
    if (
        not os.path.exists(ARCHIVO_GUARDADO)
        and os.path.exists(ARCHIVO_GUARDADO_ANTERIOR)
    ):
        try:
            os.makedirs(CARPETA_GUARDADO, exist_ok=True)
            os.replace(ARCHIVO_GUARDADO_ANTERIOR, ARCHIVO_GUARDADO)
        except OSError as error:
            return None, f"No se pudo mover el guardado a la carpeta Guard: {error}"

    if not os.path.exists(ARCHIVO_GUARDADO):
        return None, None

    try:
        with open(ARCHIVO_GUARDADO, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        return None, f"No se pudo leer la partida guardada: {error}"

    if not isinstance(datos, dict) or datos.get("version") != 1:
        return None, "El archivo de guardado no tiene un formato compatible."

    try:
        if datos["tipo_personaje"] not in const.ORDEN_PERSONAJES:
            raise ValueError("El personaje guardado no es válido.")
        if "personajes_desbloqueados" in datos:
            personajes_guardados = datos["personajes_desbloqueados"]
        else:
            personajes_guardados = ["caballero", datos["tipo_personaje"]]
        if (
            not isinstance(personajes_guardados, list)
            or any(
                not isinstance(tipo, str)
                or tipo not in const.ORDEN_PERSONAJES
                for tipo in personajes_guardados
            )
        ):
            raise ValueError("Los personajes desbloqueados no son válidos.")
        datos["personajes_desbloqueados"] = list(
            dict.fromkeys(["caballero", *personajes_guardados])
        )
        if not 0 <= datos["indice_nivel"] < len(const.NIVELES):
            raise ValueError("El nivel guardado no es válido.")
        if not 0 <= datos["nivel_inicio"] < len(const.NIVELES):
            raise ValueError("El nivel de inicio guardado no es válido.")
        niveles_jugables = [
            indice
            for indice, nivel in enumerate(const.NIVELES)
            if not nivel.get("tienda")
        ]
        nivel_maximo_guardado = datos.get(
            "nivel_maximo_desbloqueado",
            max(
                (
                    indice
                    for indice in niveles_jugables
                    if indice <= datos["indice_nivel"]
                ),
                default=niveles_jugables[0],
            ),
        )
        if (
            not isinstance(nivel_maximo_guardado, int)
            or isinstance(nivel_maximo_guardado, bool)
            or nivel_maximo_guardado not in niveles_jugables
        ):
            raise ValueError("El progreso de niveles guardado no es válido.")
        nivel_anterior = datos.get("nivel_antes_taberna")
        if nivel_anterior is not None and not (
            isinstance(nivel_anterior, int)
            and 0 <= nivel_anterior < len(const.NIVELES)
        ):
            raise ValueError("El nivel anterior guardado no es válido.")
        if datos["dificultad"] not in tuple(
            multiplicador for _, multiplicador in DIFICULTADES
        ):
            raise ValueError("La dificultad guardada no es válida.")
        if not isinstance(datos["jugador"], dict):
            raise ValueError("Los datos del personaje están dañados.")
        if not isinstance(datos["musica_activada"], bool):
            raise ValueError("La opción de música guardada no es válida.")
        campos_jugador = (
            "ataque",
            "velocidad",
            "vida",
            "vida_maxima",
            "oro",
            "plata",
            "diamantes",
            "inmune",
            "niveles_mejora",
            "pociones",
            "nivel_experiencia",
            "experiencia",
            "experiencia_requerida",
            "velocidad_pocion_restante",
            "dano_pocion_restante",
        )
        if any(campo not in datos["jugador"] for campo in campos_jugador):
            raise ValueError("Faltan datos del personaje guardado.")
        if not isinstance(datos["jugador"]["niveles_mejora"], dict):
            raise ValueError("Las mejoras guardadas están dañadas.")
        if not isinstance(datos["jugador"]["pociones"], dict):
            raise ValueError("Las pociones guardadas están dañadas.")
        datos_jugador = datos["jugador"]
        if not isinstance(datos_jugador["inmune"], bool):
            raise ValueError("El estado de inmunidad guardado no es válido.")
        if set(datos_jugador["niveles_mejora"]) != {
            "dano",
            "velocidad",
            "vida",
        }:
            raise ValueError("Las mejoras guardadas están incompletas.")
        if set(datos_jugador["pociones"]) != {
            "roja",
            "azul",
            "verde",
            "amarilla",
        }:
            raise ValueError("Las pociones guardadas están incompletas.")
        campos_numericos = (
            "ataque",
            "velocidad",
            "vida",
            "vida_maxima",
            "oro",
            "plata",
            "diamantes",
            "nivel_experiencia",
            "experiencia",
            "experiencia_requerida",
            "velocidad_pocion_restante",
            "dano_pocion_restante",
        )
        if any(
            not isinstance(datos_jugador[campo], int)
            or isinstance(datos_jugador[campo], bool)
            for campo in campos_numericos
        ):
            raise ValueError("Las cantidades guardadas deben ser números enteros.")
        if any(
            not isinstance(valor, int) or isinstance(valor, bool)
            for valor in (
                *datos_jugador["niveles_mejora"].values(),
                *datos_jugador["pociones"].values(),
            )
        ):
            raise ValueError("El inventario guardado no es válido.")
    except (KeyError, TypeError, ValueError) as error:
        return None, f"El archivo de guardado está incompleto: {error}"

    return datos, None


def pantalla_decision_guardado(
    ventana,
    error_guardado=None,
    datos_guardados=None,
):
    global window

    while True:
        reloj.tick(const.FPS)
        ancho = min(620, ventana.get_width() - 32)
        alto = min(300, ventana.get_height() - 32)
        panel = pygame.Rect(
            (ventana.get_width() - ancho) // 2,
            (ventana.get_height() - alto) // 2,
            ancho,
            alto,
        )
        boton_continuar = pygame.Rect(
            panel.x + 24,
            panel.bottom - 82,
            (panel.width - 60) // 2,
            52,
        )
        boton_nueva = pygame.Rect(
            boton_continuar.right + 12,
            boton_continuar.y,
            boton_continuar.width,
            52,
        )

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if evento.type == pygame.VIDEORESIZE:
                ventana = pygame.display.set_mode(
                    (evento.w, evento.h),
                    pygame.RESIZABLE,
                )
                window = ventana
                continue
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_c and error_guardado is None:
                    return True
                if evento.key in (pygame.K_n, pygame.K_ESCAPE):
                    return False
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if (
                    error_guardado is None
                    and boton_continuar.collidepoint(evento.pos)
                ):
                    return True
                if boton_nueva.collidepoint(evento.pos):
                    return False

        ventana.fill(const.COLOR_FONDO)
        pygame.draw.rect(ventana, (25, 35, 60), panel, border_radius=16)
        pygame.draw.rect(
            ventana,
            (255, 220, 80),
            panel,
            width=3,
            border_radius=16,
        )
        titulo = fuente_titulo.render(
            "Partida guardada",
            True,
            (255, 220, 80),
        )
        ventana.blit(
            titulo,
            (panel.centerx - titulo.get_width() // 2, panel.y + 24),
        )
        nivel_guardado = None
        if datos_guardados is not None:
            nivel_guardado = datos_guardados["indice_nivel"]
        nombre_nivel = (
            const.NIVELES[nivel_guardado].get(
                "nombre",
                f"Nivel {nivel_guardado + 1}",
            )
            if nivel_guardado is not None
            else None
        )
        descripcion = fuente_pequena.render(
            error_guardado
            or (
                f"¿Quieres continuar en {nombre_nivel}?"
                if nombre_nivel
                else "¿Quieres continuar donde guardaste?"
            ),
            True,
            (240, 240, 245) if error_guardado is None else (255, 150, 130),
        )
        ventana.blit(
            descripcion,
            (
                panel.centerx - descripcion.get_width() // 2,
                panel.y + 105,
            ),
        )

        for boton, texto, color, habilitado in (
            (
                boton_continuar,
                "Continuar",
                (65, 115, 75),
                error_guardado is None,
            ),
            (boton_nueva, "Nueva partida", (65, 75, 110), True),
        ):
            pygame.draw.rect(
                ventana,
                color if habilitado else (65, 65, 70),
                boton,
                border_radius=8,
            )
            pygame.draw.rect(
                ventana,
                (255, 220, 80),
                boton,
                width=2,
                border_radius=8,
            )
            texto_boton = fuente_pequena.render(
                texto,
                True,
                (255, 255, 255),
            )
            ventana.blit(
                texto_boton,
                (
                    boton.centerx - texto_boton.get_width() // 2,
                    boton.centery - texto_boton.get_height() // 2,
                ),
            )
        pygame.display.update()


pantalla_historia_principal(window)
partida_guardada_inicio = None
personajes_desbloqueados = {"caballero"}
tipo_personaje_actual = pantalla_seleccion_personaje(window)
nivel_inicio, dificultad_actual, musica_activada = (
    pantalla_configuracion_partida(window)
)
indice_nivel = nivel_inicio

actualizar_musica_nivel(indice_nivel)


def crear_capsula_rescate(mapa, jugador, enemigos, personaje):
    tamano_tile = mapa.tamano_tile()
    objetivo = mapa.posicion_en_tile(
        max(1, mapa.map_width - 7),
        mapa.map_height // 2,
    )
    posiciones = [
        mapa.posicion_en_tile(columna, fila)
        for fila in range(1, mapa.map_height - 1)
        for columna in range(1, mapa.map_width - 1)
    ]
    posiciones.sort(
        key=lambda posicion: math.dist(posicion, objetivo)
    )

    capsula = CapsulaRescate(
        personaje,
        objetivo[0],
        objetivo[1],
        tamano_tile,
    )
    for x, y in posiciones:
        capsula.colocar_en(x, y)
        if mapa.colisiona(capsula.colision):
            continue
        if capsula.colision.colliderect(jugador.obtener_hitbox()):
            continue
        if math.dist((x, y), jugador.rect.center) < tamano_tile * 5:
            continue
        if any(
            capsula.colision.colliderect(enemigo.rect)
            for enemigo in enemigos
        ):
            continue
        return capsula

    raise RuntimeError(
        f"No se encontro espacio libre para la capsula de {personaje}."
    )


def cargar_nivel(indice, ventana, jugador=None, tipo_personaje="caballero"):
    global VENDEDOR_POS, MISIONES_POS
    global COFRE_ACTUAL, MONEDAS_TIRADAS, OBJETOS_ROMPIBLES
    global PUERTA_ACTUAL, llave_obtenida, llave_generada
    global CAPSULA_ACTUAL, rescate_activo, personaje_rescatado
    global mensaje_jefe_final_activo
    global tienda_abierta, misiones_abiertas

    datos = const.NIVELES[indice]
    tipo_patrulla = 1 if indice == 2 else 0
    mapa = Mapa(escala=1, archivo=datos["archivo"])
    mapa.ajustar_a_ventana(ventana)
    VENDEDOR_POS = None
    MISIONES_POS = None
    tienda_abierta = False
    misiones_abiertas = False
    COFRE_ACTUAL = None
    MONEDAS_TIRADAS = []
    OBJETOS_ROMPIBLES = []
    llave_obtenida = False
    llave_generada = False
    PUERTA_ACTUAL = None
    CAPSULA_ACTUAL = None
    rescate_activo = False
    mensaje_jefe_final_activo = False
    personaje_rescatado = None
    if not datos.get("tienda"):
        tamano_tile = mapa.tamano_tile()
        PUERTA_ACTUAL = PuertaNivel(
            mapa.surface.get_width() - tamano_tile // 2,
            mapa.surface.get_height() // 2,
            tamano_tile,
        )

    inicio_x, inicio_y = mapa.posicion_segura(
        datos["inicio"][0],
        datos["inicio"][1]
    )

    if jugador is None:
        jugador = Player(
            x=inicio_x,
            y=inicio_y,
            tipo=tipo_personaje
        )
    else:
        jugador.reaparecer(
            inicio_x,
            inicio_y
        )

    if (
        indice != 2
        and not datos.get("jefe")
        and not datos.get("tienda")
        and mapa.puntos_cofres
    ):
        tipo_cofre = random.choice(("madera", "plata", "oro"))
        puntos = list(mapa.puntos_cofres)
        random.shuffle(puntos)
        posiciones_validas = []
        centros_tiles = [
            mapa.posicion_en_tile(columna, fila)
            for fila in range(mapa.map_height)
            for columna in range(mapa.map_width)
        ]

        for x, y in puntos:
            objetivo = (x * mapa.escala, y * mapa.escala)
            candidatos = sorted(
                centros_tiles,
                key=lambda centro: (
                    (centro[0] - objetivo[0]) ** 2
                    + (centro[1] - objetivo[1]) ** 2
                ),
            )
            for centro in candidatos:
                cofre = Cofre(
                    tipo_cofre,
                    centro[0],
                    centro[1],
                    mapa.escala,
                )
                if not mapa.colisiona(cofre.rect):
                    posiciones_validas.append(centro)
                    break

        if posiciones_validas:
            posicion = random.choice(posiciones_validas)
            COFRE_ACTUAL = Cofre(
                tipo_cofre,
                posicion[0],
                posicion[1],
                mapa.escala,
            )

        if COFRE_ACTUAL is None:
            raise RuntimeError(
                f"Los puntos de MapaPuntosCofres.tmx no tienen espacio libre "
                f"para el cofre del nivel {indice + 1}."
            )

    if (
        indice != 2
        and not datos.get("jefe")
        and not datos.get("tienda")
    ):
        centros_tiles = [
            mapa.posicion_en_tile(columna, fila)
            for fila in range(mapa.map_height)
            for columna in range(mapa.map_width)
        ]
        rectangulos_objetos = []
        puntos_objetos = [
            ("caja", x, y)
            for x, y in mapa.puntos_objetos["cajas"]
        ] + [
            ("barril", x, y)
            for x, y in mapa.puntos_objetos["barriles"]
        ]
        random.shuffle(puntos_objetos)

        for tipo_objeto, x, y in puntos_objetos:
            objetivo = (x * mapa.escala, y * mapa.escala)
            candidatos = sorted(
                centros_tiles,
                key=lambda centro: (
                    (centro[0] - objetivo[0]) ** 2
                    + (centro[1] - objetivo[1]) ** 2
                ),
            )
            for centro in candidatos:
                objeto = ObjetoRompible(
                    tipo_objeto,
                    centro[0],
                    centro[1],
                    mapa.escala,
                )
                if mapa.colisiona(objeto.colision):
                    continue
                if any(
                    objeto.colision.colliderect(rect)
                    for rect in rectangulos_objetos
                ):
                    continue
                if (
                    COFRE_ACTUAL is not None
                    and objeto.colision.colliderect(COFRE_ACTUAL.rect)
                ):
                    continue
                if math.dist(centro, (inicio_x, inicio_y)) < 48 * mapa.escala:
                    continue

                OBJETOS_ROMPIBLES.append(objeto)
                rectangulos_objetos.append(objeto.colision.copy())
                mapa.solidos.append(objeto.colision.copy())
                break

    if datos.get("tienda"):
        VENDEDOR_POS = mapa.posicion_segura(
            mapa.map_width - 6,
            mapa.map_height // 2,
        )
        MISIONES_POS = mapa.posicion_segura(
            18,
            11,
        )
        enemigos_nivel = []
    elif datos.get("jefe"):
        if datos["jefe"] == "golem":
            rutas_patrulla = [
                [
                    (round(x * mapa.escala), round(y * mapa.escala))
                    for x, y in ruta
                ]
                for ruta in mapa.rutas_enemigos.values()
                if ruta
            ]
            enemigos_nivel = crear_jefe(mapa, jugador, rutas_patrulla)
        elif datos["jefe"] in ("slime", "hielo"):
            rutas_patrulla = None
            if tipo_patrulla:
                rutas_patrulla = [
                    [
                        (round(x * mapa.escala), round(y * mapa.escala))
                        for x, y in ruta
                    ]
                    for ruta in mapa.rutas_enemigos.values()
                    if ruta
                ]

            enemigos_nivel = crear_slimes(
                mapa,
                jugador,
                cantidad=datos["cantidad_slimes"],
                tipo_fijo=datos["jefe"],
                se_divide=False,
                vida_maxima=datos.get("vida"),
                tipo_patrulla=tipo_patrulla,
                rutas_patrulla=rutas_patrulla,
            )
        else:
            raise ValueError(f"Jefe de nivel no reconocido: {datos['jefe']}")
    else:
        if indice in (0, 1):
            rutas_patrulla = [
                [
                    (round(x * mapa.escala), round(y * mapa.escala))
                    for x, y in ruta
                ]
                for ruta in mapa.rutas_estorbos.values()
                if ruta
            ]
            enemigos_nivel = crear_slimes(
                mapa,
                jugador,
                datos["cantidad_slimes"],
                tipo_patrulla=2,
                rutas_patrulla=rutas_patrulla,
                cantidad_detectores=2,
            )
        else:
            enemigos_nivel = crear_slimes(
                mapa,
                jugador,
                datos["cantidad_slimes"],
                tipo_patrulla=tipo_patrulla,
            )

    aplicar_dificultad_enemigos(enemigos_nivel)
    if datos.get("rescate"):
        CAPSULA_ACTUAL = crear_capsula_rescate(
            mapa,
            jugador,
            enemigos_nivel,
            datos["rescate"],
        )
        mapa.solidos.append(CAPSULA_ACTUAL.colision)
    return mapa, jugador, enemigos_nivel


def aplicar_dificultad_enemigos(enemigos):
    for enemigo in enemigos:
        enemigo.vida_maxima = max(
            1,
            math.ceil(enemigo.vida_maxima * dificultad_actual),
        )
        enemigo.vida = enemigo.vida_maxima
        enemigo.dano = max(1, math.ceil(enemigo.dano * dificultad_actual))


mapa1, player1, slimes = cargar_nivel(
    indice_nivel,
    window,
    tipo_personaje=tipo_personaje_actual
)
proyectiles = []
enemigos_derrotados = 0
puntuacion = 0
tiempo_partida_ms = 0


def reiniciar_partida():
    global indice_nivel, juego_ganado, juego_perdido, en_pausa
    global nivel_antes_taberna
    global mapa1, player1, slimes, proyectiles
    global tiempo_muerte, tiempo_ultimo_dano
    global enemigos_derrotados, puntuacion, tiempo_partida_ms

    indice_nivel = indice_nivel if juego_perdido else nivel_inicio
    nivel_antes_taberna = None
    juego_ganado = False
    juego_perdido = False
    en_pausa = False
    tiempo_muerte = None
    tiempo_ultimo_dano = 0
    enemigos_derrotados = 0
    puntuacion = 0
    tiempo_partida_ms = 0
    proyectiles = []

    mapa1, player1, slimes = cargar_nivel(
        indice_nivel,
        window,
        player1,
        tipo_personaje=tipo_personaje_actual
    )
    actualizar_musica_nivel(indice_nivel)


def iniciar_siguiente_nivel():
    global indice_nivel, nivel_maximo_desbloqueado
    global juego_ganado, en_pausa, mapa1, player1, slimes, proyectiles
    global tiempo_muerte, tiempo_ultimo_dano
    global enemigos_derrotados, puntuacion, tiempo_partida_ms
    global error_guardado_victoria

    siguientes_niveles = [
        indice
        for indice, datos in enumerate(const.NIVELES)
        if indice > indice_nivel and not datos.get("tienda")
    ]
    if not siguientes_niveles:
        return

    indice_nivel = siguientes_niveles[0]
    nivel_maximo_desbloqueado = max(
        nivel_maximo_desbloqueado,
        indice_nivel,
    )
    mapa1, player1, slimes = cargar_nivel(
        indice_nivel,
        window,
        player1,
        tipo_personaje=tipo_personaje_actual,
    )
    proyectiles = []
    enemigos_derrotados = 0
    puntuacion = 0
    tiempo_partida_ms = 0
    tiempo_muerte = None
    tiempo_ultimo_dano = 0
    juego_ganado = False
    en_pausa = False
    actualizar_musica_nivel(indice_nivel)
    error_guardado_victoria = guardar_progreso_actual() or ""


def copiar_progreso_jugador(origen, destino):
    destino.ataque = origen.ataque
    destino.velocidad = origen.velocidad
    destino.vida_maxima = origen.vida_maxima
    destino.vida = min(origen.vida, destino.vida_maxima)
    destino.oro = origen.oro
    destino.plata = origen.plata
    destino.diamantes = origen.diamantes
    destino.inmune = origen.inmune
    destino.niveles_mejora = origen.niveles_mejora.copy()
    destino.pociones = origen.pociones.copy()
    destino.nivel_experiencia = origen.nivel_experiencia
    destino.experiencia = origen.experiencia
    destino.experiencia_requerida = origen.experiencia_requerida
    destino.velocidad_pocion_hasta = origen.velocidad_pocion_hasta
    destino.dano_pocion_hasta = origen.dano_pocion_hasta


def restaurar_progreso_guardado(jugador, datos):
    jugador.ataque = datos["ataque"]
    jugador.velocidad = datos["velocidad"]
    jugador.vida_maxima = datos["vida_maxima"]
    jugador.vida = max(1, min(datos["vida"], jugador.vida_maxima))
    jugador.oro = datos["oro"]
    jugador.plata = datos["plata"]
    jugador.diamantes = datos["diamantes"]
    jugador.inmune = datos["inmune"]
    jugador.niveles_mejora = datos["niveles_mejora"].copy()
    jugador.pociones = datos["pociones"].copy()
    jugador.nivel_experiencia = datos["nivel_experiencia"]
    jugador.experiencia = datos["experiencia"]
    jugador.experiencia_requerida = datos["experiencia_requerida"]
    ahora = pygame.time.get_ticks()
    jugador.velocidad_pocion_hasta = (
        ahora + datos["velocidad_pocion_restante"]
    )
    jugador.dano_pocion_hasta = ahora + datos["dano_pocion_restante"]


if partida_guardada_inicio is not None:
    restaurar_progreso_guardado(
        player1,
        partida_guardada_inicio["jugador"],
    )


def guardar_progreso_actual():
    ahora = pygame.time.get_ticks()
    datos = {
        "version": 1,
        "tipo_personaje": player1.tipo,
        "indice_nivel": indice_nivel,
        "nivel_maximo_desbloqueado": nivel_maximo_desbloqueado,
        "nivel_inicio": nivel_inicio,
        "nivel_antes_taberna": nivel_antes_taberna,
        "personajes_desbloqueados": sorted(personajes_desbloqueados),
        "dificultad": dificultad_actual,
        "musica_activada": musica_activada,
        "jugador": {
            "ataque": player1.ataque,
            "velocidad": player1.velocidad,
            "vida": player1.vida,
            "vida_maxima": player1.vida_maxima,
            "oro": player1.oro,
            "plata": player1.plata,
            "diamantes": player1.diamantes,
            "inmune": player1.inmune,
            "niveles_mejora": player1.niveles_mejora,
            "pociones": player1.pociones,
            "nivel_experiencia": player1.nivel_experiencia,
            "experiencia": player1.experiencia,
            "experiencia_requerida": player1.experiencia_requerida,
            "velocidad_pocion_restante": max(
                0,
                player1.velocidad_pocion_hasta - ahora,
            ),
            "dano_pocion_restante": max(
                0,
                player1.dano_pocion_hasta - ahora,
            ),
        },
    }
    archivo_temporal = ARCHIVO_GUARDADO + ".tmp"
    try:
        os.makedirs(CARPETA_GUARDADO, exist_ok=True)
        with open(archivo_temporal, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=2)
        os.replace(archivo_temporal, ARCHIVO_GUARDADO)
    except (OSError, TypeError, ValueError) as error:
        return f"No se pudo guardar la partida: {error}"
    return None


def descartar_partida_guardada():
    for ruta in (
        ARCHIVO_GUARDADO,
        ARCHIVO_GUARDADO + ".tmp",
        ARCHIVO_GUARDADO_ANTERIOR,
    ):
        try:
            if os.path.exists(ruta):
                os.remove(ruta)
        except OSError as error:
            return f"No se pudo borrar el progreso guardado: {error}"
    return None


def botones_confirmacion_salida():
    panel = pygame.Rect(
        window.get_width() // 2 - min(360, window.get_width() - 32) // 2,
        window.get_height() // 2 - 125,
        min(360, window.get_width() - 32),
        250,
    )
    ancho_boton = (panel.width - 48) // 2
    boton_guardar = pygame.Rect(
        panel.x + 16,
        panel.bottom - 72,
        ancho_boton,
        48,
    )
    boton_no_guardar = pygame.Rect(
        boton_guardar.right + 16,
        boton_guardar.y,
        ancho_boton,
        48,
    )
    return panel, boton_guardar, boton_no_guardar


def dibujar_confirmacion_salida():
    oscuro = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    oscuro.fill((0, 0, 0, 200))
    window.blit(oscuro, (0, 0))
    panel, boton_guardar, boton_no_guardar = botones_confirmacion_salida()
    pygame.draw.rect(window, (25, 35, 60), panel, border_radius=16)
    pygame.draw.rect(
        window,
        (255, 220, 80),
        panel,
        width=3,
        border_radius=16,
    )

    titulo = fuente_menu.render("¿Guardar antes de salir?", True, (255, 220, 80))
    window.blit(
        titulo,
        (panel.centerx - titulo.get_width() // 2, panel.y + 38),
    )
    descripcion = fuente_pequena.render(
        "Elige si quieres conservar tu progreso.",
        True,
        (240, 240, 245),
    )
    window.blit(
        descripcion,
        (panel.centerx - descripcion.get_width() // 2, panel.y + 95),
    )
    if error_salida:
        texto_error = fuente_pequena.render(
            error_salida,
            True,
            (255, 150, 130),
        )
        window.blit(
            texto_error,
            (panel.centerx - texto_error.get_width() // 2, panel.y + 135),
        )

    for boton, texto, color in (
        (boton_guardar, "Guardar y salir", (65, 115, 75)),
        (boton_no_guardar, "No guardar", (105, 55, 55)),
    ):
        pygame.draw.rect(window, color, boton, border_radius=8)
        pygame.draw.rect(
            window,
            (255, 220, 80),
            boton,
            width=2,
            border_radius=8,
        )
        etiqueta = fuente_pequena.render(texto, True, (255, 255, 255))
        window.blit(
            etiqueta,
            (
                boton.centerx - etiqueta.get_width() // 2,
                boton.centery - etiqueta.get_height() // 2,
            ),
        )


def cambiar_personaje():
    global tipo_personaje_actual, en_pausa
    global mapa1, player1, slimes, proyectiles
    global tiempo_muerte, tiempo_ultimo_dano

    tipo_personaje_actual = pantalla_seleccion_personaje(window)
    progreso_anterior = player1
    mapa1, player1, slimes = cargar_nivel(
        indice_nivel,
        window,
        tipo_personaje=tipo_personaje_actual
    )
    copiar_progreso_jugador(progreso_anterior, player1)
    proyectiles = []
    tiempo_muerte = None
    tiempo_ultimo_dano = 0
    en_pausa = False


def volver_a_configuracion():
    global nivel_inicio, dificultad_actual, musica_activada, indice_nivel
    global nivel_antes_taberna
    global juego_ganado, juego_perdido, en_pausa
    global mapa1, player1, slimes, proyectiles
    global tiempo_muerte, tiempo_ultimo_dano
    global enemigos_derrotados, puntuacion, tiempo_partida_ms

    nivel_inicio, dificultad_actual, musica_activada = (
        pantalla_configuracion_partida(window)
    )
    indice_nivel = nivel_inicio
    nivel_antes_taberna = None
    mapa1, player1, slimes = cargar_nivel(
        indice_nivel,
        window,
        player1,
    )
    proyectiles = []
    tiempo_muerte = None
    tiempo_ultimo_dano = 0
    juego_ganado = False
    juego_perdido = False
    en_pausa = False
    enemigos_derrotados = 0
    puntuacion = 0
    tiempo_partida_ms = 0
    actualizar_musica_nivel(indice_nivel)


def cambiar_nivel_taberna():
    global nivel_antes_taberna, indice_nivel
    global mapa1, player1, slimes, proyectiles
    global en_pausa, tienda_abierta, misiones_abiertas
    global tiempo_muerte, tiempo_ultimo_dano

    nivel_taberna = next(
        (
            indice
            for indice, datos in enumerate(const.NIVELES)
            if datos.get("tienda")
        ),
        None,
    )
    if nivel_taberna is None:
        raise RuntimeError("No hay un nivel de taberna configurado.")

    if indice_nivel == nivel_taberna:
        if nivel_antes_taberna is not None:
            nivel_destino = nivel_antes_taberna
        elif not const.NIVELES[nivel_inicio].get("tienda"):
            nivel_destino = nivel_inicio
        else:
            nivel_destino = next(
                indice
                for indice, datos in enumerate(const.NIVELES)
                if not datos.get("tienda")
            )
    else:
        nivel_antes_taberna = indice_nivel
        nivel_destino = nivel_taberna

    indice_nivel = nivel_destino
    mapa1, player1, slimes = cargar_nivel(
        indice_nivel,
        window,
        player1,
    )
    proyectiles = []
    tiempo_muerte = None
    tiempo_ultimo_dano = 0
    tienda_abierta = False
    misiones_abiertas = False
    en_pausa = False
    actualizar_musica_nivel(indice_nivel)


def dibujar_menu(titulo, lineas):
    oscuro = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    oscuro.fill((0, 0, 0, 160))
    window.blit(oscuro, (0, 0))

    texto_titulo = fuente_titulo.render(
        titulo,
        True,
        (255, 220, 80)
    )
    window.blit(
        texto_titulo,
        (
            window.get_width() // 2 - texto_titulo.get_width() // 2,
            window.get_height() // 2 - 80
        )
    )

    for indice, linea in enumerate(lineas):
        texto = fuente_menu.render(
            linea,
            True,
            (240, 240, 240)
        )
        window.blit(
            texto,
            (
                window.get_width() // 2 - texto.get_width() // 2,
                window.get_height() // 2 + indice * 36
            )
        )


def formatear_tiempo(milisegundos):
    segundos = milisegundos // 1000
    minutos, segundos = divmod(segundos, 60)
    return f"{minutos:02}:{segundos:02}"


def botones_resultado():
    ancho = min(560, window.get_width() - 32)
    alto = min(440, window.get_height() - 32) if juego_ganado else min(
        350,
        window.get_height() - 32,
    )
    panel = pygame.Rect(
        (window.get_width() - ancho) // 2,
        (window.get_height() - alto) // 2,
        ancho,
        alto,
    )
    if not juego_ganado:
        return panel, None, None

    ancho_boton = (panel.width - 72) // 2
    boton_siguiente = pygame.Rect(
        panel.x + 24,
        panel.bottom - 82,
        ancho_boton,
        48,
    )
    boton_mapa = pygame.Rect(
        boton_siguiente.right + 24,
        boton_siguiente.y,
        ancho_boton,
        48,
    )
    return panel, boton_siguiente, boton_mapa


def dibujar_resultados():
    oscuro = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    oscuro.fill((0, 0, 0, 190))
    window.blit(oscuro, (0, 0))

    panel, boton_siguiente, boton_mapa = botones_resultado()
    color_resultado = (255, 220, 80) if juego_ganado else (255, 110, 110)
    pygame.draw.rect(window, (24, 32, 54), panel, border_radius=18)
    pygame.draw.rect(
        window,
        color_resultado,
        panel,
        width=3,
        border_radius=18,
    )

    titulo = "VICTORIA" if juego_ganado else "FIN DE LA PARTIDA"
    texto_titulo = fuente_titulo.render(titulo, True, color_resultado)
    window.blit(
        texto_titulo,
        texto_titulo.get_rect(center=(panel.centerx, panel.y + 55)),
    )

    if juego_ganado:
        nombre_nivel = const.NIVELES[indice_nivel].get(
            "nombre",
            f"Nivel {indice_nivel + 1}",
        )
        texto_nivel = fuente_menu.render(
            f"Completaste {nombre_nivel}",
            True,
            (240, 240, 245),
        )
        window.blit(
            texto_nivel,
            texto_nivel.get_rect(center=(panel.centerx, panel.y + 100)),
        )
        texto_guardado = (
            "No se pudo guardar el progreso."
            if error_guardado_victoria
            else "Progreso guardado automaticamente."
        )
        color_guardado = (
            (255, 150, 130)
            if error_guardado_victoria
            else (150, 225, 160)
        )
        aviso_guardado = fuente_pequena.render(
            texto_guardado,
            True,
            color_guardado,
        )
        window.blit(
            aviso_guardado,
            aviso_guardado.get_rect(center=(panel.centerx, panel.y + 132)),
        )

    estadisticas = (
        ("Tiempo", formatear_tiempo(tiempo_partida_ms)),
        ("Enemigos derrotados", str(enemigos_derrotados)),
        ("Puntuacion", f"{puntuacion:,}".replace(",", " ")),
    )
    for indice, (etiqueta, valor) in enumerate(estadisticas):
        y = panel.y + (164 if juego_ganado else 120) + indice * (
            38 if juego_ganado else 42
        )
        texto_etiqueta = fuente_menu.render(
            etiqueta,
            True,
            (205, 215, 232),
        )
        texto_valor = fuente_menu.render(
            valor,
            True,
            (255, 255, 255),
        )
        window.blit(texto_etiqueta, (panel.x + 42, y))
        window.blit(
            texto_valor,
            texto_valor.get_rect(right=panel.right - 42, top=y),
        )

    if juego_ganado:
        siguiente_disponible = any(
            indice > indice_nivel and not datos.get("tienda")
            for indice, datos in enumerate(const.NIVELES)
        )
        for boton, texto, habilitado in (
            (
                boton_siguiente,
                "Siguiente nivel" if siguiente_disponible else "Fin de niveles",
                siguiente_disponible,
            ),
            (boton_mapa, "Salir al mapa", True),
        ):
            pygame.draw.rect(
                window,
                (65, 115, 75) if habilitado else (65, 65, 70),
                boton,
                border_radius=8,
            )
            pygame.draw.rect(
                window,
                (255, 220, 80),
                boton,
                width=2,
                border_radius=8,
            )
            etiqueta = fuente_pequena.render(texto, True, (255, 255, 255))
            window.blit(
                etiqueta,
                etiqueta.get_rect(center=boton.center),
            )
        instrucciones = fuente_pequena.render(
            "N: siguiente nivel    C: salir al mapa    R: repetir",
            True,
            (235, 235, 245),
        )
        window.blit(
            instrucciones,
            instrucciones.get_rect(center=(panel.centerx, panel.bottom - 18)),
        )
    else:
        instrucciones = fuente_pequena.render(
            "R: jugar de nuevo     C: nueva partida",
            True,
            (235, 235, 245),
        )
        window.blit(
            instrucciones,
            instrucciones.get_rect(center=(panel.centerx, panel.bottom - 28)),
        )


def comprar_item_tienda(indice):
    global mensaje_tienda, mensaje_tienda_hasta

    item = TIENDA_ITEMS[indice]
    clave = item["clave"]
    if item["tipo"] == "mejora":
        nivel_mejora = (
            int(player1.inmune)
            if clave == "inmune"
            else player1.niveles_mejora[clave]
        )
        if nivel_mejora >= item["maximo"]:
            mensaje_tienda = "Ya tienes el maximo de esta mejora."
            mensaje_tienda_hasta = pygame.time.get_ticks() + 2500
            return

    moneda = item["moneda"]
    if getattr(player1, moneda) < item["costo"]:
        mensaje_tienda = f"No tienes suficientes {moneda}."
        mensaje_tienda_hasta = pygame.time.get_ticks() + 2500
        return

    setattr(player1, moneda, getattr(player1, moneda) - item["costo"])
    if item["tipo"] == "pocion":
        player1.pociones[clave] += 1
        mensaje_tienda = f"Compraste {item['nombre']}."
    elif clave == "dano":
        player1.ataque += 5
        player1.niveles_mejora[clave] += 1
        mensaje_tienda = "Tu dano aumento."
    elif clave == "velocidad":
        player1.velocidad += 1
        player1.niveles_mejora[clave] += 1
        mensaje_tienda = "Tu velocidad aumento."
    elif clave == "inmune":
        player1.inmune = True
        mensaje_tienda = "Ahora eres inmune al dano."
    elif clave == "vida":
        player1.vida_maxima += 30
        player1.vida = min(player1.vida_maxima, player1.vida + 30)
        player1.niveles_mejora[clave] += 1
        mensaje_tienda = "Tu vida maxima aumento."

    mensaje_tienda_hasta = pygame.time.get_ticks() + 2500


def soltar_monedas(recompensas, x, suelo_y, escala, direccion=None):
    cantidad = len(recompensas)
    if not cantidad:
        return

    separacion = max(24, round(32 * escala))
    for indice, tipo in enumerate(recompensas):
        if direccion is None:
            direccion_moneda = -1 if indice % 2 == 0 else 1
            desplazamiento_x = (
                indice - (cantidad - 1) / 2
            ) * separacion
        else:
            direccion_moneda = direccion
            desplazamiento_x = (
                direccion
                * (indice - (cantidad - 1) / 2)
                * separacion
            )

        MONEDAS_TIRADAS.append(
            MonedaTirada(
                tipo,
                x,
                suelo_y,
                escala,
                desplazamiento_x=desplazamiento_x,
                direccion=direccion_moneda,
                limites=limites_monedas(),
            )
        )


def soltar_experiencia(x, suelo_y, escala):
    cantidad = random.randint(5, 50)
    MONEDAS_TIRADAS.append(
        MonedaTirada(
            "experiencia",
            x,
            suelo_y,
            escala,
            desplazamiento_x=random.uniform(-14, 14) * escala,
            limites=limites_monedas(),
            cantidad=cantidad,
        )
    )


def recoger_recompensas_pendientes():
    for moneda_tirada in MONEDAS_TIRADAS:
        if moneda_tirada.tipo == "experiencia":
            nivel_anterior = player1.nivel_experiencia
            player1.ganar_experiencia(moneda_tirada.cantidad)
            for _ in range(player1.nivel_experiencia - nivel_anterior):
                entregar_recompensa_mision()
        else:
            setattr(
                player1,
                moneda_tirada.tipo,
                getattr(player1, moneda_tirada.tipo) + moneda_tirada.cantidad,
            )
    MONEDAS_TIRADAS.clear()


def entregar_recompensa_mision():
    global mensaje_cofre, mensaje_cofre_hasta

    if random.choice(("monedas", "diamantes")) == "monedas":
        player1.oro += 50
        player1.plata += 40
        mensaje_cofre = "Mision completada: +50 oro y +40 plata."
    else:
        diamantes = random.randint(5, 10)
        player1.diamantes += diamantes
        mensaje_cofre = f"Mision completada: +{diamantes} diamantes."

    mensaje_cofre_hasta = pygame.time.get_ticks() + 3500


def limites_monedas():
    margen = mapa1.tamano_tile()
    ancho = max(1, mapa1.surface.get_width() - margen * 2)
    alto = max(1, mapa1.surface.get_height() - margen * 2)
    return pygame.Rect(margen, margen, ancho, alto)


def romper_objeto(objeto):
    if objeto not in OBJETOS_ROMPIBLES:
        return

    OBJETOS_ROMPIBLES.remove(objeto)
    if objeto.colision in mapa1.solidos:
        mapa1.solidos.remove(objeto.colision)

    recompensa = ("plata", "plata") if objeto.tipo == "caja" else ("oro",)
    soltar_monedas(
        recompensa,
        objeto.rect.centerx,
        objeto.rect.bottom,
        mapa1.escala,
    )


def entregar_recompensa_cofre(cofre):
    global COFRE_ACTUAL, mensaje_cofre, mensaje_cofre_hasta

    recompensas = []
    if cofre.tipo == "madera":
        recompensas.extend(("plata",) * 3)
        recompensas.append("oro")
    elif cofre.tipo == "plata":
        recompensas.extend(("plata",) * 4)
        recompensas.extend(("oro",) * 2)
        if random.random() < 0.10:
            recompensas.append("diamantes")
    else:
        recompensas.extend(("plata",) * 5)
        recompensas.extend(("oro",) * 3)
        if random.random() < 0.30:
            recompensas.append("diamantes")

    lado_salida = -1 if cofre.rect.centerx > mapa1.surface.get_width() / 2 else 1
    soltar_monedas(
        recompensas,
        cofre.rect.centerx + lado_salida * cofre.rect.width // 2,
        cofre.rect.bottom,
        cofre.escala,
        direccion=lado_salida,
    )
    mensaje_cofre = "Recoge las monedas que cayeron del cofre."

    mensaje_cofre_hasta = pygame.time.get_ticks() + 3500
    COFRE_ACTUAL = None


def recompensas_enemigo(enemigo, indice):
    datos_nivel = const.NIVELES[indice]

    if datos_nivel.get("jefe") == "golem":
        return ["oro"] * 3 + ["diamantes"] * 3

    if indice == 2 and getattr(enemigo, "es_grande", False):
        if random.random() < 0.66:
            return ["diamantes"] * 2
        return []

    if getattr(enemigo, "es_grande", True):
        return []

    recompensas = ["plata"]
    if random.random() < 0.20:
        recompensas.append("oro")
    if random.random() < 0.55:
        recompensas.append("diamantes")
    return recompensas


def entregar_recompensa_enemigo(enemigo):
    global mensaje_cofre, mensaje_cofre_hasta

    recompensas = recompensas_enemigo(enemigo, indice_nivel)
    if recompensas:
        soltar_monedas(
            recompensas,
            enemigo.rect.centerx,
            enemigo.rect.bottom,
            mapa1.escala,
        )
    soltar_experiencia(
        enemigo.rect.centerx,
        enemigo.rect.bottom,
        mapa1.escala,
    )
    mensaje_cofre = "El enemigo dejo botin y experiencia. Recogelos."
    mensaje_cofre_hasta = pygame.time.get_ticks() + 2500


def completar_nivel():
    global nivel_maximo_desbloqueado, juego_ganado
    global error_guardado_victoria

    if juego_ganado:
        return

    siguiente_nivel = next(
        (
            indice
            for indice, datos in enumerate(const.NIVELES)
            if indice > indice_nivel and not datos.get("tienda")
        ),
        None,
    )
    if siguiente_nivel is not None:
        nivel_maximo_desbloqueado = max(
            nivel_maximo_desbloqueado,
            siguiente_nivel,
        )

    recoger_recompensas_pendientes()
    juego_ganado = True
    error_guardado_victoria = guardar_progreso_actual() or ""
    pygame.mixer.music.stop()
    sonido_victoria.play()


def iniciar_dialogo_rescate():
    global rescate_activo, personaje_rescatado, personajes_desbloqueados

    if CAPSULA_ACTUAL is None or not CAPSULA_ACTUAL.rota:
        return

    if CAPSULA_ACTUAL.colision in mapa1.solidos:
        mapa1.solidos.remove(CAPSULA_ACTUAL.colision)
    personaje_rescatado = CAPSULA_ACTUAL.personaje
    personajes_desbloqueados.add(personaje_rescatado)
    rescate_activo = True


def dibujar_rescate():
    oscuro = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    oscuro.fill((0, 0, 0, 210))
    window.blit(oscuro, (0, 0))

    imagen_original = IMAGENES_RESCATADOS[personaje_rescatado]
    ancho_maximo = max(1, round(window.get_width() * 0.88))
    alto_maximo = max(1, round(window.get_height() * 0.78))
    escala = min(
        ancho_maximo / imagen_original.get_width(),
        alto_maximo / imagen_original.get_height(),
    )
    tamano = (
        max(1, round(imagen_original.get_width() * escala)),
        max(1, round(imagen_original.get_height() * escala)),
    )
    imagen = pygame.transform.smoothscale(imagen_original, tamano)
    imagen_rect = imagen.get_rect(
        center=(window.get_width() // 2, window.get_height() // 2 - 18)
    )
    window.blit(imagen, imagen_rect)

    instruccion = fuente_pequena.render(
        "Pulsa ENTER para continuar",
        True,
        (255, 255, 255),
    )
    window.blit(
        instruccion,
        instruccion.get_rect(
            center=(window.get_width() // 2, window.get_height() - 24)
        ),
    )


def dibujar_mensaje_jefe_final():
    oscuro = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    oscuro.fill((0, 0, 0, 210))
    window.blit(oscuro, (0, 0))

    ancho = min(900, window.get_width() - 32)
    alto = min(360, window.get_height() - 32)
    panel = pygame.Rect(
        (window.get_width() - ancho) // 2,
        (window.get_height() - alto) // 2,
        ancho,
        alto,
    )
    pygame.draw.rect(window, (28, 24, 35), panel, border_radius=18)
    pygame.draw.rect(
        window,
        (220, 80, 65),
        panel,
        width=4,
        border_radius=18,
    )

    tamano_fuente = max(28, min(58, window.get_width() // 19))
    fuente_mensaje = pygame.font.Font(None, tamano_fuente)
    lineas = (
        "Esto no ha acabado.",
        "Por ahora me retiraré;",
        "nos volveremos a ver.",
    )
    for indice, linea in enumerate(lineas):
        texto = fuente_mensaje.render(linea, True, (255, 235, 220))
        window.blit(
            texto,
            texto.get_rect(
                center=(
                    panel.centerx,
                    panel.y + 88 + indice * (tamano_fuente + 10),
                )
            ),
        )

    instruccion = fuente_pequena.render(
        "Pulsa ENTER para continuar",
        True,
        (235, 205, 170),
    )
    window.blit(
        instruccion,
        instruccion.get_rect(
            center=(panel.centerx, panel.bottom - 34)
        ),
    )


def dibujar_mision_taberna():
    oscuro = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    oscuro.fill((0, 0, 0, 185))
    window.blit(oscuro, (0, 0))

    ancho = min(900, window.get_width() - 32)
    alto = min(620, window.get_height() - 32)
    panel = pygame.Rect(
        (window.get_width() - ancho) // 2,
        (window.get_height() - alto) // 2,
        ancho,
        alto,
    )
    pygame.draw.rect(window, (25, 35, 60), panel, border_radius=16)
    pygame.draw.rect(
        window,
        (255, 220, 80),
        panel,
        width=3,
        border_radius=16,
    )

    titulo = fuente_titulo.render("Tablero de misiones", True, (255, 220, 80))
    window.blit(
        titulo,
        (panel.centerx - titulo.get_width() // 2, panel.y + 12),
    )

    tarjeta = pygame.Rect(
        panel.x + 24,
        panel.y + 100,
        panel.width - 48,
        min(250, panel.height - 150),
    )
    pygame.draw.rect(window, (38, 48, 75), tarjeta, border_radius=12)
    pygame.draw.rect(
        window,
        (100, 115, 145),
        tarjeta,
        width=2,
        border_radius=12,
    )

    icono_misiones = pygame.transform.smoothscale(
        IMAGEN_ICONO_MISIONES,
        (54, 54),
    )
    icono_experiencia = pygame.transform.smoothscale(
        IMAGEN_EXPERIENCIA,
        (32, 32),
    )
    window.blit(icono_misiones, (tarjeta.x + 20, tarjeta.y + 20))
    window.blit(
        icono_experiencia,
        (tarjeta.right - 54, tarjeta.y + 18),
    )

    fuente_titulo_mision = pygame.font.Font(
        None,
        min(36, max(24, window.get_width() // 25)),
    )
    titulo_mision = fuente_titulo_mision.render(
        "Mision activa: Cazador de enemigos",
        True,
        (255, 225, 130),
    )
    window.blit(
        titulo_mision,
        (tarjeta.x + 88, tarjeta.y + 22),
    )
    fuente_descripcion_mision = pygame.font.Font(
        None,
        min(24, max(18, window.get_width() // 40)),
    )
    descripcion = fuente_descripcion_mision.render(
        "Derrota enemigos y recoge la experiencia que dejan.",
        True,
        (240, 240, 245),
    )
    window.blit(
        descripcion,
        (tarjeta.x + 88, tarjeta.y + 66),
    )
    recompensa = fuente_descripcion_mision.render(
        "Recompensa al subir: 50 oro + 40 plata o 5-10 diamantes",
        True,
        (190, 225, 255),
    )
    window.blit(
        recompensa,
        (tarjeta.x + 24, tarjeta.y + 112),
    )

    barra = pygame.Rect(
        tarjeta.x + 24,
        tarjeta.y + 150,
        tarjeta.width - 48,
        26,
    )
    pygame.draw.rect(window, (60, 65, 78), barra, border_radius=12)
    progreso = min(
        1.0,
        player1.experiencia / player1.experiencia_requerida,
    )
    barra_llena = barra.copy()
    barra_llena.width = round(barra.width * progreso)
    if barra_llena.width:
        pygame.draw.rect(
            window,
            (90, 205, 120),
            barra_llena,
            border_radius=12,
        )

    texto_experiencia = fuente_pequena.render(
        (
            f"Nivel {player1.nivel_experiencia}  "
            f"{player1.experiencia}/{player1.experiencia_requerida} EXP"
        ),
        True,
        (240, 240, 245),
    )
    texto_rect = texto_experiencia.get_rect(
        center=(panel.centerx, barra.bottom + 30)
    )
    window.blit(texto_experiencia, texto_rect)

    instruccion = fuente_pequena.render(
        "E o ESC: cerrar",
        True,
        (220, 225, 235),
    )
    instruccion_rect = instruccion.get_rect(
        center=(panel.centerx, panel.bottom - 24)
    )
    window.blit(instruccion, instruccion_rect)


def dibujar_tienda():
    oscuro = pygame.Surface(window.get_size(), pygame.SRCALPHA)
    oscuro.fill((0, 0, 0, 255))
    window.blit(oscuro, (0, 0))

    ancho = min(900, window.get_width() - 32)
    alto = min(620, window.get_height() - 32)
    panel = pygame.Rect(
        (window.get_width() - ancho) // 2,
        (window.get_height() - alto) // 2,
        ancho,
        alto,
    )
    pygame.draw.rect(window, (25, 35, 60), panel, border_radius=16)
    pygame.draw.rect(
        window,
        (255, 220, 80),
        panel,
        width=3,
        border_radius=16,
    )

    titulo = fuente_titulo.render("Vendedor misterioso", True, (255, 220, 80))
    window.blit(titulo, (panel.centerx - titulo.get_width() // 2, panel.y + 12))
    saldos = (
        ("oro", player1.oro),
        ("plata", player1.plata),
        ("diamantes", player1.diamantes),
    )
    ancho_saldo = 150
    inicio_saldo_x = panel.centerx - (len(saldos) * ancho_saldo) // 2
    for indice, (moneda, cantidad) in enumerate(saldos):
        x_saldo = inicio_saldo_x + indice * ancho_saldo
        icono_moneda = pygame.transform.smoothscale(
            IMAGENES_MONEDAS[moneda],
            (28, 28),
        )
        window.blit(icono_moneda, (x_saldo, panel.y + 68))
        texto_saldo = fuente_menu.render(str(cantidad), True, (255, 235, 150))
        window.blit(texto_saldo, (x_saldo + 34, panel.y + 67))

    margen = 16
    espacio_columna = 10
    ancho_tarjeta = (panel.width - margen * 2 - espacio_columna) // 2
    alto_tarjeta = min(108, max(70, (panel.height - 164) // 4))
    inicio_y = panel.y + 105
    for indice, item in enumerate(TIENDA_ITEMS):
        columna = indice // 4
        fila = indice % 4
        tarjeta = pygame.Rect(
            panel.x + margen + columna * (ancho_tarjeta + espacio_columna),
            inicio_y + fila * (alto_tarjeta + 8),
            ancho_tarjeta,
            alto_tarjeta,
        )
        seleccionado = indice == tienda_seleccion
        pygame.draw.rect(
            window,
            (55, 70, 105) if seleccionado else (38, 48, 75),
            tarjeta,
            border_radius=9,
        )
        pygame.draw.rect(
            window,
            (255, 220, 80) if seleccionado else (100, 115, 145),
            tarjeta,
            width=2,
            border_radius=9,
        )

        icono_rect = pygame.Rect(tarjeta.x + 12, tarjeta.centery - 20, 40, 40)
        if item["tipo"] == "pocion":
            icono = pygame.transform.smoothscale(
                IMAGENES_POCIONES[item["clave"]],
                icono_rect.size,
            )
        else:
            icono = pygame.transform.smoothscale(
                IMAGENES_MEJORAS[item["clave"]],
                icono_rect.size,
            )
        window.blit(icono, icono_rect)

        nombre = fuente_pequena.render(
            f"{indice + 1}. {item['nombre']}",
            True,
            (245, 245, 245),
        )
        descripcion = fuente_pequena.render(
            item["descripcion"],
            True,
            (205, 215, 230),
        )
        icono_moneda = pygame.transform.smoothscale(
            IMAGENES_MONEDAS[item["moneda"]],
            (20, 20),
        )
        texto_x = tarjeta.x + 60
        window.blit(nombre, (texto_x, tarjeta.y + 10))
        window.blit(descripcion, (texto_x, tarjeta.y + 35))
        window.blit(icono_moneda, (texto_x, tarjeta.y + 60))
        costo = fuente_pequena.render(
            str(item["costo"]),
            True,
            (255, 220, 100),
        )
        window.blit(costo, (texto_x + 24, tarjeta.y + 59))

    instrucciones = fuente_pequena.render(
        "Flechas: elegir   ENTER: comprar   E / ESC: cerrar",
        True,
        (230, 230, 240),
    )
    window.blit(
        instrucciones,
        (panel.centerx - instrucciones.get_width() // 2, panel.bottom - 39),
    )
    if pygame.time.get_ticks() < mensaje_tienda_hasta:
        aviso = fuente_pequena.render(mensaje_tienda, True, (255, 230, 130))
        window.blit(aviso, (panel.centerx - aviso.get_width() // 2, panel.bottom - 62))

# =========================================================
# DIBUJAR CORAZÓN DE VIDA
# =========================================================

def dibujar_corazon(
    superficie,
    x,
    y,
    color
):

    pygame.draw.circle(
        superficie,
        color,
        (x + 8, y + 8),
        8
    )

    pygame.draw.circle(
        superficie,
        color,
        (x + 22, y + 8),
        8
    )

    pygame.draw.polygon(
        superficie,
        color,
        [
            (x, y + 10),
            (x + 30, y + 10),
            (x + 15, y + 28)
        ]
    )


# =========================================================
# CONTROL DEL DAÑO DE LOS PICOS
# =========================================================

tiempo_ultimo_dano = 0
tiempo_muerte = None

# Tiempo entre cada daño
# 500 = medio segundo
tiempo_entre_danos = 500


# =========================================================
# BUCLE PRINCIPAL
# =========================================================

run = True
confirmar_salida = False
error_salida = ""

while run:

    reloj.tick(const.FPS)


    # =====================================================
    # EVENTOS
    # =====================================================

    for evento in pygame.event.get():

        if evento.type in (pygame.QUIT, pygame.WINDOWCLOSE):
            confirmar_salida = True
            window = pygame.display.set_mode(
                window.get_size(),
                pygame.RESIZABLE,
            )

        elif confirmar_salida:
            if evento.type == pygame.VIDEORESIZE:
                window = pygame.display.set_mode(
                    (evento.w, evento.h),
                    pygame.RESIZABLE,
                )
            elif (
                evento.type == pygame.MOUSEBUTTONDOWN
                and evento.button == 1
            ):
                _, boton_guardar, boton_no_guardar = (
                    botones_confirmacion_salida()
                )
                if boton_guardar.collidepoint(evento.pos):
                    error_salida = guardar_progreso_actual() or ""
                    if not error_salida:
                        run = False
                elif boton_no_guardar.collidepoint(evento.pos):
                    error_salida = descartar_partida_guardada() or ""
                    if not error_salida:
                        run = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_s:
                    error_salida = guardar_progreso_actual() or ""
                    if not error_salida:
                        run = False
                elif evento.key == pygame.K_n:
                    error_salida = descartar_partida_guardada() or ""
                    if not error_salida:
                        run = False
                elif evento.key == pygame.K_ESCAPE:
                    confirmar_salida = False
                    error_salida = ""


        # -------------------------------------------------
        # CAMBIAR TAMAÑO DE VENTANA
        # -------------------------------------------------

        elif evento.type == pygame.VIDEORESIZE:

            window = pygame.display.set_mode(
                (evento.w, evento.h),
                pygame.RESIZABLE
            )

            escala_anterior = mapa1.escala

            mapa1.ajustar_a_ventana(
                window
            )

            if escala_anterior:

                factor = mapa1.escala / escala_anterior
                player1.reescalar_posicion(factor)
                if COFRE_ACTUAL is not None:
                    COFRE_ACTUAL.reescalar_posicion(factor)
                for objeto in OBJETOS_ROMPIBLES:
                    objeto.reescalar_posicion(factor)
                    mapa1.solidos.append(objeto.colision.copy())
                if CAPSULA_ACTUAL is not None:
                    CAPSULA_ACTUAL.reescalar_posicion(factor)
                    if not CAPSULA_ACTUAL.rota:
                        mapa1.solidos.append(CAPSULA_ACTUAL.colision)
                for moneda_tirada in MONEDAS_TIRADAS:
                    moneda_tirada.reescalar_posicion(factor)
                if PUERTA_ACTUAL is not None:
                    PUERTA_ACTUAL.reescalar_posicion(factor)
                if VENDEDOR_POS is not None:
                    VENDEDOR_POS = (
                        round(VENDEDOR_POS[0] * factor),
                        round(VENDEDOR_POS[1] * factor),
                    )
                if MISIONES_POS is not None:
                    MISIONES_POS = (
                        round(MISIONES_POS[0] * factor),
                        round(MISIONES_POS[1] * factor),
                    )

                for slime in slimes:
                    slime.reescalar_posicion(factor)

                for proyectil in proyectiles:
                    proyectil.reescalar_posicion(factor)


        elif evento.type == pygame.KEYDOWN and rescate_activo:
            if evento.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
                pygame.K_SPACE,
            ):
                rescate_activo = False
                completar_nivel()

        elif evento.type == pygame.KEYDOWN and mensaje_jefe_final_activo:
            if evento.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
                pygame.K_SPACE,
            ):
                mensaje_jefe_final_activo = False

        elif (
            evento.type == pygame.MOUSEBUTTONDOWN
            and evento.button == 1
            and juego_ganado
        ):
            _, boton_siguiente, boton_mapa = botones_resultado()
            if boton_siguiente.collidepoint(evento.pos):
                iniciar_siguiente_nivel()
            elif boton_mapa.collidepoint(evento.pos):
                volver_a_configuracion()

        elif evento.type == pygame.KEYDOWN and tienda_abierta:
            if evento.key in (pygame.K_ESCAPE, pygame.K_e):
                tienda_abierta = False
            elif evento.key in (pygame.K_LEFT, pygame.K_a):
                tienda_seleccion = (tienda_seleccion - 4) % len(TIENDA_ITEMS)
            elif evento.key in (pygame.K_RIGHT, pygame.K_d):
                tienda_seleccion = (tienda_seleccion + 4) % len(TIENDA_ITEMS)
            elif evento.key in (pygame.K_UP, pygame.K_w):
                tienda_seleccion = (tienda_seleccion - 1) % len(TIENDA_ITEMS)
            elif evento.key in (pygame.K_DOWN, pygame.K_s):
                tienda_seleccion = (tienda_seleccion + 1) % len(TIENDA_ITEMS)
            elif evento.key in (
                pygame.K_RETURN,
                pygame.K_SPACE,
                pygame.K_KP_ENTER,
            ):
                comprar_item_tienda(tienda_seleccion)
            elif pygame.K_1 <= evento.key <= pygame.K_8:
                tienda_seleccion = evento.key - pygame.K_1

        elif evento.type == pygame.KEYDOWN and misiones_abiertas:
            if evento.key in (pygame.K_ESCAPE, pygame.K_e):
                misiones_abiertas = False

        # -------------------------------------------------
        # ESC = PAUSA
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_ESCAPE
        ):

            if not juego_ganado and not juego_perdido:
                en_pausa = not en_pausa


        # -------------------------------------------------
        # R = REINICIAR PARTIDA
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_r
        ):

            if en_pausa or juego_ganado or juego_perdido:
                reiniciar_partida()

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_n
            and juego_ganado
        ):
            iniciar_siguiente_nivel()


        # -------------------------------------------------
        # TAB = CAMBIAR PERSONAJE DESDE LA PAUSA
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_TAB
            and en_pausa
            and not juego_ganado
        ):

            cambiar_personaje()

        # -------------------------------------------------
        # C = VOLVER A LA CONFIGURACION DE PARTIDA
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_c
            and (en_pausa or juego_ganado or juego_perdido)
        ):

            volver_a_configuracion()

        # -------------------------------------------------
        # T = IR A LA TABERNA O VOLVER AL NIVEL ANTERIOR
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_t
            and en_pausa
            and not juego_ganado
        ):
            cambiar_nivel_taberna()


        # -------------------------------------------------
        # ESPACIO = ATACAR
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_SPACE
            and not en_pausa
            and not juego_ganado
        ):

            ataque_id_anterior = player1.ataque_id
            player1.atacar()
            if (
                player1.tipo in ("caballero", "max")
                and player1.ataque_id != ataque_id_anterior
            ):
                sonido_espada.play()


        # -------------------------------------------------
        # F = DISPARAR ARCO (CABALLERO / MAX)
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_f
            and not en_pausa
            and not juego_ganado
        ):

            player1.disparar_arco()


        # -------------------------------------------------
        # J = SALTAR / ESQUIVAR
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_j
            and not en_pausa
            and not juego_ganado
        ):

            estaba_saltando = player1.saltando
            player1.saltar()
            if not estaba_saltando and player1.saltando:
                sonido_salto.play()


        # -------------------------------------------------
        # E = BEBER
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_e
            and not en_pausa
            and not juego_ganado
            and not juego_perdido
        ):
            cerca_vendedor = (
                VENDEDOR_POS is not None
                and math.dist(player1.rect.center, VENDEDOR_POS)
                <= 100 * mapa1.escala
            )
            cerca_misiones = (
                MISIONES_POS is not None
                and math.dist(player1.rect.center, MISIONES_POS)
                <= 100 * mapa1.escala
            )
            cerca_puerta = (
                PUERTA_ACTUAL is not None
                and math.dist(
                    player1.rect.center,
                    PUERTA_ACTUAL.rect.center,
                )
                <= PUERTA_ACTUAL.rango_interaccion
            )
            if cerca_puerta:
                if llave_obtenida:
                    llave_obtenida = False
                    PUERTA_ACTUAL.abrir()
                    completar_nivel()
                else:
                    mensaje_cofre = "La puerta esta cerrada. Busca la llave."
                    mensaje_cofre_hasta = pygame.time.get_ticks() + 2500
            elif cerca_vendedor:
                tienda_abierta = True
            elif cerca_misiones:
                misiones_abiertas = True
            else:
                estaba_bebiendo = player1.bebiendo
                player1.beber()
                if (
                    not estaba_bebiendo
                    and player1.bebiendo
                ):
                    if player1.tipo == "mago":
                        sonido_curacion_mago.play()
                    elif player1.tipo in ("caballero", "max"):
                        sonido_pocion.play()

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key in (
                pygame.K_1,
                pygame.K_2,
                pygame.K_3,
                pygame.K_4,
            )
            and not en_pausa
            and not juego_ganado
        ):
            tipo_pocion = ("roja", "azul", "verde", "amarilla")[
                evento.key - pygame.K_1
            ]
            if player1.usar_pocion(tipo_pocion):
                sonido_pocion.play()


        # -------------------------------------------------
        # Q = LEVANTAR ESCUDO
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYDOWN
            and evento.key == pygame.K_q
            and not en_pausa
            and not juego_ganado
        ):

            player1.alzar_escudo()


        # -------------------------------------------------
        # SOLTAR Q = BAJAR ESCUDO
        # -------------------------------------------------

        elif (
            evento.type == pygame.KEYUP
            and evento.key == pygame.K_q
        ):

            player1.bajar_escudo()


    juego_congelado = (
        en_pausa
        or juego_ganado
        or juego_perdido
        or rescate_activo
        or mensaje_jefe_final_activo
        or tienda_abierta
        or misiones_abiertas
        or confirmar_salida
    )

    if not juego_congelado:
        tiempo_partida_ms += reloj.get_time()


    # =====================================================
    # MOVIMIENTO DEL JUGADOR
    # =====================================================

    if not juego_congelado:

        keys = pygame.key.get_pressed()

        dx = 0
        dy = 0

        corriendo = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
        multiplicador = const.MULTIPLICADOR_CORRER if corriendo else 1
        velocidad = player1.velocidad
        if pygame.time.get_ticks() < player1.velocidad_pocion_hasta:
            velocidad *= 1.5


        # IZQUIERDA / A

        if (
            keys[pygame.K_LEFT]
            or keys[pygame.K_a]
        ):

            dx -= velocidad * multiplicador


        # DERECHA / D

        if (
            keys[pygame.K_RIGHT]
            or keys[pygame.K_d]
        ):

            dx += velocidad * multiplicador


        # ARRIBA / W

        if (
            keys[pygame.K_UP]
            or keys[pygame.K_w]
        ):

            dy -= velocidad * multiplicador


        # ABAJO / S

        if (
            keys[pygame.K_DOWN]
            or keys[pygame.K_s]
        ):

            dy += velocidad * multiplicador


        # Mover jugador

        if dx != 0 or dy != 0:

            player1.movimiento(
                int(dx),
                int(dy),
                mapa1,
                corriendo=corriendo
            )


        # =====================================================
        # DAÑO DE LOS PICOS
        # =====================================================

        tiempo_actual = pygame.time.get_ticks()


        # Comprobar si el jugador está
        # dentro de la zona de picos

        if mapa1.hace_dano(
            player1.obtener_hitbox()
        ):

            # Comprobar cuánto tiempo
            # ha pasado desde el último daño

            if (
                tiempo_actual -
                tiempo_ultimo_dano
                >=
                tiempo_entre_danos
            ):

                # Quitar 10 puntos de vida

                recibir_dano_jugador(
                    const.DANO_PICOS,
                    ignorar_escudo=True
                )

                # Guardar momento del daño

                tiempo_ultimo_dano = (
                    tiempo_actual
                )


        # =====================================================
        # ACTUALIZAR JUGADOR
        # =====================================================

        player1.actualizar(mapa1)


        # =====================================================
        # DISPAROS A DISTANCIA (MAGIA DEL MAGO / FLECHAS DE MAX)
        # =====================================================

        if player1.ventana_disparo():
            sonido_arco.play()
            proyectiles.append(player1.crear_proyectil_magia())

        if player1.ventana_disparo_arco():
            sonido_arco.play()
            proyectiles.append(player1.crear_flecha())


        # =====================================================
        # TERMINAR LA PARTIDA CUANDO EL JUGADOR MUERE

        # =====================================================

        if player1.muerto:

            if tiempo_muerte is None:
                tiempo_muerte = pygame.time.get_ticks()
                juego_perdido = True
                pygame.mixer.music.stop()

        else:
            tiempo_muerte = None


        # =====================================================
        # SLIMES: PERSEGUIR, ATACAR Y RECIBIR GOLPES
        # =====================================================

        slimes_vivos = []
        ultimo_enemigo_derrotado = None

        for slime in slimes:

            if slime.vivo:

                slime_hizo_dano = slime.actualizar(
                    player1,
                    mapa1
                )

                if slime_hizo_dano:
                    if const.NIVELES[indice_nivel].get("jefe") != "golem":
                        sonido_ataque_slime.play()
                    recibir_dano_jugador(
                        slime.dano
                    )

                if (
                    player1.golpe_activo()
                    and player1.obtener_hitbox_ataque().colliderect(
                        slime.obtener_hitbox()
                    )
                ):
                    slime.recibir_dano(
                        player1.obtener_dano(),
                        player1.ataque_id
                    )

            if slime.vivo:
                slimes_vivos.append(slime)
            else:
                ultimo_enemigo_derrotado = slime
                enemigos_derrotados += 1
                puntuacion += 100
                entregar_recompensa_enemigo(slime)
                hijos = slime.dividir(mapa1)
                aplicar_dificultad_enemigos(hijos)
                slimes_vivos.extend(hijos)

        slimes = slimes_vivos

        if (
            COFRE_ACTUAL is not None
            and player1.golpe_activo()
            and player1.obtener_hitbox_ataque().colliderect(COFRE_ACTUAL.rect)
            and COFRE_ACTUAL.recibir_dano(
                player1.obtener_dano(),
                ("ataque", player1.ataque_id),
            )
        ):
            entregar_recompensa_cofre(COFRE_ACTUAL)

        for objeto in OBJETOS_ROMPIBLES.copy():
            if (
                player1.golpe_activo()
                and player1.obtener_hitbox_ataque().colliderect(objeto.colision)
                and objeto.recibir_dano(
                    player1.obtener_dano(),
                    ("ataque", player1.ataque_id),
                )
            ):
                romper_objeto(objeto)

        if (
            CAPSULA_ACTUAL is not None
            and not CAPSULA_ACTUAL.rota
            and not slimes
            and player1.golpe_activo()
            and player1.obtener_hitbox_ataque().colliderect(
                CAPSULA_ACTUAL.colision
            )
        ):
            if CAPSULA_ACTUAL.recibir_dano(
                player1.obtener_dano(),
                ("ataque", player1.ataque_id),
            ):
                iniciar_dialogo_rescate()


        # =====================================================
        # PROYECTILES: MOVER, COLISIONAR CON ENEMIGOS Y MAPA
        # =====================================================

        proyectiles_vivos = []

        for proyectil in proyectiles:

            proyectil.actualizar(mapa1)

            if (
                CAPSULA_ACTUAL is not None
                and not CAPSULA_ACTUAL.rota
                and not slimes
                and proyectil.obtener_hitbox().colliderect(
                    CAPSULA_ACTUAL.colision
                )
            ):
                proyectil.activo = False
                if CAPSULA_ACTUAL.recibir_dano(
                    proyectil.dano,
                    ("proyectil", id(proyectil)),
                ):
                    iniciar_dialogo_rescate()

            if proyectil.activo:
                if (
                    COFRE_ACTUAL is not None
                    and proyectil.obtener_hitbox().colliderect(
                        COFRE_ACTUAL.rect
                    )
                ):
                    cofre_golpeado = COFRE_ACTUAL
                    proyectil.activo = False
                    if cofre_golpeado.recibir_dano(
                        proyectil.dano,
                        ("proyectil", id(proyectil)),
                    ):
                        entregar_recompensa_cofre(cofre_golpeado)

            if proyectil.activo:
                for objeto in OBJETOS_ROMPIBLES.copy():
                    if proyectil.obtener_hitbox().colliderect(objeto.colision):
                        proyectil.activo = False
                        if objeto.recibir_dano(
                            proyectil.dano,
                            ("proyectil", id(proyectil)),
                        ):
                            romper_objeto(objeto)
                        break

            if proyectil.activo:
                for slime in slimes:
                    if (
                        slime.vivo
                        and proyectil.obtener_hitbox().colliderect(
                            slime.obtener_hitbox()
                        )
                    ):
                        slime.recibir_dano(
                            proyectil.dano,
                            id(proyectil)
                        )
                        proyectil.activo = False
                        break

            if proyectil.activo:
                proyectiles_vivos.append(proyectil)

        proyectiles = proyectiles_vivos

        monedas_restantes = []
        hitbox_jugador = player1.obtener_hitbox()
        for moneda_tirada in MONEDAS_TIRADAS:
            moneda_tirada.actualizar()
            if moneda_tirada.rect.colliderect(hitbox_jugador):
                if moneda_tirada.tipo == "llave":
                    llave_obtenida = True
                    mensaje_cofre = "Llave recogida. Llevasela a la puerta."
                elif moneda_tirada.tipo == "experiencia":
                    nivel_anterior = player1.nivel_experiencia
                    player1.ganar_experiencia(moneda_tirada.cantidad)
                    if player1.nivel_experiencia > nivel_anterior:
                        for _ in range(
                            player1.nivel_experiencia - nivel_anterior
                        ):
                            entregar_recompensa_mision()
                    else:
                        mensaje_cofre = (
                            f"Recogiste {moneda_tirada.cantidad} EXP."
                        )
                else:
                    setattr(
                        player1,
                        moneda_tirada.tipo,
                        getattr(player1, moneda_tirada.tipo) + 1,
                    )
                    mensaje_cofre = f"Recogiste 1 {moneda_tirada.tipo}."
                mensaje_cofre_hasta = pygame.time.get_ticks() + 1800
            else:
                monedas_restantes.append(moneda_tirada)
        MONEDAS_TIRADAS = monedas_restantes


        # =====================================================
        # PASAR DE NIVEL SI NO QUEDAN SLIMES
        # =====================================================

        if (
            not slimes
            and not const.NIVELES[indice_nivel].get("tienda")
            and not juego_ganado
            and not player1.muerto
            and not player1.muriendo
        ):
            if PUERTA_ACTUAL is not None:
                if (
                    not llave_generada
                    and ultimo_enemigo_derrotado is not None
                ):
                    MONEDAS_TIRADAS.append(
                        MonedaTirada(
                            "llave",
                            ultimo_enemigo_derrotado.rect.centerx,
                            ultimo_enemigo_derrotado.rect.bottom,
                            mapa1.escala,
                            limites=limites_monedas(),
                        )
                    )
                    llave_generada = True
                    if const.NIVELES[indice_nivel].get("jefe") == "golem":
                        mensaje_jefe_final_activo = True
                    else:
                        mensaje_cofre = (
                            "El ultimo enemigo dejo caer una llave."
                        )
                        mensaje_cofre_hasta = (
                            pygame.time.get_ticks() + 3000
                        )
            elif CAPSULA_ACTUAL is None:
                completar_nivel()


    # =====================================================
    # LIMPIAR PANTALLA
    # =====================================================

    window.fill(
        const.COLOR_FONDO
    )


    # =====================================================
    # DIBUJAR MAPA
    # =====================================================

    mapa1.dibujar(
        window
    )

    if PUERTA_ACTUAL is not None:
        PUERTA_ACTUAL.dibujar(
            window,
            mapa1.offset_x,
            mapa1.offset_y,
        )

    if CAPSULA_ACTUAL is not None:
        CAPSULA_ACTUAL.dibujar(
            window,
            mapa1.offset_x,
            mapa1.offset_y,
        )

    if MISIONES_POS is not None:
        ancho_estante = max(88, round(132 * mapa1.escala))
        alto_estante = max(88, round(132 * mapa1.escala))
        estante = pygame.transform.smoothscale(
            IMAGEN_MISIONES_ESTANTE,
            (ancho_estante, alto_estante),
        )
        estante_rect = estante.get_rect(
            center=(
                MISIONES_POS[0] + mapa1.offset_x,
                MISIONES_POS[1] + mapa1.offset_y,
            )
        )
        window.blit(estante, estante_rect)

        cerca_misiones = (
            math.dist(player1.rect.center, MISIONES_POS)
            <= 100 * mapa1.escala
        )
        if cerca_misiones and not tienda_abierta and not misiones_abiertas:
            aviso_misiones = fuente_menu.render(
                "E: revisar misiones",
                True,
                (255, 235, 130),
            )
            aviso_rect = aviso_misiones.get_rect(
                center=(estante_rect.centerx, estante_rect.top - 18)
            )
            window.blit(aviso_misiones, aviso_rect)

    if VENDEDOR_POS is not None:
        ancho_vendedor = max(48, round(96 * mapa1.escala))
        alto_vendedor = max(60, round(120 * mapa1.escala))
        vendedor = pygame.transform.smoothscale(
            IMAGEN_VENDEDOR,
            (ancho_vendedor, alto_vendedor),
        )
        vendedor_rect = vendedor.get_rect(
            center=(
                VENDEDOR_POS[0] + mapa1.offset_x,
                VENDEDOR_POS[1] + mapa1.offset_y,
            )
        )
        window.blit(vendedor, vendedor_rect)

        cerca_vendedor = (
            math.dist(player1.rect.center, VENDEDOR_POS)
            <= 100 * mapa1.escala
        )
        if cerca_vendedor and not tienda_abierta:
            aviso_vendedor = fuente_menu.render(
                "E: hablar con el vendedor",
                True,
                (255, 235, 130),
            )
            aviso_rect = aviso_vendedor.get_rect(
                center=(vendedor_rect.centerx, vendedor_rect.top - 18)
            )
            window.blit(aviso_vendedor, aviso_rect)


    # =====================================================
    # DIBUJAR JUGADOR
    # =====================================================

    for slime in slimes:
        slime.dibujar(
            window,
            mapa1.offset_x,
            mapa1.offset_y
        )

    if COFRE_ACTUAL is not None:
        COFRE_ACTUAL.dibujar(
            window,
            mapa1.offset_x,
            mapa1.offset_y,
        )

    for objeto in OBJETOS_ROMPIBLES:
        objeto.dibujar(
            window,
            mapa1.offset_x,
            mapa1.offset_y,
        )

    for moneda_tirada in MONEDAS_TIRADAS:
        moneda_tirada.dibujar(
            window,
            mapa1.offset_x,
            mapa1.offset_y,
        )

    for proyectil in proyectiles:
        proyectil.dibujar(
            window,
            mapa1.offset_x,
            mapa1.offset_y
        )

    player1.dibujar(
        interfaz=window,
        offset_x=mapa1.offset_x,
        offset_y=mapa1.offset_y
    )

    if CAPSULA_ACTUAL is not None and not CAPSULA_ACTUAL.rota:
        texto_capsula = fuente_pequena.render(
            (
                "Pulsa SPACE para liberar"
                if not slimes
                else "Derrota al jefe para liberar"
            ),
            True,
            (255, 235, 130),
        )
        posicion_capsula = (
            CAPSULA_ACTUAL.rect.centerx + mapa1.offset_x,
            CAPSULA_ACTUAL.rect.top + mapa1.offset_y - 8,
        )
        window.blit(
            texto_capsula,
            texto_capsula.get_rect(midbottom=posicion_capsula),
        )

    if (
        PUERTA_ACTUAL is not None
        and math.dist(
            player1.rect.center,
            PUERTA_ACTUAL.rect.center,
        )
        <= PUERTA_ACTUAL.rango_interaccion
    ):
        texto_puerta = fuente_pequena.render(
            "E: abrir puerta" if llave_obtenida else "Puerta cerrada: busca la llave",
            True,
            (255, 235, 130),
        )
        posicion_puerta = (
            PUERTA_ACTUAL.rect.centerx + mapa1.offset_x,
            PUERTA_ACTUAL.rect.top + mapa1.offset_y - 22,
        )
        window.blit(
            texto_puerta,
            texto_puerta.get_rect(midbottom=posicion_puerta),
        )


    # =====================================================
    # DIBUJAR CORAZONES
    # =====================================================

    for indice in range((player1.vida_maxima + 19) // 20):

        vida_corazon = (
            indice * 20 <
            player1.vida
        )


        if vida_corazon:

            color_corazon = (
                220,
                30,
                50
            )

        else:

            color_corazon = (
                70,
                35,
                40
            )


        dibujar_corazon(
            window,
            20 + indice * 38,
            18,
            color_corazon
        )

    texto_vida = fuente_pequena.render(
        f"VIDA {max(0, player1.vida)}/{player1.vida_maxima}",
        True,
        (245, 245, 245),
    )
    window.blit(texto_vida, (20, 52))

    texto_nivel = fuente_hud.render(
        const.NIVELES[indice_nivel].get(
            "nombre",
            f"Nivel {indice_nivel + 1}",
        ),
        True,
        (240, 240, 240)
    )
    window.blit(texto_nivel, (20, 78))

    if PUERTA_ACTUAL is not None:
        icono_llave = pygame.transform.smoothscale(IMAGEN_LLAVE, (18, 27))
        window.blit(icono_llave, (20, 106))
        texto_llave = fuente_pequena.render(
            "LLAVE: SI" if llave_obtenida else "LLAVE: NO",
            True,
            (255, 235, 130) if llave_obtenida else (220, 220, 220),
        )
        window.blit(texto_llave, (44, 112))

    if pygame.time.get_ticks() < mensaje_cofre_hasta:
        texto_recompensa = fuente_pequena.render(
            mensaje_cofre,
            True,
            (255, 235, 130),
        )
        window.blit(
            texto_recompensa,
            (
                window.get_width() // 2 - texto_recompensa.get_width() // 2,
                20,
            ),
        )
    if not const.NIVELES[indice_nivel].get("tienda"):
        lado_panel = min(176, window.get_width() - 24, window.get_height() - 24)
        panel_recursos = pygame.Rect(
            12,
            window.get_height() - lado_panel - 12,
            lado_panel,
            lado_panel,
        )
        superficie_recursos = pygame.Surface(
            panel_recursos.size,
            pygame.SRCALPHA,
        )
        superficie_recursos.fill((18, 26, 44, 210))
        window.blit(superficie_recursos, panel_recursos)
        pygame.draw.rect(
            window,
            (105, 125, 160),
            panel_recursos,
            width=1,
            border_radius=8,
        )
        texto_tiempo = fuente_pequena.render(
            f"TIEMPO  {formatear_tiempo(tiempo_partida_ms)}",
            True,
            (245, 245, 250),
        )
        window.blit(texto_tiempo, (panel_recursos.x + 10, panel_recursos.y + 10))
        texto_enemigos = fuente_pequena.render(
            f"ENEMIGOS  {enemigos_derrotados}",
            True,
            (245, 245, 250),
        )
        window.blit(texto_enemigos, (panel_recursos.x + 10, panel_recursos.y + 38))
        texto_puntuacion = fuente_pequena.render(
            f"PUNTOS  {puntuacion:,}".replace(",", " "),
            True,
            (245, 245, 250),
        )
        window.blit(
            texto_puntuacion,
            (panel_recursos.x + 10, panel_recursos.y + 64),
        )

        x_moneda = panel_recursos.x + 10
        y_moneda = panel_recursos.y + 108
        for moneda, cantidad in (
            ("oro", player1.oro),
            ("plata", player1.plata),
            ("diamantes", player1.diamantes),
        ):
            icono_moneda = pygame.transform.smoothscale(
                IMAGENES_MONEDAS[moneda],
                (20, 20),
            )
            window.blit(icono_moneda, (x_moneda, y_moneda))
            texto_cantidad = fuente_pequena.render(
                str(cantidad),
                True,
                (255, 235, 150),
            )
            x_texto = x_moneda + 23
            window.blit(texto_cantidad, (x_texto, y_moneda + 2))
            x_moneda = x_texto + texto_cantidad.get_width() + 10

    for indice, tipo in enumerate(("roja", "azul", "verde", "amarilla")):
        ancho_tarjeta = 62
        alto_tarjeta = 48
        espacio_pociones = 6
        x_pocion = window.get_width() - ancho_tarjeta - 12
        inicio_y_pociones = (
            window.get_height()
            - (4 * alto_tarjeta + 3 * espacio_pociones)
        ) // 2
        y_pocion = inicio_y_pociones + indice * (
            alto_tarjeta + espacio_pociones
        )
        tarjeta_pocion = pygame.Rect(
            x_pocion,
            y_pocion,
            ancho_tarjeta,
            alto_tarjeta,
        )
        pygame.draw.rect(
            window,
            (20, 28, 48),
            tarjeta_pocion,
            border_radius=6,
        )
        pygame.draw.rect(
            window,
            (100, 115, 145),
            tarjeta_pocion,
            width=1,
            border_radius=6,
        )
        icono_pocion = pygame.transform.smoothscale(
            IMAGENES_POCIONES[tipo],
            (34, 34),
        )
        window.blit(icono_pocion, (x_pocion + 3, y_pocion + 7))
        texto_tecla = fuente_pequena.render(
            str(indice + 1),
            True,
            (255, 220, 100),
        )
        texto_cantidad = fuente_pequena.render(
            str(player1.pociones[tipo]),
            True,
            (245, 245, 245),
        )
        window.blit(texto_tecla, (x_pocion + 42, y_pocion + 5))
        window.blit(texto_cantidad, (x_pocion + 42, y_pocion + 26))

    if tienda_abierta:
        dibujar_tienda()

    if misiones_abiertas:
        dibujar_mision_taberna()

    if mensaje_jefe_final_activo:
        dibujar_mensaje_jefe_final()
    elif rescate_activo:
        dibujar_rescate()
    elif juego_ganado or juego_perdido:
        dibujar_resultados()

    elif en_pausa:
        texto_taberna = (
            "T  Volver al nivel anterior"
            if const.NIVELES[indice_nivel].get("tienda")
            else "T  Ir a la taberna del vendedor"
        )
        dibujar_menu(
            "Pausa",
            [
                "ESC  Continuar",
                "R    Reiniciar partida",
                "TAB  Cambiar personaje",
                "C    Configuracion",
                texto_taberna,
            ]
        )

    if confirmar_salida:
        dibujar_confirmacion_salida()

    if const.NIVELES[indice_nivel].get("tienda"):
        x_moneda = 20
        y_moneda = 112
        for moneda, cantidad in (
            ("oro", player1.oro),
            ("plata", player1.plata),
            ("diamantes", player1.diamantes),
        ):
            icono_moneda = pygame.transform.smoothscale(
                IMAGENES_MONEDAS[moneda],
                (24, 24),
            )
            window.blit(icono_moneda, (x_moneda, y_moneda))
            texto_cantidad = fuente_pequena.render(
                str(cantidad),
                True,
                (255, 235, 150),
            )
            window.blit(texto_cantidad, (x_moneda + 28, y_moneda + 3))
            x_moneda += 32 + texto_cantidad.get_width() + 14

    # =====================================================
    # ACTUALIZAR PANTALLA
    # =====================================================

    pygame.display.update()


# =========================================================
# CERRAR PYGAME
# =========================================================

pygame.quit()