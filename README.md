# AventuraMax

## Descargar y jugar en Windows

Descarga `AventuraMax-Windows.zip`, extrae su contenido y abre `AventuraMax.exe`. El ejecutable incluye el juego y sus recursos; no necesitas instalar Python. El progreso se guarda en `%LOCALAPPDATA%\AventuraMax\Guard`.

## Crear el paquete descargable

En Windows, instala Python y ejecuta `build_windows.bat`. El script instala las dependencias, crea `dist\AventuraMax.exe` y lo empaqueta en `dist\AventuraMax-Windows.zip`.

El paquete debe generarse en Windows. Para publicar el juego en internet, sube ese ZIP a una plataforma de distribución y comparte el enlace.
