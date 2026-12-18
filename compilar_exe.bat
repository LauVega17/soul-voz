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
echo Listo! Copia la carpeta "dist\SoulVoz" completa a la otra PC y abri SoulVoz.exe.
pause
