import pygame
import constantes as const
from sprite_utils import dividir_tira, dividir_tiras
from proyectiles import Proyectil


def _cortar_tira(sprite_sheet, ancho, alto, cantidad):
    # CORTA UNA HOJA DE SPRITES EN UNA SOLA FILA (usado por el Caballero, cuyas
    # hojas originales tienen todas las celdas del mismo ancho)
    frames = []
    for i in range(cantidad):
        frame = pygame.Surface((ancho, alto), pygame.SRCALPHA)
        frame.blit(sprite_sheet, (0, 0), (i * ancho, 0, ancho, alto))
        frames.append(frame)
    return frames


# CLASE PRINCIPAL DEL PERSONAJE
class Player:

    # TAMANIO COMUN DE CUADRO PARA TODOS LOS PERSONAJES (mismo hitbox/rect)
    ANCHO_FRAME = 100
    ALTO_FRAME = 64

    # CACHE DE CUADROS YA CARGADOS, COMPARTIDA ENTRE INSTANCIAS
    _cache_frames = {}

    def __init__(self, x, y, tipo="caballero"):
        self.tipo = tipo if tipo in ("caballero", "max", "mago") else "caballero"

        datos_frames = self._obtener_frames(self.tipo)

    # CARGAR LAS ANIMACIONES DEL PERSONAJE
        self.frames = datos_frames["frames"]
        self.correr_frames = datos_frames["correr_frames"]
        self.saltar_frames = datos_frames["saltar_frames"]
        self.attack_frames = datos_frames["attack_frames"]
        self.drinking_frames = datos_frames["drinking_frames"]
        self.dying_frames = datos_frames["dying_frames"]
        self.shield_frames = datos_frames["shield_frames"]
        self.arco_frames = datos_frames["arco_frames"]

        self.frame_index = 0
        self.attack_frame_index = 0
        self.drinking_frame_index = 0
        self.dying_frame_index = 0
        self.shield_frame_index = 0
        self.disparo_frame_index = 0
        self.salto_frame_index = 0

        self.image = self.frames[self.frame_index]
        self.rect = self.image.get_rect(center=(x, y))
        self.velocidad = const.VELOCIDAD
        self.ataque = 10
        self.velocidad_ataque = 1
        self.vida_maxima = const.VIDA_MAXIMA
        self.nivel_experiencia = 1
        self.experiencia = 0
        self.experiencia_requerida = 100
        self.oro = 0
        self.plata = 0
        self.diamantes = 0
        self.inmune = False
        self.niveles_mejora = {
            "dano": 0,
            "velocidad": 0,
            "vida": 0,
        }
        self.pociones = {
            "roja": 0,
            "azul": 0,
            "verde": 0,
            "amarilla": 0,
        }
        self.velocidad_pocion_hasta = 0
        self.dano_pocion_hasta = 0

        self.atacando = False
        self.bebiendo = False
        self.defendiendo = False
        self.muriendo = False
        self.muerto = False
        self.disparando = False
        self.corriendo = False
        self.saltando = False

        self.vida = self.vida_maxima
        self.direccion = "Derecha"
        self.ataque_id = 0
        self.disparo_id = 0
        self.proyectil_generado = False
        self.proyectil_arco_generado = False
        self.invulnerable_hasta = 0
        self.salto_disponible_en = 0
        self.spawn_x = x
        self.spawn_y = y

        # EL CABALLERO Y MAX PUEDEN DISPARAR CON ARCO COMO ATAQUE SECUNDARIO
        self.puede_disparar_arco = (
            self.tipo in ("caballero", "max") and self.arco_frames is not None
        )
        # EL MAGO ATACA SIEMPRE A DISTANCIA CON SU ATAQUE PRINCIPAL
        self.es_atacante_a_distancia = self.tipo == "mago"

    # =====================================================
    # CARGA DE CUADROS SEGUN EL PERSONAJE ELEGIDO
    # =====================================================

    @classmethod
    def _obtener_frames(cls, tipo):
        if tipo not in cls._cache_frames:
            if tipo == "max":
                cls._cache_frames[tipo] = cls._cargar_frames_max()
            elif tipo == "mago":
                cls._cache_frames[tipo] = cls._cargar_frames_mago()
            else:
                cls._cache_frames[tipo] = cls._cargar_frames_caballero()

        return cls._cache_frames[tipo]

    @classmethod
    def _cargar_frames_caballero(cls):
        # SPRITES ORIGINALES DEL CABALLERO (hojas de celdas de ancho fijo)
        carpeta = "assets/sprites/"
        ancho, alto = cls.ANCHO_FRAME, cls.ALTO_FRAME

        sprite_sheet = pygame.image.load(carpeta + "Walking_KG_1.png").convert_alpha()
        correr_sheet = pygame.image.load(carpeta + "Walking_KG_2.png").convert_alpha()
        attack_sprite_sheet = pygame.image.load(carpeta + "Attack_KG_2.png").convert_alpha()
        drinking_sprite_sheet = pygame.image.load(carpeta + "Drinking_KG_1.png").convert_alpha()
        dying_sprite_sheet = pygame.image.load(carpeta + "Dying_KG_1.png").convert_alpha()
        shield_sprite_sheet = pygame.image.load(carpeta + "Shield_Up_KG_1.png").convert_alpha()

        return {
            "frames": _cortar_tira(sprite_sheet, ancho, alto, 7),
            "correr_frames": _cortar_tira(correr_sheet, ancho, alto, 7),
            "attack_frames": _cortar_tira(attack_sprite_sheet, ancho, alto, 6),
            "drinking_frames": _cortar_tira(drinking_sprite_sheet, ancho, alto, 7),
            "dying_frames": _cortar_tira(dying_sprite_sheet, ancho, alto, 5),
            "shield_frames": _cortar_tira(shield_sprite_sheet, ancho, alto, 7),
            # SALTO: tira nueva, poses del caballero saltando con la espada en alto
            "saltar_frames": dividir_tira(carpeta + "WalkingJump.png", ancho, alto),
            # ARCO: primero se acerca/apunta (WalkingArco1) y luego tensa y dispara (WalkingArco)
            "arco_frames": dividir_tiras(
                ancho, alto,
                carpeta + "WalkingArco1.png",
                carpeta + "WalkingArco.png",
            ),
        }

    @classmethod
    def _cargar_frames_max(cls):
        # PERSONAJE MAX: espadachin veloz con arco a distancia (carpeta charactersNew)
        carpeta = "assets/charactersNew/"
        ancho, alto = cls.ANCHO_FRAME, cls.ALTO_FRAME

        return {
            "frames": dividir_tira(carpeta + "MaxCaminar.png", ancho, alto),
            "correr_frames": dividir_tira(carpeta + "MaxCorrer.png", ancho, alto),
            "saltar_frames": dividir_tira(carpeta + "MaxSaltar.png", ancho, alto),
            "attack_frames": dividir_tira(carpeta + "MaxAttk.png", ancho, alto),
            "shield_frames": dividir_tira(carpeta + "MaxEscudo.png", ancho, alto),
            "dying_frames": dividir_tira(carpeta + "MaxDied.png", ancho, alto),
            "drinking_frames": dividir_tira(carpeta + "MaxCuracion.png", ancho, alto),
            # ARCO: se acerca (WalkingArcoMax2), tensa y dispara (WalkingArcoMax1)
            # y remata con un disparo en salto (WalkingArcoMaxJump)
            "arco_frames": dividir_tiras(
                ancho, alto,
                carpeta + "WalkingArcoMax2.png",
                carpeta + "WalkingArcoMax1.png",
                carpeta + "WalkingArcoMaxJump.png",
            ),
        }

    @classmethod
    def _cargar_frames_mago(cls):
        # PERSONAJE MAGO: hechicero que solo ataca a distancia (carpeta charactersNew)
        carpeta = "assets/charactersNew/"
        ancho, alto = cls.ANCHO_FRAME, cls.ALTO_FRAME

        return {
            "frames": dividir_tira(carpeta + "MagoCaminar.png", ancho, alto),
            "correr_frames": dividir_tira(carpeta + "MagoCorrer.png", ancho, alto),
            "saltar_frames": dividir_tira(carpeta + "MagoSaltar.png", ancho, alto),
            "shield_frames": dividir_tira(carpeta + "MagoEscudo.png", ancho, alto),
            "dying_frames": dividir_tira(carpeta + "MagoDied.png", ancho, alto),
            "drinking_frames": dividir_tira(carpeta + "MagoCuracion.png", ancho, alto),
            # ATAQUE MAGICO: combina las 3 variantes de color de la hechiceria
            "attack_frames": dividir_tiras(
                ancho, alto,
                carpeta + "MagoAttAmarillo.png",
                carpeta + "MagoAttNaranja.png",
                carpeta + "MagoAttMorado.png",
            ),
            "arco_frames": None,
        }

    # =====================================================
    # ACCIONES DEL JUGADOR
    # =====================================================

    def atacar(self):
        # INICIAR LA ANIMACION Y EL ATAQUE (espada para Caballero/Max, magia para Mago)
        if (
            not self.atacando
            and not self.bebiendo
            and not self.defendiendo
            and not self.muriendo
            and not self.muerto
            and not self.disparando
            and not self.saltando
        ):
            self.atacando = True
            self.attack_frame_index = 0
            self.ataque_id += 1
            self.proyectil_generado = False
        dano = self.ataque
        return dano

    def disparar_arco(self):
        # ATAQUE SECUNDARIO CON ARCO (Caballero y Max)
        if not self.puede_disparar_arco:
            return

        if (
            not self.atacando
            and not self.bebiendo
            and not self.defendiendo
            and not self.muriendo
            and not self.muerto
            and not self.disparando
            and not self.saltando
        ):
            self.disparando = True
            self.disparo_frame_index = 0
            self.disparo_id += 1
            self.proyectil_arco_generado = False

    def saltar(self):
        # ESQUIVA/SALTO: avanza una pequeña distancia en la direccion actual
        # mientras reproduce la animacion de salto, con invulnerabilidad breve
        tiempo_actual = pygame.time.get_ticks()

        if (
            self.atacando
            or self.bebiendo
            or self.defendiendo
            or self.muriendo
            or self.muerto
            or self.disparando
            or self.saltando
            or tiempo_actual < self.salto_disponible_en
        ):
            return

        self.saltando = True
        self.salto_frame_index = 0
        self.salto_disponible_en = tiempo_actual + const.ENFRIAMIENTO_SALTO
        self.invulnerable_hasta = max(
            self.invulnerable_hasta,
            tiempo_actual + const.TIEMPO_INVULNERABLE_SALTO
        )

    def ganar_experiencia(self, cantidad):
        if cantidad <= 0:
            raise ValueError("La experiencia ganada debe ser positiva.")

        self.experiencia += cantidad
        while self.experiencia >= self.experiencia_requerida:
            self.experiencia -= self.experiencia_requerida
            self.nivel_experiencia += 1
            self.experiencia_requerida = (
                100 + (self.nivel_experiencia - 1) * 50
            )

    def obtener_hitbox_ataque(self):
        hitbox = self.obtener_hitbox()
        alcance = 38

        if self.direccion == "Izquierda":
            return pygame.Rect(
                hitbox.left - alcance,
                hitbox.y - 6,
                alcance + 12,
                hitbox.height + 12
            )

        return pygame.Rect(
            hitbox.right - 12,
            hitbox.y - 6,
            alcance + 12,
            hitbox.height + 12
        )

    def golpe_activo(self):
        # VENTANA DE GOLPE CUERPO A CUERPO (no se usa si el ataque es a distancia)
        return (
            self.atacando
            and not self.es_atacante_a_distancia
            and 2 <= int(self.attack_frame_index) <= 4
        )

    def ventana_disparo(self):
        # DEVUELVE True UNA SOLA VEZ POR ATAQUE, CUANDO EL MAGO DEBE LANZAR SU MAGIA
        total = len(self.attack_frames)
        inicio = max(1, int(total * 0.4))
        fin = max(inicio, int(total * 0.75))

        if (
            self.es_atacante_a_distancia
            and self.atacando
            and not self.proyectil_generado
            and inicio <= int(self.attack_frame_index) <= fin
        ):
            self.proyectil_generado = True
            return True
        return False

    def ventana_disparo_arco(self):
        # DEVUELVE True UNA SOLA VEZ POR DISPARO, CUANDO SE DEBE SOLTAR LA FLECHA
        # (ventana relativa al final de la secuencia, donde aparece la flecha)
        total = len(self.arco_frames) if self.arco_frames else 0
        inicio = max(1, int(total * 0.55))
        fin = max(inicio, int(total * 0.8))

        if (
            self.disparando
            and not self.proyectil_arco_generado
            and inicio <= int(self.disparo_frame_index) <= fin
        ):
            self.proyectil_arco_generado = True
            return True
        return False

    def _punto_disparo(self):
        hitbox = self.obtener_hitbox()
        y = hitbox.centery - 4
        x = hitbox.right if self.direccion == "Derecha" else hitbox.left
        return x, y

    def crear_proyectil_magia(self):
        x, y = self._punto_disparo()
        return Proyectil(
            x, y,
            self.direccion,
            velocidad=7,
            dano=self.obtener_dano(),
            color=(255, 185, 0),
            ancho=16,
            alto=12,
            alcance=520,
            forma="llama"
        )

    def crear_flecha(self):
        x, y = self._punto_disparo()
        return Proyectil(
            x, y,
            self.direccion,
            velocidad=10,
            dano=self.obtener_dano(),
            color=(150, 110, 60),
            ancho=18,
            alto=4,
            alcance=620
        )

    def alzar_escudo(self):
        if (
            not self.bebiendo
            and not self.muriendo
            and not self.muerto
            and not self.disparando
            and not self.saltando
        ):
            self.atacando = False
            self.defendiendo = True
            self.shield_frame_index = 0

    def bajar_escudo(self):
        if not self.defendiendo:
            return
        self.defendiendo = False
        self.actualizar_imagen(self.frames[int(self.frame_index)])

    def beber(self):
        # CURAR AL PERSONAJE Y REPRODUCIR LA ANIMACION DE BEBER
        if (
            self.vida > 0
            and not self.atacando
            and not self.defendiendo
            and not self.muriendo
            and not self.muerto
            and not self.disparando
            and not self.saltando
        ):
            self.vida = min(
                self.vida_maxima,
                self.vida + const.CURACION_BEBIDA
            )
            self.bebiendo = True
            self.drinking_frame_index = 0

    def usar_pocion(self, tipo):
        if self.pociones.get(tipo, 0) <= 0 or self.muerto or self.muriendo:
            return False

        tiempo_actual = pygame.time.get_ticks()
        if tipo == "roja":
            self.vida = min(self.vida_maxima, self.vida + 50)
        elif tipo == "azul":
            self.invulnerable_hasta = max(
                self.invulnerable_hasta,
                tiempo_actual + 8000,
            )
        elif tipo == "verde":
            self.velocidad_pocion_hasta = tiempo_actual + 8000
        elif tipo == "amarilla":
            self.dano_pocion_hasta = tiempo_actual + 8000
        else:
            return False

        self.pociones[tipo] -= 1
        return True

    def obtener_dano(self):
        if pygame.time.get_ticks() < self.dano_pocion_hasta:
            return self.ataque * 2
        return self.ataque

    def obtener_hitbox(self):
        return pygame.Rect(
            self.rect.centerx - 14,
            self.rect.bottom - 32,
            28,
            24
        )

    def reescalar_posicion(self, factor):
        self.rect.x = int(self.rect.x * factor)
        self.rect.y = int(self.rect.y * factor)
        self.spawn_x = int(self.spawn_x * factor)
        self.spawn_y = int(self.spawn_y * factor)

    def reaparecer(self, x=None, y=None):
        # VOLVER AL PUNTO DE INICIO CON LA VIDA LLENA
        if x is not None:
            self.spawn_x = x
        if y is not None:
            self.spawn_y = y

        self.rect.center = (self.spawn_x, self.spawn_y)
        self.vida = self.vida_maxima
        self.muerto = False
        self.muriendo = False
        self.atacando = False
        self.bebiendo = False
        self.defendiendo = False
        self.disparando = False
        self.corriendo = False
        self.saltando = False
        self.frame_index = 0
        self.attack_frame_index = 0
        self.drinking_frame_index = 0
        self.dying_frame_index = 0
        self.shield_frame_index = 0
        self.disparo_frame_index = 0
        self.salto_frame_index = 0
        self.direccion = "Derecha"
        self.invulnerable_hasta = (
            pygame.time.get_ticks() + const.TIEMPO_INVULNERABLE
        )
        self.actualizar_imagen(self.frames[int(self.frame_index)])

    def recibir_dano(self, dano, ignorar_escudo=False):
        # RESTAR VIDA Y COMENZAR LA ANIMACION DE MUERTE
        if self.muerto or self.muriendo:
            return False

        if self.inmune:
            return False

        if self.defendiendo and not ignorar_escudo:
            return False

        tiempo_actual = pygame.time.get_ticks()

        if tiempo_actual < self.invulnerable_hasta:
            return False

        self.vida = max(0, self.vida - dano)
        self.invulnerable_hasta = tiempo_actual + const.TIEMPO_INVULNERABLE

        if self.vida == 0:
            self.muriendo = True
            self.dying_frame_index = 0

        return True

    def actualizar_imagen(self, frame_actual):
        if self.direccion == "Izquierda":
            self.image = pygame.transform.flip(frame_actual, True, False)
        else:
            self.image = frame_actual

    def actualizar(self, mapa=None):
        # ACTUALIZAR LA ANIMACION DE SALTO, ATAQUE, DISPARO, BEBIDA O MUERTE
        if self.muerto:
            return

        if self.muriendo:
            self.dying_frame_index += 0.2
            if self.dying_frame_index >= len(self.dying_frames):
                self.dying_frame_index = len(self.dying_frames) - 1
                self.muerto = True
            self.actualizar_imagen(self.dying_frames[int(self.dying_frame_index)])
            return

        if self.saltando:
            desplazamiento = (
                const.VELOCIDAD_SALTO if self.direccion == "Derecha"
                else -const.VELOCIDAD_SALTO
            )

            self.rect.x += desplazamiento
            if mapa is not None and mapa.colisiona(self.obtener_hitbox()):
                self.rect.x -= desplazamiento

            self.salto_frame_index += 0.5
            if self.salto_frame_index >= len(self.saltar_frames):
                self.salto_frame_index = 0
                self.saltando = False
                self.actualizar_imagen(self.frames[int(self.frame_index)])
                return

            self.actualizar_imagen(self.saltar_frames[int(self.salto_frame_index)])
            return

        if self.bebiendo:
            self.drinking_frame_index += 0.35
            if self.drinking_frame_index >= len(self.drinking_frames):
                self.bebiendo = False
                self.actualizar_imagen(self.frames[int(self.frame_index)])
                return
            self.actualizar_imagen(self.drinking_frames[int(self.drinking_frame_index)])
            return

        if self.defendiendo:
            if self.shield_frame_index < len(self.shield_frames) - 1:
                self.shield_frame_index += 0.28
                if self.shield_frame_index > len(self.shield_frames) - 1:
                    self.shield_frame_index = len(self.shield_frames) - 1
            self.actualizar_imagen(self.shield_frames[int(self.shield_frame_index)])
            return

        if self.disparando:
            self.disparo_frame_index += 0.3
            if self.disparo_frame_index >= len(self.arco_frames):
                self.disparo_frame_index = 0
                self.disparando = False
                self.actualizar_imagen(self.frames[int(self.frame_index)])
                return
            self.actualizar_imagen(self.arco_frames[int(self.disparo_frame_index)])
            return

        if not self.atacando:
            return

        self.attack_frame_index += 0.35
        if self.attack_frame_index >= len(self.attack_frames):
            self.attack_frame_index = 0
            self.atacando = False
            frame_actual = self.frames[int(self.frame_index)]
            self.actualizar_imagen(frame_actual)
            return

        frame_actual = self.attack_frames[int(self.attack_frame_index)]
        self.actualizar_imagen(frame_actual)

    def movimiento(self, delta_x, delta_y, mapa=None, corriendo=False):
        # MOVER Y ANIMAR AL PERSONAJE
        if (
            self.muriendo
            or self.muerto
            or self.bebiendo
            or self.defendiendo
            or self.disparando
            or self.saltando
        ):
            return

        if mapa is not None:
            if delta_x != 0:
                self.rect.x += delta_x
                if mapa.colisiona(self.obtener_hitbox()):
                    self.rect.x -= delta_x
            if delta_y != 0:
                self.rect.y += delta_y
                if mapa.colisiona(self.obtener_hitbox()):
                    self.rect.y -= delta_y
        else:
            self.rect.x += delta_x
            self.rect.y += delta_y

        self.corriendo = bool(corriendo) and (delta_x != 0 or delta_y != 0)
        tira_frames = self.correr_frames if self.corriendo else self.frames
        frame_actual = tira_frames[int(self.frame_index) % len(tira_frames)]

        # Animar personaje solo al momento de moverse
        if delta_x != 0 or delta_y != 0:
            self.frame_index += 0.3 if self.corriendo else 0.2

            if self.frame_index >= len(tira_frames):
                self.frame_index = 0
            frame_actual = tira_frames[int(self.frame_index)]

            # Determinar direccion del personaje
            if delta_x < 0:
                self.direccion = "Izquierda"
            elif delta_x > 0:
                self.direccion = "Derecha"

        # Aplicar flip a la direccion izquierda
        if self.direccion == "Izquierda":
            self.image = pygame.transform.flip(frame_actual, True, False)
        else:
            self.image = frame_actual

    def dibujar(self, interfaz, offset_x=0, offset_y=0):
        interfaz.blit(self.image, (self.rect.x + offset_x, self.rect.y + offset_y))
