@echo off
title JARVIS AI 2.0 — Public Cloudflare Launcher
cls
echo =====================================================================
echo          JARVIS 2.0 NEURAL DESKTOP ASSISTANT - CLOUD LAUNCHER
echo =====================================================================
echo.
echo [1/2] Launching local JARVIS Flask Server on http://localhost:5000 ...
start /b "" python app.py > nul 2>&1
timeout /t 3 /nobreak > nul

echo [2/2] Connecting to Cloudflare Global Edge Network...
echo.
echo ---------------------------------------------------------------------
echo Look below for your free public HTTPS link (ends in .trycloudflare.com):
echo ---------------------------------------------------------------------
echo.
.\cloudflared.exe tunnel --url http://localhost:5000

echo.
echo Tunnel stopped. Stopping assistant server...
taskkill /f /im python.exe > nul 2>&1
pause
