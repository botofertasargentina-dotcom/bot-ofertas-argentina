@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   Monitor Local Mercado Libre
echo   (Usa tu .env de Telegram existente)
echo ============================================
echo.
if "%1"=="dry" (
    python -u ml_local.py --dry-run
) else (
    python -u ml_local.py %*
)
echo.
pause
