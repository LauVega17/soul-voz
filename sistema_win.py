"""Utilidades nativas de Windows para Chrome, teclado, volumen, accesibilidad y autostart."""
import ctypes
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

if sys.platform == "win32":
    import winreg


def encontrar_chrome() -> str | None:
    candidatos = [
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        str(Path(os.environ.get("LOCALAPPDATA", "")) / r"Google\Chrome\Application\chrome.exe"),
    ]
    for ruta in candidatos:
        if ruta and Path(ruta).is_file():
            return str(ruta)
    return None


CHROME_PATH = encontrar_chrome()


def abrir_en_chrome(url: str) -> None:
    import webbrowser
    if CHROME_PATH:
        subprocess.Popen([CHROME_PATH, url])
    else:
        webbrowser.open_new_tab(url)


def pulsar_tecla(vk: int) -> None:
    if sys.platform == "win32":
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 0x0002, 0)


def enviar_combo(vk_mod: int, vk_tecla: int) -> None:
    if sys.platform != "win32":
        return
    user32 = ctypes.windll.user32
    keyup = 0x0002
    user32.keybd_event(vk_mod, 0, 0, 0)
    user32.keybd_event(vk_tecla, 0, 0, 0)
    user32.keybd_event(vk_tecla, 0, keyup, 0)
    user32.keybd_event(vk_mod, 0, keyup, 0)


def cambiar_volumen_pc(subir: bool, porcentaje: int = 10) -> None:
    if sys.platform != "win32":
        return
    pasos = max(1, round(porcentaje / 2))
    vk = 0xAF if subir else 0xAE
    for _ in range(pasos):
        pulsar_tecla(vk)


def titulos_ventanas_abiertas() -> list[str]:
    if sys.platform != "win32":
        return []
    user32 = ctypes.windll.user32
    titulos: list[str] = []
    enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def callback(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                titulos.append(buf.value.lower())
        return True

    user32.EnumWindows(enum_proc(callback), 0)
    return titulos


def enfocar_navegador_visible():
    if sys.platform != "win32":
        return None
    user32 = ctypes.windll.user32
    marcas = ("chrome", "edge", "firefox", "mozilla", "brave", "opera")
    objetivo = None

    def es_navegador(hwnd) -> bool:
        if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return False
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return False
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        titulo = buf.value.lower()
        return any(m in titulo for m in marcas)

    fg = user32.GetForegroundWindow()
    if es_navegador(fg):
        objetivo = fg
    else:
        enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def callback(hwnd, _lparam):
            nonlocal objetivo
            if es_navegador(hwnd):
                objetivo = hwnd
                return False
            return True

        user32.EnumWindows(enum_proc(callback), 0)

    if objetivo:
        user32.SetForegroundWindow(objetivo)
        time.sleep(0.05)
    return objetivo


def _normalizar_simple(texto: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn").strip()


def _seleccionar_pestana_por_nombre_uia(hwnd: int, nombre: str) -> bool:
    if sys.platform != "win32" or not nombre:
        return False
    objetivo = _normalizar_simple(nombre)
    if not objetivo:
        return False
    # Codificamos en base64 UTF-8 para evitar problemas de comillas/acentos en PowerShell
    import base64
    b64 = base64.b64encode(objetivo.encode("utf-8")).decode("ascii")
    ps_script = (
        "Add-Type -AssemblyName UIAutomationClient; "
        "Add-Type -AssemblyName UIAutomationTypes; "
        f"$root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]{int(hwnd)}); "
        "$cond = New-Object System.Windows.Automation.PropertyCondition("
        "[System.Windows.Automation.AutomationElement]::ControlTypeProperty, "
        "[System.Windows.Automation.ControlType]::TabItem); "
        "$tabs = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond); "
        f"$q = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{b64}')); "
        "foreach ($t in $tabs) { "
        "$n = $t.Current.Name; if (-not $n) { continue }; "
        "$norm = [Regex]::Replace($n.ToLowerInvariant().Normalize([Text.NormalizationForm]::FormD), '\\p{Mn}', ''); "
        "if ($norm.Contains($q)) { "
        "$p = $null; "
        "if ($t.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern, [ref]$p)) { $p.Select(); exit 0 } "
        "elseif ($t.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$p)) { $p.Invoke(); exit 0 } "
        "} }; exit 1"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            capture_output=True,
            timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return res.returncode == 0
    except Exception:
        return False


def seleccionar_pestana_navegador(indice: int | None = None, nombre: str | None = None) -> bool:
    hwnd = enfocar_navegador_visible()
    if not hwnd:
        return False
    if nombre:
        return _seleccionar_pestana_por_nombre_uia(hwnd, nombre)
    idx = 1 if indice is None else indice
    if idx == -1:
        enviar_combo(0x11, 0x39)  # Ctrl + 9 (última pestaña)
    elif idx == -2:
        enviar_combo(0x11, 0x39)  # Ctrl + 9 (última)
        time.sleep(0.05)
        enviar_combo(0x11, 0x21)  # Ctrl + RePág (1 a la izquierda = penúltima)
    else:
        enviar_combo(0x11, 0x30 + max(1, min(9, idx)))
    return True


def cerrar_pestana_navegador(indice: int | None = None) -> bool:
    if not enfocar_navegador_visible():
        return False
    if indice is not None:
        enviar_combo(0x11, 0x30 + max(1, min(9, indice)))
        time.sleep(0.06)
    enviar_combo(0x11, 0x57)  # Ctrl + W
    return True


def pegar_texto(root, texto: str) -> None:
    """Copia el texto dictado al portapapeles y lo pega en la ventana activa con Ctrl+V."""
    root.clipboard_clear()
    root.clipboard_append(texto)
    root.update()
    time.sleep(0.05)
    enviar_combo(0x11, 0x56)  # Ctrl + V


def abrir_lupa_windows() -> None:
    if sys.platform == "win32":
        subprocess.Popen(["magnify.exe"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def alternar_narrador_windows() -> None:
    """Envía Win + Ctrl + Enter para activar o desactivar el Narrador de Windows."""
    if sys.platform != "win32":
        return
    user32 = ctypes.windll.user32
    keyup = 0x0002
    for vk in (0x5B, 0x11, 0x0D):
        user32.keybd_event(vk, 0, 0, 0)
    for vk in (0x0D, 0x11, 0x5B):
        user32.keybd_event(vk, 0, keyup, 0)


def autostart_activo() -> bool:
    if sys.platform != "win32":
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ) as k:
            winreg.QueryValueEx(k, "SoulVoz")
            return True
    except OSError:
        return False


def configurar_autostart(activar: bool, script_path: Path) -> None:
    if sys.platform != "win32":
        return
    ruta_run = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ruta_run, 0, winreg.KEY_SET_VALUE) as k:
        if activar:
            if getattr(sys, "frozen", False):
                cmd = f'"{sys.executable}"'
            else:
                pyw = Path(sys.executable).with_name("pythonw.exe")
                exe = pyw if pyw.exists() else Path(sys.executable)
                cmd = f'"{exe}" "{script_path.resolve()}"'
            winreg.SetValueEx(k, "SoulVoz", 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, "SoulVoz")
            except OSError:
                pass
