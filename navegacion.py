from collections import deque

import pygame


def encontrar_punto_transitable(
    mapa,
    cerca,
    hitbox_ancho,
    hitbox_alto,
    offset_hitbox_y=0,
):
    mejor_punto = None
    mejor_distancia = float("inf")

    for fila in range(mapa.map_height):
        for columna in range(mapa.map_width):
            centro = mapa.posicion_en_tile(columna, fila)
            hitbox = pygame.Rect(
                centro[0] - hitbox_ancho // 2,
                centro[1] + offset_hitbox_y - hitbox_alto // 2,
                hitbox_ancho,
                hitbox_alto,
            )
            if mapa.colisiona(hitbox):
                continue

            distancia = (
                (centro[0] - cerca[0]) ** 2
                + (centro[1] - cerca[1]) ** 2
            )
            if distancia < mejor_distancia:
                mejor_punto = centro
                mejor_distancia = distancia

    return mejor_punto


def buscar_camino(
    mapa,
    inicio,
    objetivo,
    hitbox_ancho,
    hitbox_alto,
    offset_hitbox_y=0,
):
    transitables = set()
    centros = {}

    for fila in range(mapa.map_height):
        for columna in range(mapa.map_width):
            celda = (columna, fila)
            centro_x, centro_y = mapa.posicion_en_tile(columna, fila)
            centros[celda] = (centro_x, centro_y)
            hitbox = pygame.Rect(
                centro_x - hitbox_ancho // 2,
                centro_y + offset_hitbox_y - hitbox_alto // 2,
                hitbox_ancho,
                hitbox_alto,
            )
            if not mapa.colisiona(hitbox):
                transitables.add(celda)

    if not transitables:
        return []

    inicio_tile = min(
        transitables,
        key=lambda tile: (
            (centros[tile][0] - inicio[0]) ** 2
            + (centros[tile][1] - inicio[1]) ** 2
        ),
    )
    cola = deque([inicio_tile])
    anteriores = {inicio_tile: None}

    while cola:
        columna, fila = cola.popleft()
        for siguiente in (
            (columna + 1, fila),
            (columna - 1, fila),
            (columna, fila + 1),
            (columna, fila - 1),
        ):
            if siguiente in transitables and siguiente not in anteriores:
                anteriores[siguiente] = (columna, fila)
                cola.append(siguiente)

    destino = min(
        anteriores,
        key=lambda tile: (
            (centros[tile][0] - objetivo[0]) ** 2
            + (centros[tile][1] - objetivo[1]) ** 2
        ),
    )

    camino = []
    actual = destino
    while actual != inicio_tile:
        camino.append(centros[actual])
        actual = anteriores[actual]

    camino.reverse()
    return camino
