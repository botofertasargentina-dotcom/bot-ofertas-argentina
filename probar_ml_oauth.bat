@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   Prueba OAuth Usuario - Mercado Libre API
echo   (Usa ML_CLIENT_ID y ML_CLIENT_SECRET de .env)
echo ============================================
echo.
python -u ml_oauth_test.py %*
echo.
pause
