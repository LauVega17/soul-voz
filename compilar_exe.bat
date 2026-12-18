@echo off
cd /d "%~dp0"
echo === Compilando SoulVoz.exe (sin necesidad de Python en la otra PC) ===

if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\pip.exe" install -r requirements.txt pyinstaller
".venv\Scripts\python.exe" generar_logo.py

".venv\Scripts\pyinstaller.exe" --noconfirm --clean --windowed --onedir ^
    --name "SoulVoz" ^
    --icon "soul.ico" ^
    --add-data "soul.ico;." ^
    --add-data "soul.png;." ^
    --collect-all vosk ^
    soul_voz.py

echo.
echo Comprimiendo dist\SoulVoz.zip para GitHub Releases...
".venv\Scripts\python.exe" -c "import shutil; shutil.make_archive('dist/SoulVoz', 'zip', 'dist', 'SoulVoz')"

echo.
echo Listo! Podes subir "dist\SoulVoz.zip" a GitHub Releases o copiar la carpeta "dist\SoulVoz" a otra PC.
pause
