@echo off
setlocal

cd /d "%~dp0"

echo ========================================
echo  IMAGE OPTIMIZER - ONE FILE BUILD
echo ========================================
echo.

if not exist "gui_main.py" (
    echo ERROR: No se encontro gui_main.py. Ejecute este archivo desde la carpeta del proyecto.
    pause
    exit /b 1
)

if not exist "config.json" (
    echo ERROR: No se encontro config.json, requerido para incrustar la configuracion inicial.
    pause
    exit /b 1
)

if not exist "Assets\icon.ico" (
    echo ERROR: No se encontro Assets\icon.ico.
    pause
    exit /b 1
)

python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: PyInstaller no esta instalado.
    echo Instale con: python -m pip install pyinstaller
    pause
    exit /b 1
)

echo [1/3] Limpiando compilaciones anteriores...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

if errorlevel 1 (
    echo ERROR: No se pudieron limpiar las carpetas anteriores.
    pause
    exit /b 1
)

echo [2/3] Compilando ejecutable ONEFILE...
python -m PyInstaller "image_optimizer.spec" --clean --noconfirm
if errorlevel 1 (
    echo ERROR: PyInstaller fallo. Revise el registro anterior.
    pause
    exit /b 1
)

echo [3/3] Verificando entrega de un solo archivo...
if not exist "dist\IMAGE OPTIMIZER.exe" (
    echo ERROR: No se genero dist\IMAGE OPTIMIZER.exe.
    pause
    exit /b 1
)

for /f %%F in ('dir /b /a-d "dist" 2^>nul ^| find /c /v ""') do set FILE_COUNT=%%F
if not "%FILE_COUNT%"=="1" (
    echo ERROR: La carpeta dist no contiene exactamente un archivo.
    dir "dist"
    pause
    exit /b 1
)

echo.
echo ========================================
echo  COMPILACION ONEFILE COMPLETADA
echo ========================================
echo Archivo: %CD%\dist\IMAGE OPTIMIZER.exe
echo La configuracion inicial esta embebida en el EXE.
echo Los ajustes del usuario se guardan en %%APPDATA%%\IMAGE OPTIMIZER\
echo La carpeta dist contiene unicamente el EXE.
echo.
pause
