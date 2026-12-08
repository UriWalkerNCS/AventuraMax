import math
import os
from collections import deque

import pygame

import constantes as const
from navegacion import buscar_camino, encontrar_punto_transitable


CARPETA_SPRITES = os.path.join(os.path.dirname(__file__), "assets", "sprites")
TIPOS_POR_ID = {datos["id"]: datos for datos in const.TIPOS_ENEMIGO}


def cargar_frames_slime(ruta, ancho, alto, cantidad, quitar_aura=False):
    sprite_sheet = pygame.image.load(ruta).convert_alpha()
    fuente_ancho = max(1, sprite_sheet.get_width() // cantidad)
    fuente_alto = sprite_sheet.get_height()
    frames = []

    for indice in range(cantidad):
        recorte = pygame.Surface((fuente_ancho, fuente_alto), pygame.SRCALPHA)
        recorte.blit(
            sprite_sheet,
            (0, 0),
            (indice * fuente_ancho, 0, fuente_ancho, fuente_alto)
        )

        if quitar_aura:
            recorte = quitar_aura_cosmica(recorte)
        elif not superficie_tiene_transparencia(recorte):
            recorte = quitar_fondo_oscuro(recorte)

        recorte = recortar_contenido(recorte)
        frames.append(ajustar_a_caja(recorte, ancho, alto, 1.0))

    return frames


def _componentes_brillantes(superficie):
    ancho, alto = superficie.get_size()
    es_brillo = [[False] * alto for _ in range(ancho)]

    for x in range(ancho):
        for y in range(alto):
            color = superficie.get_at((x, y))
            if (
                color.a > 200
                and color.r > 220
                and color.g > 200
                and color.b > 220
            ):
                es_brillo[x][y] = True

    visto = [[False] * alto for _ in range(ancho)]
    componentes = []
    vecinos = (
        (1, 0), (-1, 0), (0, 1), (0, -1),
        (1, 1), (1, -1), (-1, 1), (-1, -1)
    )

    for x in range(ancho):
        for y in range(alto):
            if not es_brillo[x][y] or visto[x][y]:
                continue

            cola = deque([(x, y)])
            visto[x][y] = True
            puntos = []

            while cola:
                actual_x, actual_y = cola.popleft()
                puntos.append((actual_x, actual_y))

                for dx, dy in vecinos:
                    nx = actual_x + dx
                    ny = actual_y + dy
                    if (
                        0 <= nx < ancho
                        and 0 <= ny < alto
                        and not visto[nx][ny]
                        and es_brillo[nx][ny]
                    ):
                        visto[nx][ny] = True
                        cola.append((nx, ny))

            if 20 <= len(puntos) <= 900:
                centro_x = sum(punto[0] for punto in puntos) / len(puntos)
                centro_y = sum(punto[1] for punto in puntos) / len(puntos)
                componentes.append((len(puntos), centro_x, centro_y))

    componentes.sort(reverse=True)
    return componentes


def quitar_aura_cosmica(superficie):
    superficie = superficie.convert_alpha()
    ancho, alto = superficie.get_size()
    componentes = _componentes_brillantes(superficie)

    if len(componentes) >= 2:
        ojo_a = componentes[0]
        ojo_b = componentes[1]
        centro_x = (ojo_a[1] + ojo_b[1]) / 2
        centro_y = (ojo_a[2] + ojo_b[2]) / 2 + 8
        distancia = math.hypot(ojo_a[1] - ojo_b[1], ojo_a[2] - ojo_b[2])
        radio = min(66, max(56, distancia * 1.18))
    else:
        suma_x = 0
        suma_y = 0
        cuenta = 0

        for x in range(ancho):
            for y in range(alto):
                color = superficie.get_at((x, y))
                if color.a > 180:
                    suma_x += x
                    suma_y += y
                    cuenta += 1

        if cuenta == 0:
            return superficie

        centro_x = suma_x / cuenta
        centro_y = suma_y / cuenta
        radio = min(ancho, alto) * 0.22

    resultado = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    borde = 6

    for x in range(ancho):
        for y in range(alto):
            color = superficie.get_at((x, y))
            if color.a < 20:
                continue

            distancia = math.hypot(x - centro_x, y - centro_y)
            if distancia > radio + borde:
                continue

            alfa = color.a
            if distancia > radio:
                alfa = int(alfa * (1 - (distancia - radio) / borde))

            resultado.set_at((x, y), (color.r, color.g, color.b, alfa))

    return resultado


def superficie_tiene_transparencia(superficie):
    total = superficie.get_width() * superficie.get_height()
    mascara = pygame.mask.from_surface(superficie, 254)
    return mascara.count() < total


def quitar_fondo_oscuro(superficie, umbral=28):
    superficie = superficie.convert_alpha()
    ancho, alto = superficie.get_size()

    for x in range(ancho):
        for y in range(alto):
            color = superficie.get_at((x, y))
            if color.r < umbral and color.g < umbral and color.b < umbral:
                superficie.set_at((x, y), (0, 0, 0, 0))

    return superficie


def recortar_contenido(superficie):
    mascara = pygame.mask.from_surface(superficie)

    if mascara.count() == 0:
        return superficie

    recortes = mascara.get_bounding_rects()

    if not recortes:
        return superficie

    recorte = recortes[0]
    recortada = pygame.Surface((recorte.width, recorte.height), pygame.SRCALPHA)
    recortada.blit(superficie, (0, 0), recorte)
    return recortada


def ajustar_a_caja(imagen, ancho, alto, escala=1.0):
    lienzo = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    destino_ancho = max(1, int(ancho * escala))
    destino_alto = max(1, int(alto * escala))
    escalada = pygame.transform.smoothscale(imagen, (destino_ancho, destino_alto))
    lienzo.blit(
        escalada,
        ((ancho - destino_ancho) // 2, (alto - destino_alto) // 2)
    )
    return lienzo


def superficie_desde_pil(imagen_pil, ancho, alto):
    imagen_rgba = imagen_pil.convert("RGBA")
    datos = imagen_rgba.tobytes()
    superficie = pygame.image.frombytes(datos, imagen_rgba.size, "RGBA")
    superficie = recortar_contenido(superficie)
    return ajustar_a_caja(superficie, ancho, alto, 1.0)


def cargar_frames_gif(ruta, ancho, alto):
    from PIL import Image, ImageSequence

    gif = Image.open(ruta)
    frames = []

    for cuadro in ImageSequence.Iterator(gif):
        frames.append(superficie_desde_pil(cuadro, ancho, alto))

    return frames if frames else cargar_frames_imagen(ruta, ancho, alto)


def cargar_frames_imagen(ruta, ancho, alto, cantidad=12):
    imagen = pygame.image.load(ruta).convert_alpha()
    imagen = pygame.transform.smoothscale(imagen, (ancho * 3, alto * 3))

    if not superficie_tiene_transparencia(imagen):
        imagen = quitar_fondo_oscuro(imagen)

    imagen = recortar_contenido(imagen)
    frames = []

    for indice in range(cantidad):
        if indice < 5:
            escala = 0.86 + 0.03 * (indice % 3)
        else:
            escala = 0.92 + 0.04 * (indice - 4)

        frames.append(ajustar_a_caja(imagen, ancho, alto, escala))

    return frames


class Slime:
    cache_frames = {}
    cache_frames_chicos = {}

    def __init__(
        self,
        x,
        y,
        es_grande=True,
        tipo="slime",
        se_divide=True,
        vida_maxima=None,
        tipo_patrulla=0,
        puntos_patrulla=None,
    ):
        self.tipo = tipo if tipo in TIPOS_POR_ID else "slime"
        self.datos = TIPOS_POR_ID[self.tipo]
        self.es_grande = es_grande
        self.se_divide = se_divide
        self._cargar_frames()

        if es_grande:
            self.frames = Slime.cache_frames[self.tipo]
            self.vida_maxima = self.datos["vida"]
            self.dano = self.datos["dano"]
            self.velocidad = self.datos["velocidad"]
            self.rango_ataque = self.datos["rango"]
            self.hitbox_ancho = self.datos["hitbox_ancho"]
            self.hitbox_alto = self.datos["hitbox_alto"]
            self.barra_ancho = max(22, self.datos["ancho"] // 2)
        else:
            self.frames = Slime.cache_frames_chicos[self.tipo]
            self.vida_maxima = const.VIDA_SLIME_CHICO
            self.dano = const.DANO_SLIME_CHICO
            self.velocidad = const.VELOCIDAD_SLIME_CHICO
            self.rango_ataque = const.RANGO_ATAQUE_SLIME_CHICO
            self.hitbox_ancho = 18
            self.hitbox_alto = 16
            self.barra_ancho = 22

        if vida_maxima is not None:
            self.vida_maxima = vida_maxima

        self.color_barra = self.datos.get("color_barra", (80, 210, 90))
        self.frames_idle = self.datos.get("frames_idle", 5)
        self.golpe_inicio = self.datos.get("golpe_inicio", 6)
        self.golpe_fin = self.datos.get("golpe_fin", 8)
        self.frame_index = 0
        self.image = self.frames[0]
        self.rect = self.image.get_rect(center=(x, y))
        self.vida = self.vida_maxima
        self.vivo = True
        self.atacando = False
        self.direccion = "Derecha"
        self.estado = "PATROL"
        # Configuración de patrullaje
        self.tipo_patrulla = tipo_patrulla
        self.punto_inicial = (x, y)
        self.distancia_patrulla = 150
        self.eje_patrulla = "horizontal"
        self.sentido = 1
        self.velocidad_patrulla = self.velocidad
        self.distancia_deteccion = 180
        self.distancia_regreso = 300
        self.puntos_patrulla = list(puntos_patrulla or [])
        self.camino_persecucion = []
        self.indice_camino_persecucion = 0
        self.camino_patrulla = []
        self.indice_camino_patrulla = 0
        self.camino_regreso = []
        self.indice_camino_regreso = 0
        self.frames_sin_avanzar = 0
        self.indice_punto_patrulla = (
            1 if len(self.puntos_patrulla) > 1 else 0
        )
        self.indice_punto_regreso = None
        self.ultimo_ataque_recibido = -1
        self.tiempo_siguiente_ataque = 0
        self.golpe_aplicado = False

    def _cargar_frames(self):
        if self.tipo in Slime.cache_frames:
            return

        ruta = os.path.join(CARPETA_SPRITES, self.datos["archivo"])
        ancho = self.datos["ancho"]
        alto = self.datos["alto"]

        if self.datos.get("es_sheet"):
            frames = cargar_frames_slime(
                ruta,
                ancho,
                alto,
                self.datos.get("cantidad_frames", 12),
                quitar_aura=self.datos.get("quitar_aura", False)
            )
        elif self.datos.get("es_gif"):
            frames = cargar_frames_gif(ruta, ancho, alto)
        else:
            frames = cargar_frames_imagen(ruta, ancho, alto)

        Slime.cache_frames[self.tipo] = frames
        Slime.cache_frames_chicos[self.tipo] = [
            pygame.transform.scale(
                frame,
                (const.ANCHO_SLIME_CHICO, const.ALTO_SLIME_CHICO)
            )
            for frame in frames
        ]

    def obtener_hitbox(self):
        return pygame.Rect(
            self.rect.centerx - self.hitbox_ancho // 2,
            self.rect.bottom - self.hitbox_alto,
            self.hitbox_ancho,
            self.hitbox_alto
        )

    def reescalar_posicion(self, factor):
        self.rect.x = int(self.rect.x * factor)
        self.rect.y = int(self.rect.y * factor)
        self.puntos_patrulla = [
            (int(x * factor), int(y * factor))
            for x, y in self.puntos_patrulla
        ]

    def recibir_dano(self, dano, ataque_id):
        if not self.vivo:
            return False

        if self.ultimo_ataque_recibido == ataque_id:
            return False

        self.ultimo_ataque_recibido = ataque_id
        self.vida = max(0, self.vida - dano)

        if self.vida == 0:
            self.vivo = False

        return True

    def dividir(self, mapa):
        if self.es_grande is False or self.vivo:
            return []

        if not self.se_divide or not self.datos.get("divide"):
            return []

        hijos = []
        centro_x, centro_y = self.rect.center
        desplazamientos = [(-22, -8), (22, -8), (0, 20)]

        for offset_x, offset_y in desplazamientos:
            hijo = Slime(
                centro_x + offset_x,
                centro_y + offset_y,
                es_grande=False,
                tipo=self.tipo,
                tipo_patrulla=self.tipo_patrulla,
                puntos_patrulla=self.puntos_patrulla,
            )

            if mapa.colisiona(hijo.obtener_hitbox()):
                hijo.rect.center = (centro_x, centro_y)

            hijos.append(hijo)

        return hijos[:const.CANTIDAD_HIJOS_SLIME]

    def _actualizar_imagen(self):
        frame_actual = self.frames[int(self.frame_index) % len(self.frames)]

        if self.direccion == "Izquierda":
            self.image = pygame.transform.flip(frame_actual, True, False)
        else:
            self.image = frame_actual

    def actualizar(self, jugador, mapa):
        if not self.vivo:
            return False

        if self.tipo_patrulla == 2 and self.puntos_patrulla:
            self._patrullar(mapa)
            return False

        jugador_inactivo = jugador.muerto or jugador.muriendo
        if self.tipo_patrulla == 1 and jugador_inactivo:
            if self.estado not in ("PATROL", "RETURN"):
                self._iniciar_regreso(mapa)

            if self.estado == "RETURN":
                self._regresar_a_ruta(mapa)
            elif self.puntos_patrulla:
                self._patrullar(mapa)
            return False

        if jugador_inactivo:
            return False

        tiempo_actual = pygame.time.get_ticks()
        hizo_dano = False

        if self.tipo_patrulla == 1 and self.estado == "RETURN":
            hitbox_jugador = jugador.obtener_hitbox()
            hitbox_slime = self.obtener_hitbox()
            distancia_jugador = math.hypot(
                hitbox_jugador.centerx - hitbox_slime.centerx,
                hitbox_jugador.centery - hitbox_slime.centery,
            )
            if distancia_jugador <= self.distancia_deteccion:
                self.estado = "CHASE"
                self.camino_regreso = []
                self.indice_camino_regreso = 0
                self.indice_punto_regreso = None
                self.camino_patrulla = []
                self.indice_camino_patrulla = 0
            else:
                self._regresar_a_ruta(mapa)
                return False

        if self.tipo_patrulla == 1 and self.estado == "CHASE":
            hitbox_jugador = jugador.obtener_hitbox()
            hitbox_slime = self.obtener_hitbox()
            distancia_jugador = math.hypot(
                hitbox_jugador.centerx - hitbox_slime.centerx,
                hitbox_jugador.centery - hitbox_slime.centery,
            )

            if distancia_jugador > self.distancia_regreso:
                self._iniciar_regreso(mapa)
                self._regresar_a_ruta(mapa)
                return False

        if self.tipo_patrulla == 1 and self.estado == "PATROL":
            hitbox_jugador = jugador.obtener_hitbox()
            hitbox_slime = self.obtener_hitbox()
            distancia_jugador = math.hypot(
                hitbox_jugador.centerx - hitbox_slime.centerx,
                hitbox_jugador.centery - hitbox_slime.centery,
            )

            if distancia_jugador <= self.distancia_deteccion:
                self.estado = "CHASE"
            else:
                self._patrullar(mapa)
                return False

        hitbox_jugador = jugador.obtener_hitbox()
        hitbox_slime = self.obtener_hitbox()
        dx = hitbox_jugador.centerx - hitbox_slime.centerx
        dy = hitbox_jugador.centery - hitbox_slime.centery
        distancia = math.hypot(dx, dy)

        if distancia <= self.rango_ataque:
            self.camino_persecucion = []
            self.indice_camino_persecucion = 0

        if dx < 0:
            self.direccion = "Izquierda"
        elif dx > 0:
            self.direccion = "Derecha"

        if self.atacando:
            self.frame_index += 0.28

            if (
                not self.golpe_aplicado
                and self.golpe_inicio <= int(self.frame_index) <= self.golpe_fin
                and distancia <= self.rango_ataque
            ):
                self.golpe_aplicado = True
                hizo_dano = True

            if self.frame_index >= len(self.frames):
                self.frame_index = 0
                self.atacando = False
                self.tiempo_siguiente_ataque = (
                    tiempo_actual + const.TIEMPO_ENTRE_ATAQUES_SLIME
                )

            self._actualizar_imagen()
            return hizo_dano

        if (
            distancia <= self.rango_ataque
            and tiempo_actual >= self.tiempo_siguiente_ataque
        ):
            self.atacando = True
            self.frame_index = 0
            self.golpe_aplicado = False
            self._actualizar_imagen()
            return False

        if self.camino_persecucion:
            self._seguir_camino_persecucion(mapa)
            return False

        if distancia > 4:
            paso_x = 0
            paso_y = 0
            bloqueado = False

            if abs(dx) > 2:
                paso_x = self.velocidad if dx > 0 else -self.velocidad

            if abs(dy) > 2:
                paso_y = self.velocidad if dy > 0 else -self.velocidad

            if paso_x != 0:
                self.rect.x += paso_x
                if mapa.colisiona(self.obtener_hitbox()):
                    self.rect.x -= paso_x
                    bloqueado = True

            if paso_y != 0:
                self.rect.y += paso_y
                if mapa.colisiona(self.obtener_hitbox()):
                    self.rect.y -= paso_y
                    bloqueado = True

            if bloqueado:
                self.frames_sin_avanzar += 1
                if self.frames_sin_avanzar >= 12:
                    self.camino_persecucion = buscar_camino(
                        mapa,
                        self.rect.center,
                        hitbox_jugador.center,
                        self.hitbox_ancho,
                        self.hitbox_alto,
                        self.obtener_hitbox().centery - self.rect.centery,
                    )
                    self.indice_camino_persecucion = 0
                    self.frames_sin_avanzar = 0
            else:
                self.frames_sin_avanzar = 0

            self.frame_index = (
                self.frame_index + 0.12
            ) % self.frames_idle
        else:
            self.frame_index = (
                self.frame_index + 0.08
            ) % self.frames_idle

        self._actualizar_imagen()
        return False

    def _seguir_camino_persecucion(self, mapa):
        if self.indice_camino_persecucion >= len(self.camino_persecucion):
            self.camino_persecucion = []
            self.indice_camino_persecucion = 0
            return

        objetivo = self.camino_persecucion[self.indice_camino_persecucion]
        dx = objetivo[0] - self.rect.centerx
        dy = objetivo[1] - self.rect.centery
        distancia = math.hypot(dx, dy)

        if distancia <= self.velocidad:
            self.rect.center = objetivo
            self.indice_camino_persecucion += 1
            if self.indice_camino_persecucion >= len(self.camino_persecucion):
                self.camino_persecucion = []
                self.indice_camino_persecucion = 0
        elif distancia:
            paso_x = round(dx * self.velocidad / distancia)
            paso_y = round(dy * self.velocidad / distancia)
            if paso_x == 0 and paso_y == 0:
                paso_x = 1 if dx > 0 else -1 if dx < 0 else 0
                paso_y = 1 if dy > 0 else -1 if dy < 0 else 0

            posicion_anterior = self.rect.topleft
            self.rect.x += paso_x
            if mapa.colisiona(self.obtener_hitbox()):
                self.rect.x -= paso_x
            self.rect.y += paso_y
            if mapa.colisiona(self.obtener_hitbox()):
                self.rect.y -= paso_y

            if self.rect.topleft == posicion_anterior:
                self.camino_persecucion = []
                self.indice_camino_persecucion = 0
                self.frames_sin_avanzar = 12

        if dx < 0:
            self.direccion = "Izquierda"
        elif dx > 0:
            self.direccion = "Derecha"
        self.frame_index = (
            self.frame_index + 0.12
        ) % self.frames_idle
        self._actualizar_imagen()

    def _patrullar(self, mapa):
        if not self.puntos_patrulla:
            inicio_x, inicio_y = self.punto_inicial
            paso = self.velocidad_patrulla * self.sentido

            if self.eje_patrulla == "horizontal":
                self.rect.x += paso
                if mapa.colisiona(self.obtener_hitbox()):
                    self.rect.x -= paso
                    self.sentido *= -1
                elif self.rect.centerx >= inicio_x + self.distancia_patrulla:
                    self.sentido = -1
                elif self.rect.centerx <= inicio_x:
                    self.sentido = 1

            elif self.eje_patrulla == "vertical":
                self.rect.y += paso
                if mapa.colisiona(self.obtener_hitbox()):
                    self.rect.y -= paso
                    self.sentido *= -1
                elif self.rect.centery >= inicio_y + self.distancia_patrulla:
                    self.sentido = -1
                elif self.rect.centery <= inicio_y:
                    self.sentido = 1

            self.direccion = "Derecha" if self.sentido == 1 else "Izquierda"
            self.frame_index = (
                self.frame_index + 0.12
            ) % self.frames_idle
            self._actualizar_imagen()
            return

        if not self.camino_patrulla:
            objetivo = self.puntos_patrulla[self.indice_punto_patrulla]
            self.camino_patrulla = buscar_camino(
                mapa,
                self.rect.center,
                objetivo,
                self.hitbox_ancho,
                self.hitbox_alto,
                self.obtener_hitbox().centery - self.rect.centery,
            )
            self.indice_camino_patrulla = 0

            if not self.camino_patrulla:
                self.indice_punto_patrulla = (
                    self.indice_punto_patrulla + 1
                ) % len(self.puntos_patrulla)
                return

        objetivo = self.camino_patrulla[self.indice_camino_patrulla]
        if self._mover_hacia_punto(objetivo, mapa):
            self.indice_camino_patrulla += 1

            if self.indice_camino_patrulla >= len(self.camino_patrulla):
                self.camino_patrulla = []
                self.indice_camino_patrulla = 0
                self.indice_punto_patrulla = (
                    self.indice_punto_patrulla + 1
                ) % len(self.puntos_patrulla)

    def _mover_hacia_punto(self, objetivo, mapa):
        objetivo_x, objetivo_y = objetivo
        dx = objetivo_x - self.rect.centerx
        dy = objetivo_y - self.rect.centery
        distancia = math.hypot(dx, dy)

        if distancia <= self.velocidad_patrulla:
            self.rect.center = (objetivo_x, objetivo_y)
            llegado = True
        else:
            paso_x = round(dx * self.velocidad_patrulla / distancia)
            paso_y = round(dy * self.velocidad_patrulla / distancia)
            if paso_x == 0 and paso_y == 0:
                paso_x = 1 if dx > 0 else -1 if dx < 0 else 0
                paso_y = 1 if dy > 0 else -1 if dy < 0 else 0

            self.rect.x += paso_x
            if mapa.colisiona(self.obtener_hitbox()):
                self.rect.x -= paso_x
            self.rect.y += paso_y
            if mapa.colisiona(self.obtener_hitbox()):
                self.rect.y -= paso_y
            llegado = False

        if dx < 0:
            self.direccion = "Izquierda"
        elif dx > 0:
            self.direccion = "Derecha"
        self.frame_index = (
            self.frame_index + 0.12
        ) % self.frames_idle
        self._actualizar_imagen()
        return llegado

    def _iniciar_regreso(self, mapa):
        self.estado = "RETURN"
        self.atacando = False
        self.frame_index = 0
        self.camino_persecucion = []
        self.indice_camino_persecucion = 0
        self.camino_patrulla = []
        self.indice_camino_patrulla = 0
        self.frames_sin_avanzar = 0
        self.indice_punto_regreso = min(
            range(len(self.puntos_patrulla)),
            key=lambda indice: math.hypot(
                self.puntos_patrulla[indice][0] - self.rect.centerx,
                self.puntos_patrulla[indice][1] - self.rect.centery,
            ),
        )
        objetivo = self.puntos_patrulla[self.indice_punto_regreso]
        self.camino_regreso = buscar_camino(
            mapa,
            self.rect.center,
            objetivo,
            self.hitbox_ancho,
            self.hitbox_alto,
            self.obtener_hitbox().centery - self.rect.centery,
        )
        self.indice_camino_regreso = 0

    def _regresar_a_ruta(self, mapa):
        if not self.puntos_patrulla or self.indice_punto_regreso is None:
            self.estado = "PATROL"
            self.indice_punto_regreso = None
            return

        if self.indice_camino_regreso < len(self.camino_regreso):
            objetivo = self.camino_regreso[self.indice_camino_regreso]
            if self._mover_hacia_punto(objetivo, mapa):
                self.indice_camino_regreso += 1
            return

        if not self.camino_regreso or self.indice_camino_regreso >= len(
            self.camino_regreso
        ):
            self.indice_punto_patrulla = (
                self.indice_punto_regreso + 1
            ) % len(self.puntos_patrulla)
            self.estado = "PATROL"
            self.indice_punto_regreso = None
            self.camino_regreso = []
            self.indice_camino_regreso = 0

    def _mover_hacia_punto(self, objetivo, mapa):
        objetivo_x, objetivo_y = objetivo
        dx = objetivo_x - self.rect.centerx
        dy = objetivo_y - self.rect.centery
        distancia = math.hypot(dx, dy)

        if distancia <= self.velocidad_patrulla:
            self.rect.center = (objetivo_x, objetivo_y)
            llegado = True
        else:
            paso_x = round(dx * self.velocidad_patrulla / distancia)
            paso_y = round(dy * self.velocidad_patrulla / distancia)

            if paso_x == 0 and paso_y == 0:
                paso_x = 1 if dx > 0 else -1 if dx < 0 else 0
                paso_y = 1 if dy > 0 else -1 if dy < 0 else 0

            self.rect.x += paso_x
            if mapa.colisiona(self.obtener_hitbox()):
                self.rect.x -= paso_x

            self.rect.y += paso_y
            if mapa.colisiona(self.obtener_hitbox()):
                self.rect.y -= paso_y
            llegado = False

        if dx < 0:
            self.direccion = "Izquierda"
        elif dx > 0:
            self.direccion = "Derecha"

        self.frame_index = (
            self.frame_index + 0.12
        ) % self.frames_idle
        self._actualizar_imagen()
        return llegado

    def dibujar(self, interfaz, offset_x=0, offset_y=0):
        if not self.vivo:
            return

        interfaz.blit(
            self.image,
            (self.rect.x + offset_x, self.rect.y + offset_y)
        )

        barra_alto = 5
        vida_ratio = self.vida / self.vida_maxima
        x = self.rect.centerx - self.barra_ancho // 2 + offset_x
        y = self.rect.y + 6 + offset_y

        pygame.draw.rect(
            interfaz,
            (40, 20, 20),
            (x, y, self.barra_ancho, barra_alto)
        )
        pygame.draw.rect(
            interfaz,
            self.color_barra,
            (x, y, int(self.barra_ancho * vida_ratio), barra_alto)
        )


def crear_slimes(
    mapa,
    jugador,
    cantidad=const.CANTIDAD_SLIMES,
    tipo_fijo=None,
    se_divide=True,
    vida_maxima=None,
    tipo_patrulla=0,
    rutas_patrulla=None,
    cantidad_detectores=0,
):
    slimes = []
    tamano = mapa.tamano_tile()
    candidatos = []
    tipos = const.TIPOS_ENEMIGO

    for columna in range(1, mapa.map_width - 1):
        for fila in range(1, mapa.map_height - 1):
            x, y = mapa.posicion_en_tile(columna, fila)
            prueba = pygame.Rect(x - 16, y - 16, 32, 32)

            if mapa.colisiona(prueba):
                continue

            distancia_jugador = abs(x - jugador.rect.centerx) + abs(
                y - jugador.rect.centery
            )

            if distancia_jugador < tamano * 5:
                continue

            candidatos.append((x, y))

    if not candidatos:
        return slimes

    if len(candidatos) <= cantidad:
        posiciones = candidatos
    else:
        salto = len(candidatos) / cantidad
        posiciones = [
            candidatos[int(indice * salto)]
            for indice in range(cantidad)
        ]

    rutas_disponibles = [
        ruta for ruta in (rutas_patrulla or [])
        if ruta
    ]
    rutas_asignadas = []
    if rutas_disponibles:
        for indice in range(min(cantidad, len(candidatos))):
            ruta = rutas_disponibles[indice % len(rutas_disponibles)]
            punto_inicial = (
                indice // len(rutas_disponibles)
            ) % len(ruta)
            rutas_asignadas.append(
                ruta[punto_inicial:] + ruta[:punto_inicial]
            )
        posiciones = [ruta[0] for ruta in rutas_asignadas]

    for indice, posicion in enumerate(posiciones):
        tipo = tipo_fijo or tipos[indice % len(tipos)]["id"]
        puntos_ruta = None
        tipo_patrulla_enemigo = tipo_patrulla
        if rutas_asignadas:
            puntos_ruta = rutas_asignadas[indice]
            if cantidad_detectores:
                primer_detector = max(0, len(posiciones) - cantidad_detectores)
                tipo_patrulla_enemigo = (
                    1 if indice >= primer_detector else 2
                )

        slime = Slime(
            posicion[0],
            posicion[1],
            es_grande=True,
            tipo=tipo,
            se_divide=se_divide,
            vida_maxima=vida_maxima,
            tipo_patrulla=tipo_patrulla_enemigo,
            puntos_patrulla=puntos_ruta,
        )
        if puntos_ruta and mapa.colisiona(slime.obtener_hitbox()):
            posicion_segura = encontrar_punto_transitable(
                mapa,
                posicion,
                slime.hitbox_ancho,
                slime.hitbox_alto,
                slime.obtener_hitbox().centery - slime.rect.centery,
            )
            if posicion_segura is None:
                raise ValueError(
                    f"No hay una casilla transitable para el enemigo {tipo}."
                )
            slime.rect.center = posicion_segura
        slimes.append(slime)

    return slimes
