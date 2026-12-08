import os
import pygame
import xml.etree.ElementTree as ET
import pytmx

class Mapa:

    def __init__(
        self,
        escala=1,
        archivo="assets/tiles/Mapa.tmx"
    ):

        self.escala = escala
        self.archivo = archivo

        self.tile_size = 32

        self.map_width = 30
        self.map_height = 20

        # ---------------------------------------------------------
        # CARGAR EL MAPA TMX
        # ---------------------------------------------------------

        self.ruta_mapa = os.path.join(
            os.path.dirname(__file__),
            archivo
        )

        self.root = ET.parse(
            self.ruta_mapa
        ).getroot()

        self.mapa_tmx = pytmx.TiledMap(self.ruta_mapa)

        ruta_puntos_cofres = os.path.join(
            os.path.dirname(__file__),
            "assets",
            "tiles",
            "MapaPuntosCofres.tmx",
        )
        mapa_puntos_cofres = ET.parse(ruta_puntos_cofres).getroot()
        capa_puntos_cofres = next(
            (
                capa
                for capa in mapa_puntos_cofres.findall("objectgroup")
                if capa.attrib.get("name") == "Cofres"
            ),
            None,
        )
        self.puntos_cofres = [
            (float(objeto.attrib["x"]), float(objeto.attrib["y"]))
            for objeto in (
                capa_puntos_cofres.findall("object")
                if capa_puntos_cofres is not None
                else ()
            )
        ]

        ruta_puntos_objetos = os.path.join(
            os.path.dirname(__file__),
            "assets",
            "tiles",
            "MapaPuntosCajas_Barriles.tmx",
        )
        mapa_puntos_objetos = ET.parse(ruta_puntos_objetos).getroot()
        self.puntos_objetos = {}
        for nombre_capa in ("Cajas", "Barriles"):
            capa = next(
                (
                    objeto_grupo
                    for objeto_grupo in mapa_puntos_objetos.findall("objectgroup")
                    if objeto_grupo.attrib.get("name") == nombre_capa
                ),
                None,
            )
            self.puntos_objetos[nombre_capa.lower()] = [
                (
                    float(objeto.attrib["x"]),
                    float(objeto.attrib["y"]),
                )
                for objeto in (
                    capa.findall("object")
                    if capa is not None
                    else ()
                )
            ]

        self.rutas_enemigos = {}

        capa_rutas = self.mapa_tmx.layernames.get("RutasEnemigos", ())

        for objeto in capa_rutas:
            if objeto.name and objeto.points:
                self.rutas_enemigos[objeto.name] = [
                    (punto.x, punto.y)
                    for punto in objeto.points
                ]

        self.rutas_estorbos = {}
        capa_estorbos = self.mapa_tmx.layernames.get("EnemigosEstorbo", ())

        for objeto in capa_estorbos:
            if objeto.name and objeto.points:
                self.rutas_estorbos[objeto.name] = [
                    (punto.x, punto.y)
                    for punto in objeto.points
                ]

        self.map_width = int(
            self.root.attrib.get("width", 30)
        )

        self.map_height = int(
            self.root.attrib.get("height", 20)
        )

        # ---------------------------------------------------------
        # CARGAR TILESETS
        # ---------------------------------------------------------

        self.tilesets = self._cargar_tilesets()

        # ---------------------------------------------------------
        # CARGAR CAPAS
        # ---------------------------------------------------------

        self.layers = self._cargar_capas()

        self.offset_x = 0
        self.offset_y = 0

        self.solidos = []

        # ---------------------------------------------------------
        # CONSTRUIR IMAGEN FINAL DEL MAPA
        # ---------------------------------------------------------

        self.surface = self._construir_superficie()

        # ---------------------------------------------------------
        # CONSTRUIR COLISIONES
        # ---------------------------------------------------------

        self._construir_solidos()

        # ---------------------------------------------------------
        # CONSTRUIR ZONAS DE PELIGRO
        # ---------------------------------------------------------

        self._construir_peligros()


    # =========================================================
    # CARGAR TILESETS
    # =========================================================

    def _cargar_tilesets(self):

        tilesets = []

        for elemento in self.root.findall("tileset"):

            firstgid = int(
                elemento.attrib.get(
                    "firstgid",
                    1
                )
            )

            source = elemento.attrib.get(
                "source"
            )

            if source:

                ruta_tsx = os.path.join(
                    os.path.dirname(
                        self.ruta_mapa
                    ),
                    source
                )

                tsx_root = ET.parse(
                    ruta_tsx
                ).getroot()

            else:

                ruta_tsx = self.ruta_mapa
                tsx_root = elemento

            image_element = tsx_root.find(
                "image"
            )

            if image_element is None:
                continue

            image_source = image_element.attrib.get(
                "source"
            )

            if image_source is None:
                continue

            ruta_imagen = os.path.join(
                os.path.dirname(ruta_tsx),
                image_source
            )

            # Normalizar ruta
            ruta_imagen = os.path.normpath(
                ruta_imagen
            )

            print(
                "Cargando tileset:",
                ruta_imagen
            )

            imagen = pygame.image.load(
                ruta_imagen
            ).convert_alpha()

            tilewidth = int(
                tsx_root.attrib.get(
                    "tilewidth",
                    32
                )
            )

            tileheight = int(
                tsx_root.attrib.get(
                    "tileheight",
                    32
                )
            )

            columns = int(
                tsx_root.attrib.get(
                    "columns",
                    imagen.get_width() // tilewidth
                )
            )

            tilesets.append({
                "firstgid": firstgid,
                "image": imagen,
                "tilewidth": tilewidth,
                "tileheight": tileheight,
                "columns": columns
            })

        return tilesets


    # =========================================================
    # CARGAR CAPAS DEL MAPA
    # =========================================================

    def _cargar_capas(self):

        capas = []

        for layer in self.root.findall("layer"):

            data = layer.find("data")

            if data is None or data.text is None:
                continue

            csv = data.text.strip().replace(
                "\n",
                ""
            )

            if not csv:
                continue

            tiles = []

            for valor in csv.split(","):

                valor = valor.strip()

                if not valor:
                    continue

                # Quitar bits de rotación de Tiled
                gid = int(valor) & 0x1FFFFFFF

                tiles.append(gid)

            capas.append(tiles)

        return capas


    # =========================================================
    # BUSCAR EL TILE CORRESPONDIENTE AL GID
    # =========================================================

    def _obtener_tile(self, gid):

        if gid == 0:
            return None

        tileset_correcto = None

        for tileset in self.tilesets:

            if gid >= tileset["firstgid"]:

                if (
                    tileset_correcto is None
                    or
                    tileset["firstgid"]
                    >
                    tileset_correcto["firstgid"]
                ):

                    tileset_correcto = tileset

        if tileset_correcto is None:
            return None

        # Convertir GID global
        # a índice dentro del tileset

        local_gid = (
            gid -
            tileset_correcto["firstgid"]
        )

        columns = tileset_correcto["columns"]

        tilewidth = tileset_correcto["tilewidth"]

        tileheight = tileset_correcto["tileheight"]

        x = (
            local_gid % columns
        ) * tilewidth

        y = (
            local_gid // columns
        ) * tileheight

        imagen = tileset_correcto["image"]

        # Evitar errores si el GID
        # está fuera de la imagen

        if (
            x + tilewidth >
            imagen.get_width()
            or
            y + tileheight >
            imagen.get_height()
        ):

            return None

        return imagen.subsurface(
            pygame.Rect(
                x,
                y,
                tilewidth,
                tileheight
            )
        )


    # =========================================================
    # CONSTRUIR MAPA
    # =========================================================

    def _construir_superficie(self):

        tamano = self.tamano_tile()

        ancho = (
            self.map_width *
            tamano
        )

        alto = (
            self.map_height *
            tamano
        )

        superficie = pygame.Surface(
            (ancho, alto),
            pygame.SRCALPHA
        )

        for capa in self.layers:

            for indice, gid in enumerate(capa):

                if gid == 0:
                    continue

                x = (
                    indice %
                    self.map_width
                )

                y = (
                    indice //
                    self.map_width
                )

                tile = self._obtener_tile(
                    gid
                )

                if tile is None:
                    continue

                # Escalar tile

                tamano = max(
                    1,
                    round(
                        self.tile_size *
                        self.escala
                    )
                )

                if tamano != self.tile_size:

                    tile = pygame.transform.scale(
                        tile,
                        (
                            tamano,
                            tamano
                        )
                    )

                posicion_x = x * tamano

                posicion_y = y * tamano

                superficie.blit(
                    tile,
                    (
                        posicion_x,
                        posicion_y
                    )
                )

        return superficie


    # =========================================================
    # TAMAÑO DEL TILE
    # =========================================================

    def tamano_tile(self):

        return max(
            1,
            round(
                self.tile_size *
                self.escala
            )
        )


    # =========================================================
    # CONSTRUIR COLISIONES
    # =========================================================

    def _construir_solidos(self):

        self.solidos = []

        if not self.layers:
            return

        tamano = self.tamano_tile()

        # Buscar específicamente la capa "Paredes"

        capa_paredes = None

        for indice, layer in enumerate(
            self.root.findall("layer")
        ):

            nombre = layer.attrib.get(
                "name",
                ""
            )

            if nombre.lower() == "paredes":

                if indice < len(self.layers):

                    capa_paredes = self.layers[
                        indice
                    ]

                break

        # Si no existe la capa Paredes,
        # no crear colisiones.

        if capa_paredes is None:

            print(
                "AVISO: No se encontró la capa Paredes."
            )

            if self.layers:

                capa_paredes = self.layers[0]
                gids_pared = {1, 2, 3, 17, 19, 33, 34, 35}

                for indice, gid in enumerate(capa_paredes):

                    if gid not in gids_pared:
                        continue

                    x = (
                        indice %
                        self.map_width
                    ) * tamano

                    y = (
                        indice //
                        self.map_width
                    ) * tamano

                    self.solidos.append(
                        pygame.Rect(
                            int(x),
                            int(y),
                            tamano,
                            tamano
                        )
                    )

                print(
                    "Colisiones creadas (borde del mapa):",
                    len(self.solidos)
                )

            return

        # -----------------------------------------------------
        # CREAR RECTÁNGULOS DE COLISIÓN
        # SOLAMENTE DONDE HAY PAREDES
        # -----------------------------------------------------

        for indice, gid in enumerate(
            capa_paredes
        ):

            # 0 = no hay pared

            if gid == 0:
                continue

            x = (
                indice %
                self.map_width
            ) * tamano

            y = (
                indice //
                self.map_width
            ) * tamano

            self.solidos.append(
                pygame.Rect(
                    int(x),
                    int(y),
                    tamano,
                    tamano
                )
            )

        print(
            "Colisiones creadas:",
            len(self.solidos)
        )


    # =========================================================
    # CONSTRUIR ZONAS DE PELIGRO
    # =========================================================

    def _construir_peligros(self):

        self.peligros = []

        # =====================================================
        # ZONA DE PICOS
        #
        # Los picos de tu imagen están aproximadamente:
        #
        # columna: 18
        # fila:    14
        # ancho:    5 tiles
        # alto:     3 tiles
        #
        # Esta zona NO bloquea al jugador.
        # Solamente causa daño.
        # =====================================================

        if "grande" in os.path.basename(self.archivo).lower():

            self.peligros.append({
                "columna": 18,
                "fila": 14,
                "ancho": 5,
                "alto": 3
            })

        print(
            "Zonas de peligro creadas:",
            len(self.peligros)
        )


    # =========================================================
    # COMPROBAR SI EL JUGADOR ESTÁ EN UNA ZONA PELIGROSA
    # =========================================================

    def hace_dano(self, rect):

        if not self.peligros:
            return False

        tamano = self.tamano_tile()

        for peligro in self.peligros:

            zona_peligro = pygame.Rect(
                peligro["columna"] * tamano,
                peligro["fila"] * tamano,
                peligro["ancho"] * tamano,
                peligro["alto"] * tamano
            )

            if rect.colliderect(zona_peligro):
                return True

        return False


    # =========================================================
    # COMPROBAR COLISIÓN
    # =========================================================

    def colisiona(self, rect):

        limites = pygame.Rect(
            0,
            0,
            self.surface.get_width(),
            self.surface.get_height()
        )

        # No permitir salir del mapa

        if not limites.contains(rect):

            return True

        # Comprobar paredes

        for solido in self.solidos:

            if rect.colliderect(solido):

                return True

        return False

    # =========================================================
    # POSICIÓN EN TILE
    # =========================================================

    def posicion_en_tile(
        self,
        col,
        fila
    ):

        tamano = self.tamano_tile()

        return (
            int(
                (col + 0.5) *
                tamano
            ),
            int(
                (fila + 0.5) *
                tamano
            )
        )


    def posicion_segura(self, col, fila):

        candidatos = [(col, fila)]

        for extra_col in range(self.map_width):
            for extra_fila in range(self.map_height):
                candidatos.append((extra_col, extra_fila))

        for columna, fila_mapa in candidatos:
            x, y = self.posicion_en_tile(columna, fila_mapa)
            hitbox = pygame.Rect(
                x - 14,
                y,
                28,
                24
            )

            if not self.colisiona(hitbox):
                return x, y

        return self.posicion_en_tile(col, fila)


    # =========================================================
    # AJUSTAR MAPA A LA VENTANA
    # =========================================================

    def ajustar_a_ventana(
        self,
        ventana
    ):

        ancho_base = (
            self.map_width *
            self.tile_size
        )

        alto_base = (
            self.map_height *
            self.tile_size
        )

        escala_x = (
            ventana.get_width() /
            ancho_base
        )

        escala_y = (
            ventana.get_height() /
            alto_base
        )

        tile_px = max(
            1,
            int(
                min(
                    escala_x,
                    escala_y
                ) *
                self.tile_size
            )
        )

        nueva_escala = (
            tile_px /
            self.tile_size
        )

        if abs(
            nueva_escala -
            self.escala
        ) > 0.001:

            self.escala = nueva_escala

            self.surface = (
                self._construir_superficie()
            )

            self._construir_solidos()

        self.colocar_centrado(
            ventana
        )

        return self.escala


    # =========================================================
    # CENTRAR MAPA
    # =========================================================

    def colocar_centrado(
        self,
        ventana
    ):

        ancho_ventana = (
            ventana.get_width()
        )

        alto_ventana = (
            ventana.get_height()
        )

        self.offset_x = (
            ancho_ventana -
            self.surface.get_width()
        ) // 2

        self.offset_y = (
            alto_ventana -
            self.surface.get_height()
        ) // 2


    # =========================================================
    # DIBUJAR MAPA
    # =========================================================

    def dibujar(
        self,
        ventana
    ):

        ventana.blit(
            self.surface,
            (
                self.offset_x,
                self.offset_y
            )
        )