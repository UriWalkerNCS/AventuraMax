import os
import random

import pygame


class Cofre:
    IMAGENES = {
        "madera": "CofreMadera.png",
        "plata": "CofrePlata.png",
        "oro": "CofreOro.png",
    }
    VIDA_MAXIMA = {
        "madera": 40,
        "plata": 60,
        "oro": 80,
    }
    _cache_imagenes = {}

    def __init__(self, tipo, x, y, escala=1):
        if tipo not in self.IMAGENES:
            raise ValueError(f"Tipo de cofre desconocido: {tipo}")

        self.tipo = tipo
        self.vida_maxima = self.VIDA_MAXIMA[tipo]
        self.vida = self.vida_maxima
        self.vivo = True
        self.ultimo_golpe = None
        self.escala = escala

        if tipo not in self._cache_imagenes:
            ruta = os.path.join(
                os.path.dirname(__file__),
                "assets",
                "Objetos",
                self.IMAGENES[tipo],
            )
            self._cache_imagenes[tipo] = pygame.image.load(ruta).convert_alpha()

        self.imagen_original = self._cache_imagenes[tipo]
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(center=(round(x), round(y)))

    def _escalar_imagen(self):
        ancho = max(1, round(self.imagen_original.get_width() * self.escala))
        alto = max(1, round(self.imagen_original.get_height() * self.escala))
        return pygame.transform.smoothscale(
            self.imagen_original,
            (ancho, alto),
        )

    def recibir_dano(self, dano, golpe_id):
        if not self.vivo or self.ultimo_golpe == golpe_id:
            return False

        self.ultimo_golpe = golpe_id
        self.vida = max(0, self.vida - dano)
        if self.vida == 0:
            self.vivo = False
            return True
        return False

    def reescalar_posicion(self, factor):
        centro = (
            round(self.rect.centerx * factor),
            round(self.rect.centery * factor),
        )
        self.escala *= factor
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(center=centro)

    def dibujar(self, superficie, offset_x=0, offset_y=0):
        if not self.vivo:
            return

        destino = self.rect.move(offset_x, offset_y)
        superficie.blit(self.imagen, destino)

        if self.vida < self.vida_maxima:
            barra = pygame.Rect(destino.x, destino.y - 8, destino.width, 5)
            pygame.draw.rect(superficie, (55, 25, 25), barra)
            barra.width = round(
                destino.width * self.vida / self.vida_maxima
            )
            pygame.draw.rect(superficie, (220, 55, 45), barra)


class ObjetoRompible:
    IMAGENES = {
        "caja": "Caja.png",
        "barril": "Barril.png",
    }
    _cache_imagenes = {}

    def __init__(self, tipo, x, y, escala=1):
        if tipo not in self.IMAGENES:
            raise ValueError(f"Tipo de objeto desconocido: {tipo}")

        self.tipo = tipo
        self.vida_maxima = 35 if tipo == "caja" else 45
        self.vida = self.vida_maxima
        self.vivo = True
        self.ultimo_golpe = None
        self.escala = escala * 0.65

        if tipo not in self._cache_imagenes:
            ruta = os.path.join(
                os.path.dirname(__file__),
                "assets",
                "Objetos",
                self.IMAGENES[tipo],
            )
            self._cache_imagenes[tipo] = pygame.image.load(ruta).convert_alpha()

        self.imagen_original = self._cache_imagenes[tipo]
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(center=(round(x), round(y)))
        self.colision = pygame.Rect(
            0,
            0,
            max(16, round(self.rect.width * 0.72)),
            max(14, round(self.rect.height * 0.42)),
        )
        self.colision.midbottom = self.rect.midbottom

    def _escalar_imagen(self):
        ancho = max(1, round(self.imagen_original.get_width() * self.escala))
        alto = max(1, round(self.imagen_original.get_height() * self.escala))
        return pygame.transform.smoothscale(
            self.imagen_original,
            (ancho, alto),
        )

    def recibir_dano(self, dano, golpe_id):
        if not self.vivo or self.ultimo_golpe == golpe_id:
            return False

        self.ultimo_golpe = golpe_id
        self.vida = max(0, self.vida - dano)
        if self.vida == 0:
            self.vivo = False
            return True
        return False

    def reescalar_posicion(self, factor):
        centro = (
            round(self.rect.centerx * factor),
            round(self.rect.centery * factor),
        )
        self.escala *= factor
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(center=centro)
        self.colision.size = (
            max(16, round(self.rect.width * 0.72)),
            max(14, round(self.rect.height * 0.42)),
        )
        self.colision.midbottom = self.rect.midbottom

    def dibujar(self, superficie, offset_x=0, offset_y=0):
        if not self.vivo:
            return

        destino = self.rect.move(offset_x, offset_y)
        superficie.blit(self.imagen, destino)
        if self.vida < self.vida_maxima:
            barra = pygame.Rect(destino.x, destino.y - 7, destino.width, 4)
            pygame.draw.rect(superficie, (55, 25, 25), barra)
            barra.width = round(
                destino.width * self.vida / self.vida_maxima
            )
            pygame.draw.rect(superficie, (220, 55, 45), barra)


class PuertaNivel:
    _imagen_original = None

    def __init__(self, x, y, tamano_tile):
        if self.__class__._imagen_original is None:
            ruta = os.path.join(
                os.path.dirname(__file__),
                "assets",
                "Objetos",
                "puerta.png",
            )
            self.__class__._imagen_original = pygame.image.load(
                ruta
            ).convert_alpha()

        self.tamano_tile = tamano_tile
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(midright=(round(x), round(y)))
        self.rango_interaccion = max(48, round(tamano_tile * 3))
        self.abierta = False

    def _escalar_imagen(self):
        alto = max(1, round(self.tamano_tile * 3.2))
        ancho = max(
            1,
            round(
                self.__class__._imagen_original.get_width()
                * alto
                / self.__class__._imagen_original.get_height()
            ),
        )
        return pygame.transform.smoothscale(
            self.__class__._imagen_original,
            (ancho, alto),
        )

    def reescalar_posicion(self, factor):
        centro = (
            round(self.rect.centerx * factor),
            round(self.rect.centery * factor),
        )
        self.tamano_tile = max(1, round(self.tamano_tile * factor))
        self.rango_interaccion = max(
            48,
            round(self.tamano_tile * 3),
        )
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(center=centro)

    def abrir(self):
        self.abierta = True

    def dibujar(self, superficie, offset_x=0, offset_y=0):
        if not self.abierta:
            superficie.blit(self.imagen, self.rect.move(offset_x, offset_y))


class CapsulaRescate:
    ARCHIVOS = {
        "max": os.path.join("Capturados", "Max.png"),
        "mago": os.path.join("Capturados", "Mago.png"),
    }
    _cache_imagenes = {}
    VIDA_MAXIMA = 60

    def __init__(self, personaje, x, y, tamano_tile):
        if personaje not in self.ARCHIVOS:
            raise ValueError(f"Personaje de rescate desconocido: {personaje}")

        self.personaje = personaje
        self.tamano_tile = tamano_tile
        self.vida_maxima = self.VIDA_MAXIMA
        self.vida = self.vida_maxima
        self.rota = False
        self.ultimo_golpe = None

        if personaje not in self._cache_imagenes:
            ruta = os.path.join(
                os.path.dirname(__file__),
                "assets",
                self.ARCHIVOS[personaje],
            )
            self._cache_imagenes[personaje] = pygame.image.load(
                ruta
            ).convert_alpha()

        self.imagen_original = self._cache_imagenes[personaje]
        self.imagen = self._escalar_imagen()
        self.colocar_en(x, y)

    def _escalar_imagen(self):
        alto = max(1, round(self.tamano_tile * 5))
        ancho = max(
            1,
            round(
                self.imagen_original.get_width()
                * alto
                / self.imagen_original.get_height()
            ),
        )
        return pygame.transform.smoothscale(
            self.imagen_original,
            (ancho, alto),
        )

    def _crear_hitbox(self):
        return self.rect.inflate(
            -max(1, self.tamano_tile // 2),
            -max(1, self.tamano_tile),
        )

    def colocar_en(self, x, y):
        self.rect = self.imagen.get_rect(midbottom=(round(x), round(y)))
        self.colision = self._crear_hitbox()

    def recibir_dano(self, dano, golpe_id):
        if self.rota or self.ultimo_golpe == golpe_id:
            return False

        self.ultimo_golpe = golpe_id
        self.vida = max(0, self.vida - dano)
        if self.vida == 0:
            self.rota = True
            return True
        return False

    def reescalar_posicion(self, factor):
        centro = (
            round(self.rect.centerx * factor),
            round(self.rect.centery * factor),
        )
        self.tamano_tile = max(1, round(self.tamano_tile * factor))
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(center=centro)
        self.colision = self._crear_hitbox()

    def dibujar(self, superficie, offset_x=0, offset_y=0):
        if self.rota:
            return

        destino = self.rect.move(offset_x, offset_y)
        superficie.blit(self.imagen, destino)
        barra = pygame.Rect(destino.x, destino.y - 7, destino.width, 4)
        pygame.draw.rect(superficie, (55, 25, 25), barra)
        barra.width = round(destino.width * self.vida / self.vida_maxima)
        pygame.draw.rect(superficie, (220, 55, 45), barra)


class MonedaTirada:
    ARCHIVOS = {
        "oro": "MonedaOro.png",
        "plata": "MonedaaPlata.png",
        "diamantes": "Diamante.png",
        "experiencia": "Experiencia.png",
        "llave": "llave.png",
    }
    _cache_imagenes = {}
    _fuente_experiencia = None

    def __init__(
        self,
        tipo,
        x,
        suelo_y,
        escala=1,
        desplazamiento_x=0,
        direccion=1,
        limites=None,
        cantidad=1,
    ):
        if tipo not in self.ARCHIVOS:
            raise ValueError(f"Tipo de moneda desconocido: {tipo}")

        self.tipo = tipo
        self.cantidad = cantidad
        self.escala = escala
        if tipo not in self._cache_imagenes:
            ruta = os.path.join(
                os.path.dirname(__file__),
                "assets",
                "Objetos",
                self.ARCHIVOS[tipo],
            )
            self._cache_imagenes[tipo] = pygame.image.load(ruta).convert_alpha()

        self.imagen_original = self._cache_imagenes[tipo]
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(
            center=(
                round(x + desplazamiento_x),
                round(suelo_y - 10 * escala),
            )
        )
        self.limites = limites.copy() if limites is not None else None
        if self.limites is not None:
            self.rect.clamp_ip(self.limites)
        self.suelo_y = round(suelo_y)
        if self.limites is not None:
            self.suelo_y = min(self.suelo_y, self.limites.bottom)
            self.suelo_y = max(self.suelo_y, self.limites.top + self.rect.height)
        self.velocidad_x = random.uniform(1.6, 2.0) * escala * direccion
        self.velocidad_y = random.uniform(-7.5, -5.5) * escala
        self.gravedad = 0.42 * escala
        self.pasos = 0
        self.en_suelo = False

    def _escalar_imagen(self):
        if self.tipo == "llave":
            ancho = max(1, round(24 * self.escala))
            alto = max(1, round(36 * self.escala))
        else:
            ancho = max(1, round(28 * self.escala))
            alto = max(1, round(28 * self.escala))
        return pygame.transform.smoothscale(
            self.imagen_original,
            (ancho, alto),
        )

    def actualizar(self):
        if self.en_suelo:
            return

        self.rect.x += round(self.velocidad_x)
        self.rect.y += round(self.velocidad_y)
        if self.limites is not None:
            x_anterior = self.rect.x
            self.rect.clamp_ip(self.limites)
            if self.rect.x != x_anterior:
                self.velocidad_x = 0
        self.velocidad_y += self.gravedad
        self.velocidad_x *= 0.96
        self.pasos += 1

        if self.pasos >= 60 or self.rect.bottom >= self.suelo_y:
            self.rect.bottom = self.suelo_y
            self.velocidad_x = 0
            self.velocidad_y = 0
            self.en_suelo = True

    def reescalar_posicion(self, factor):
        centro = (
            round(self.rect.centerx * factor),
            round(self.rect.centery * factor),
        )
        self.escala *= factor
        self.suelo_y = round(self.suelo_y * factor)
        if self.limites is not None:
            self.limites = pygame.Rect(
                round(self.limites.x * factor),
                round(self.limites.y * factor),
                max(1, round(self.limites.width * factor)),
                max(1, round(self.limites.height * factor)),
            )
        self.imagen = self._escalar_imagen()
        self.rect = self.imagen.get_rect(center=centro)
        if self.limites is not None:
            self.rect.clamp_ip(self.limites)
            self.suelo_y = min(self.suelo_y, self.limites.bottom)
        self.velocidad_x *= factor
        self.velocidad_y *= factor
        self.gravedad *= factor

    def dibujar(self, superficie, offset_x=0, offset_y=0):
        posicion = (
            self.rect.x + offset_x,
            self.rect.y + offset_y,
        )
        superficie.blit(
            self.imagen,
            posicion,
        )
        if self.tipo == "experiencia":
            if self._fuente_experiencia is None:
                self.__class__._fuente_experiencia = pygame.font.Font(
                    None,
                    18,
                )
            etiqueta = self._fuente_experiencia.render(
                f"+{self.cantidad} EXP",
                True,
                (255, 240, 130),
            )
            fondo = etiqueta.get_rect(
                midleft=(
                    self.rect.right + offset_x + 3,
                    self.rect.centery + offset_y,
                )
            )
            pygame.draw.rect(
                superficie,
                (25, 25, 35),
                fondo.inflate(6, 4),
                border_radius=4,
            )
            superficie.blit(etiqueta, fondo)
