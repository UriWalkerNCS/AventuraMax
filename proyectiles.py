import pygame


# CLASE PARA LOS ATAQUES A DISTANCIA (FLECHAS DE MAX Y MAGIA DEL MAGO)
class Proyectil:
    def __init__(
        self, x, y, direccion, velocidad, dano, color,
        ancho=12, alto=6, alcance=480, forma="rectangulo"
    ):
        self.direccion = direccion
        self.velocidad = velocidad
        self.dano = dano
        self.color = color
        self.ancho = ancho
        self.alto = alto
        self.alcance = alcance
        self.forma = forma
        self.distancia_recorrida = 0
        self.activo = True
        self.rect = pygame.Rect(0, 0, ancho, alto)
        self.rect.center = (x, y)

    def actualizar(self, mapa=None):
        if not self.activo:
            return

        paso = self.velocidad if self.direccion == "Derecha" else -self.velocidad
        self.rect.x += paso
        self.distancia_recorrida += abs(paso)

        if self.distancia_recorrida >= self.alcance:
            self.activo = False
            return

        if mapa is not None and mapa.colisiona(self.rect):
            self.activo = False

    def reescalar_posicion(self, factor):
        self.rect.x = int(self.rect.x * factor)
        self.rect.y = int(self.rect.y * factor)

    def obtener_hitbox(self):
        return self.rect

    def dibujar(self, interfaz, offset_x=0, offset_y=0):
        if not self.activo:
            return

        x = self.rect.x + offset_x
        y = self.rect.y + offset_y
        if self.forma == "llama":
            puntos = [
                (0.0, 0.2), (0.18, 0.38), (0.22, 0.0),
                (0.43, 0.27), (0.55, 0.08), (0.6, 0.38),
                (0.84, 0.23), (1.0, 0.5), (0.85, 0.77),
                (0.62, 0.62), (0.55, 0.92), (0.42, 0.73),
                (0.22, 1.0), (0.18, 0.62), (0.0, 0.8),
            ]
            es_izquierda = self.direccion == "Izquierda"
            if es_izquierda:
                puntos = [(1.0 - punto_x, punto_y) for punto_x, punto_y in puntos]

            pygame.draw.polygon(
                interfaz,
                self.color,
                [(int(x + punto_x * self.ancho), int(y + punto_y * self.alto))
                 for punto_x, punto_y in puntos],
            )
            pygame.draw.ellipse(
                interfaz,
                (255, 245, 90),
                (
                    int(x + self.ancho * (0.15 if es_izquierda else 0.42)),
                    int(y + self.alto * 0.3),
                    int(self.ancho * 0.43),
                    int(self.alto * 0.4),
                ),
            )
            pygame.draw.ellipse(
                interfaz,
                (255, 255, 190),
                (
                    int(x + self.ancho * (0.22 if es_izquierda else 0.58)),
                    int(y + self.alto * 0.4),
                    int(self.ancho * 0.2),
                    int(self.alto * 0.2),
                ),
            )
            return

        pygame.draw.rect(
            interfaz,
            self.color,
            (
                x,
                y,
                self.ancho,
                self.alto
            ),
            border_radius=3
        )
