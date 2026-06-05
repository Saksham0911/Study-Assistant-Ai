@echo off
title Study Assistant — Starting...
color 0A

echo.
echo  ==========================================
echo   Study Assistant · AI
echo   local · offline · gemma3:4b
echo  ==========================================
echo.
echo  Starting Ollama...

:: Start Ollama in background if not already running
tasklist /FI "IMAGENAME eq ollama.exe" 2>NUL | find /I "ollama.exe" >NUL
if errorlevel 1 (
    start "" /min "ollama" ollama serve
    timeout /t 3 /nobreak >NUL
    echo  Ollama started.
) else (
    echo  Ollama already running.
)

echo.
echo  Launching Study Assistant in your browser...
echo  Press Ctrl+C in this window to stop the app.
echo.

:: Navigate to the folder where this .bat file lives
cd /d "%~dp0"

:: Launch streamlit
streamlit run app.py --server.headless false --browser.gatherUsageStats false

:: If streamlit crashes or is closed
echo.
echo  App stopped. Press any key to exit.
pause >NUL
