import pygame

# FUNCIONES DE APOYO PARA RECORTAR Y REESCALAR SPRITES
# Usadas por los personajes jugables (player.py) y por el jefe (jefe.py)


def recortar_contenido(superficie):
    # DEVUELVE UNA SUPERFICIE RECORTADA AL CONTENIDO VISIBLE (SIN TRANSPARENCIA SOBRANTE)
    mascara = pygame.mask.from_surface(superficie)

    if mascara.count() == 0:
        return superficie

    recortes = mascara.get_bounding_rects()

    if not recortes:
        return superficie

    recorte = recortes[0]
    for extra in recortes[1:]:
        recorte = recorte.union(extra)

    recortada = pygame.Surface((recorte.width, recorte.height), pygame.SRCALPHA)
    recortada.blit(superficie, (0, 0), recorte)
    return recortada


def ajustar_a_caja(imagen, ancho, alto):
    # ESCALA LA IMAGEN PARA QUE OCUPE EXACTAMENTE LA CAJA ANCHO X ALTO
    if imagen.get_width() == 0 or imagen.get_height() == 0:
        return pygame.Surface((ancho, alto), pygame.SRCALPHA)

    return pygame.transform.smoothscale(imagen, (ancho, alto))


def dividir_tira(ruta, ancho_destino, alto_destino, umbral=40, ancho_min_frame=12):
    # DIVIDE UNA TIRA DE SPRITES (varias poses en una sola fila, con huecos
    # transparentes entre cada una) EN CUADROS INDIVIDUALES.
    # Se usa para los personajes Max y Mago (carpeta assets/charactersNew),
    # para las animaciones nuevas del Caballero (arco y salto) y para el jefe
    # final (carpeta assets/KingJefe).
    hoja = pygame.image.load(ruta).convert_alpha()
    ancho_hoja, alto_hoja = hoja.get_size()

    ocupada = []
    for x in range(ancho_hoja):
        hay_contenido = False
        for y in range(alto_hoja):
            if hoja.get_at((x, y))[3] > umbral:
                hay_contenido = True
                break
        ocupada.append(hay_contenido)

    rangos = []
    x = 0
    while x < ancho_hoja:
        if ocupada[x]:
            inicio = x
            while x < ancho_hoja and ocupada[x]:
                x += 1
            rangos.append([inicio, x])
        else:
            x += 1

    # FUSIONAR FRAGMENTOS MUY DELGADOS (ruido o chispas sueltas) CON EL CUADRO ANTERIOR
    limpios = []
    for inicio, fin in rangos:
        if limpios and (fin - inicio) < ancho_min_frame:
            limpios[-1][1] = fin
        else:
            limpios.append([inicio, fin])

    frames = []
    for inicio, fin in limpios:
        franja = pygame.Surface((fin - inicio, alto_hoja), pygame.SRCALPHA)
        franja.blit(hoja, (0, 0), (inicio, 0, fin - inicio, alto_hoja))
        contenido = recortar_contenido(franja)
        frames.append(ajustar_a_caja(contenido, ancho_destino, alto_destino))

    return frames if frames else [pygame.Surface((ancho_destino, alto_destino), pygame.SRCALPHA)]


def dividir_tiras(ancho_destino, alto_destino, *rutas):
    # CONCATENA LOS CUADROS DE VARIAS TIRAS EN UNA SOLA LISTA, EN ORDEN.
    # Util para unir animaciones repartidas en varios archivos
    # (p. ej. acercar el arco + disparar, o las 3 variantes de color de la magia).
    frames = []
    for ruta in rutas:
        frames.extend(dividir_tira(ruta, ancho_destino, alto_destino))
    return frames
