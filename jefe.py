import os

import pygame

import constantes as const
from navegacion import buscar_camino
from sprite_utils import dividir_tira


CARPETA_JEFE = os.path.join(os.path.dirname(__file__), "assets", "KingJefe")


# JEFE FINAL DEL NIVEL 4
class Golem:
    cache_caminar = None
    cache_ataque = None
    cache_muerte = None

    def __init__(self, x, y, puntos_patrulla=None):
        self._cargar_frames()

        self.frames_caminar = Golem.cache_caminar
        self.frames_ataque = Golem.cache_ataque
        self.frames_muerte = Golem.cache_muerte

        self.vida_maxima = const.VIDA_GOLEM
        self.vida = self.vida_maxima
        self.dano = const.DANO_GOLEM
        self.velocidad = const.VELOCIDAD_GOLEM
        self.rango_ataque = const.RANGO_ATAQUE_GOLEM
        self.hitbox_ancho = const.HITBOX_ANCHO_GOLEM
        self.hitbox_alto = const.HITBOX_ALTO_GOLEM
        self.barra_ancho = 110

        self.frame_index = 0
        self.image = self.frames_caminar[0]
        self.rect = self.image.get_rect(center=(x, y))

        self.vivo = True
        self.atacando = False
        self.muriendo = False
        self.direccion = "Izquierda"
        self.ultimo_ataque_recibido = -1
        self.tiempo_siguiente_ataque = 0
        self.golpe_aplicado = False
        self.puntos_patrulla = list(puntos_patrulla or [])
        self.indice_punto_patrulla = (
            1 if len(self.puntos_patrulla) > 1 else 0
        )
        self.indice_punto_regreso = None
        self.estado = "PATROL" if self.puntos_patrulla else "CHASE"
        self.distancia_deteccion = 220
        self.distancia_regreso = 360
        self.camino_persecucion = []
        self.indice_camino_persecucion = 0
        self.camino_regreso = []
        self.indice_camino_regreso = 0
        self.frames_sin_avanzar = 0

    @classmethod
    def _cargar_frames(cls):
        if cls.cache_caminar is not None:
            return

        ancho, alto = const.ANCHO_GOLEM, const.ALTO_GOLEM

        cls.cache_caminar = dividir_tira(
            os.path.join(CARPETA_JEFE, "Walk1.png"), ancho, alto
        )
        cls.cache_ataque = dividir_tira(
            os.path.join(CARPETA_JEFE, "Ataque1.png"), ancho, alto
        )
        cls.cache_muerte = dividir_tira(
            os.path.join(CARPETA_JEFE, "Died2.png"), ancho, alto
        )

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
        if not self.vivo or self.muriendo:
            return False

        if self.ultimo_ataque_recibido == ataque_id:
            return False

        self.ultimo_ataque_recibido = ataque_id
        self.vida = max(0, self.vida - dano)

        if self.vida == 0:
            self.muriendo = True
            self.frame_index = 0

        return True

    def dividir(self, mapa):
        # EL GOLEM NO SE DIVIDE, ES UN JEFE UNICO
        return []

    def _actualizar_imagen(self, frames):
        frame_actual = frames[int(self.frame_index) % len(frames)]

        if self.direccion == "Izquierda":
            self.image = pygame.transform.flip(frame_actual, True, False)
        else:
            self.image = frame_actual

    def actualizar(self, jugador, mapa):
        if self.muriendo:
            self.frame_index += 0.15
            if self.frame_index >= len(self.frames_muerte):
                self.frame_index = len(self.frames_muerte) - 1
                self.vivo = False
            self._actualizar_imagen(self.frames_muerte)
            return False

        if not self.vivo:
            return False

        jugador_inactivo = jugador.muerto or jugador.muriendo
        if self.puntos_patrulla and jugador_inactivo:
            if self.estado not in ("PATROL", "RETURN"):
                self._iniciar_regreso(mapa)
            if self.estado == "RETURN":
                self._regresar_a_ruta(mapa)
            else:
                self._patrullar(mapa)
            return False

        if jugador_inactivo:
            return False

        tiempo_actual = pygame.time.get_ticks()
        hitbox_jugador = jugador.obtener_hitbox()
        hitbox_golem = self.obtener_hitbox()
        dx = hitbox_jugador.centerx - hitbox_golem.centerx
        dy = hitbox_jugador.centery - hitbox_golem.centery
        distancia = (dx * dx + dy * dy) ** 0.5

        if self.puntos_patrulla and self.estado == "RETURN":
            if distancia <= self.distancia_deteccion:
                self.estado = "CHASE"
                self.camino_regreso = []
                self.indice_camino_regreso = 0
                self.indice_punto_regreso = None
            else:
                self._regresar_a_ruta(mapa)
                return False

        if self.puntos_patrulla and self.estado == "PATROL":
            if distancia <= self.distancia_deteccion:
                self.estado = "CHASE"
            else:
                self._patrullar(mapa)
                return False

        if (
            self.puntos_patrulla
            and self.estado == "CHASE"
            and distancia > self.distancia_regreso
        ):
            self._iniciar_regreso(mapa)
            self._regresar_a_ruta(mapa)
            return False

        if distancia <= self.rango_ataque:
            self.camino_persecucion = []
            self.indice_camino_persecucion = 0

        if dx < 0:
            self.direccion = "Izquierda"
        elif dx > 0:
            self.direccion = "Derecha"

        hizo_dano = False

        if self.atacando:
            self.frame_index += 0.2

            if (
                not self.golpe_aplicado
                and 3 <= int(self.frame_index) <= 5
                and distancia <= self.rango_ataque
            ):
                self.golpe_aplicado = True
                hizo_dano = True

            if self.frame_index >= len(self.frames_ataque):
                self.frame_index = 0
                self.atacando = False
                self.tiempo_siguiente_ataque = (
                    tiempo_actual + const.TIEMPO_ENTRE_ATAQUES_GOLEM
                )

            self._actualizar_imagen(self.frames_ataque)
            return hizo_dano

        if (
            distancia <= self.rango_ataque
            and tiempo_actual >= self.tiempo_siguiente_ataque
        ):
            self.atacando = True
            self.frame_index = 0
            self.golpe_aplicado = False
            self._actualizar_imagen(self.frames_ataque)
            return False

        if self.camino_persecucion:
            self._seguir_camino_persecucion(mapa)
            return False

        if distancia > 6:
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

            self.frame_index = (self.frame_index + 0.1) % len(self.frames_caminar)
        else:
            self.frame_index = (self.frame_index + 0.05) % len(self.frames_caminar)

        self._actualizar_imagen(self.frames_caminar)
        return False

    def _seguir_camino_persecucion(self, mapa):
        if self.indice_camino_persecucion >= len(self.camino_persecucion):
            self.camino_persecucion = []
            self.indice_camino_persecucion = 0
            return

        objetivo = self.camino_persecucion[self.indice_camino_persecucion]
        dx = objetivo[0] - self.rect.centerx
        dy = objetivo[1] - self.rect.centery
        distancia = (dx * dx + dy * dy) ** 0.5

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
            self.frame_index + 0.1
        ) % len(self.frames_caminar)
        self._actualizar_imagen(self.frames_caminar)

    def _iniciar_regreso(self, mapa):
        self.estado = "RETURN"
        self.atacando = False
        self.frame_index = 0
        self.camino_persecucion = []
        self.indice_camino_persecucion = 0
        self.frames_sin_avanzar = 0
        self.indice_punto_regreso = min(
            range(len(self.puntos_patrulla)),
            key=lambda indice: (
                (self.puntos_patrulla[indice][0] - self.rect.centerx) ** 2
                + (self.puntos_patrulla[indice][1] - self.rect.centery) ** 2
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
        if self.indice_punto_regreso is None:
            self.estado = "PATROL"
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
            self.indice_punto_regreso = None
            self.estado = "PATROL"
            self.camino_regreso = []
            self.indice_camino_regreso = 0

    def _patrullar(self, mapa):
        objetivo = self.puntos_patrulla[self.indice_punto_patrulla]
        if self._mover_hacia_punto(objetivo, mapa):
            self.indice_punto_patrulla = (
                self.indice_punto_patrulla + 1
            ) % len(self.puntos_patrulla)

    def _mover_hacia_punto(self, objetivo, mapa):
        dx = objetivo[0] - self.rect.centerx
        dy = objetivo[1] - self.rect.centery
        distancia = (dx * dx + dy * dy) ** 0.5

        if distancia <= self.velocidad:
            self.rect.center = objetivo
            llegado = True
        else:
            paso_x = round(dx * self.velocidad / distancia)
            paso_y = round(dy * self.velocidad / distancia)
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
            self.frame_index + 0.1
        ) % len(self.frames_caminar)
        self._actualizar_imagen(self.frames_caminar)
        return llegado

    def dibujar(self, interfaz, offset_x=0, offset_y=0):
        if not self.vivo and not self.muriendo:
            return

        interfaz.blit(self.image, (self.rect.x + offset_x, self.rect.y + offset_y))

        barra_alto = 7
        vida_ratio = max(0, self.vida) / self.vida_maxima
        x = self.rect.centerx - self.barra_ancho // 2 + offset_x
        y = self.rect.y - 14 + offset_y

        pygame.draw.rect(
            interfaz,
            (40, 20, 20),
            (x, y, self.barra_ancho, barra_alto)
        )
        pygame.draw.rect(
            interfaz,
            (200, 200, 220),
            (x, y, int(self.barra_ancho * vida_ratio), barra_alto)
        )


def crear_jefe(mapa, jugador, rutas_patrulla=None):
    if rutas_patrulla:
        ruta = rutas_patrulla[0]
        if ruta:
            return [Golem(ruta[0][0], ruta[0][1], ruta)]

    # BUSCA EL PUNTO MAS ALEJADO DEL JUGADOR PARA COLOCAR AL GOLEM
    # LA CAJA DE PRUEBA DEBE COINCIDIR CON EL HITBOX REAL DEL GOLEM
    # (desplazado hacia abajo del sprite), si no puede aparecer
    # encajado dentro de una pared y quedar atascado para siempre
    ancho_hitbox = const.HITBOX_ANCHO_GOLEM
    alto_hitbox = const.HITBOX_ALTO_GOLEM
    medio_alto_sprite = const.ALTO_GOLEM // 2

    mejor_posicion = None
    mejor_distancia = -1

    for columna in range(1, mapa.map_width - 1):
        for fila in range(1, mapa.map_height - 1):
            x, y = mapa.posicion_en_tile(columna, fila)
            prueba = pygame.Rect(
                x - ancho_hitbox // 2,
                y + medio_alto_sprite - alto_hitbox,
                ancho_hitbox,
                alto_hitbox
            )

            if mapa.colisiona(prueba):
                continue

            distancia = abs(x - jugador.rect.centerx) + abs(y - jugador.rect.centery)

            if distancia > mejor_distancia:
                mejor_distancia = distancia
                mejor_posicion = (x, y)

    if mejor_posicion is None:
        mejor_posicion = (jugador.rect.centerx + 200, jugador.rect.centery)

    return [Golem(mejor_posicion[0], mejor_posicion[1])]
