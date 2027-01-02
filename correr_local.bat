@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Bot Ofertas AR - Scanner Local PC

cd /d "%~dp0"

echo ========================================================
echo   BOT OFERTAS AR - SCANNER LOCAL (IP Argentina)
echo ========================================================
echo.
echo Tiendas incluidas:
echo   Fravega (check SKU+CP), Megatone, Musimundo, Hendel,
echo   HP Store AR, Gadnic, Xiaomi Store AR, Nike AR, Adidas AR,
echo   Digital Sport, Solo Deportes, Parfumerie.
echo.

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY (
    where py >nul 2>nul && set "PY=py -3"
)
if not defined PY (
    echo [ERROR] No se encontro Python instalado en el PATH.
    pause
    exit /b 1
)

echo Elegi una opcion:
echo   [1] Corrida normal TODAS las tiendas (no repite avisadas)
echo   [2] Corrida DESDE CERO TODAS las tiendas (borra historial local)
echo   [3] Solo Fravega (con verificacion SKU vivo y envio multi-CP)
echo   [4] Modo prueba DRY-RUN (no envia nada a Telegram)
echo.
set /p OPC="Opcion [1-4]: "

if "%OPC%"=="1" (
    set "ARGS=--usar-historial"
) else if "%OPC%"=="2" (
    set "ARGS=--usar-historial --reset"
) else if "%OPC%"=="3" (
    set "ARGS=--solo-tienda fravega --usar-historial"
) else if "%OPC%"=="4" (
    set "ARGS=--dry-run"
) else (
    echo Opcion invalida. Ejecutando modo normal [1]...
    set "ARGS=--usar-historial"
)

echo.
echo Verificando dependencias (curl_cffi / python-dotenv)...
%PY% -c "import curl_cffi, bs4, requests, dotenv" >nul 2>nul
if errorlevel 1 (
    echo Instalando dependencias faltantes...
    %PY% -m pip install -r requirements.txt curl_cffi python-dotenv
    if errorlevel 1 (
        echo [ERROR] Fallo la instalacion de dependencias.
        pause
        exit /b 1
    )
)

echo.
echo Ejecutando: %PY% -u scanner_local.py %ARGS%
echo.
%PY% -u scanner_local.py %ARGS%

echo.
echo ========================================================
echo   Listo. Podes cerrar esta ventana cuando quieras.
echo ========================================================
pause
