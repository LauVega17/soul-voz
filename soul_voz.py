import audioop
from collections import deque
import ctypes
import json
import os
import queue
import re
import shutil
import subprocess
import sys

# Evita que Kaldi/OpenBLAS saturen los 2 núcleos de CPUs viejas (ej. Athlon X2)
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.dont_write_bytecode = True

import threading
import time
import tkinter as tk
from tkinter import ttk
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import sounddevice as sd
from vosk import KaldiRecognizer, Model, SetLogLevel

SetLogLevel(-1)

# Rutas compatibles tanto con Python normal como con PyInstaller (.exe)
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
    RES_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
else:
    APP_DIR = Path(__file__).resolve().parent
    RES_DIR = APP_DIR

MODEL_NAME = "vosk-model-small-es-0.42"
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"

SAMPLE_RATE = 16000
BLOCK_SIZE = 4000  # 250 ms: buen equilibrio entre velocidad y bajo CPU en dual-core
BRIDGE_PORT = 8765

WAKE_RE = re.compile(r"\b(?:soul|sou|sol)\b")
NETFLIX_RE = re.compile(r"\b(?:netflix|ne[tf]?\s*fli[cxks]*)\b")
BUSCAR_EN_RE = re.compile(
    r"\bbusc(?:a(?:r|me)?|o)\s+(?:en\s+)?(youtube|google|netflix|ne[tf]?\s*fli[cxks]*)(?:\s+(.*))?$"
)
BUSCAR_X_EN_RE = re.compile(
    r"\bbusc(?:a(?:r|me)?|o)\s+(.+?)\s+en\s+(youtube|google|netflix|ne[tf]?\s*fli[cxks]*)\b"
)
ULTIMO_NETFLIX_RE = re.compile(r"\b(?:lo\s+)?ultimo\s+que\s+vi\b|\bseguir\s+viendo\b")
VOL_SUBIR_RE = re.compile(r"\b(?:sub[ieí](?:me)?|aumenta(?:r)?|mas)\b.*\bvolumen\b|\bvolumen\s+(?:arriba|mas|alto)\b")
VOL_BAJAR_RE = re.compile(r"\b(?:baj[ae](?:me)?|disminu[iy](?:e)?|menos)\b.*\bvolumen\b|\bvolumen\s+(?:abajo|menos|bajo)\b")
PORCENTAJE_RE = re.compile(r"\b(?:un|al|en)?\s*([a-z0-9\s]+?)\s+por\s*ciento\b")
PESTANA_RE = re.compile(
    r"\b(?:selecciona(?:r)?|anda|ir|ve|pone|pon|cambia(?:r)?|mostra(?:r)?)?\s*(?:a\s+)?(?:la\s+)?"
    r"(primera|segunda|tercera|cuarta|quinta|sexta|septima|octava|novena|ultima|\d)\s+pestana\b"
)
CERRAR_PESTANA_RE = re.compile(
    r"\b(?:cierra|cerrar)\s+(?:(?:la\s+)?(primera|segunda|tercera|cuarta|quinta|sexta|septima|octava|novena|ultima|\d)\s+pestana|(?:esta\s+|la\s+)?pestana)\b"
)
PRIMER_VIDEO_RE = re.compile(
    r"\b(?:selecciona(?:r)?|elegi(?:r)?|abre|abrir)?\s*(?:el\s+|la\s+)?primer[ao]?\s+(?:video|pelicula|serie|resultado)\b"
)
PRIMER_ENLACE_RE = re.compile(r"\b(?:selecciona(?:r)?|elegi(?:r)?|abre|abrir)?\s*(?:el\s+)?primer\s+(?:enlace|link)\b")

ORDINALES_PESTANA = {
    "primera": 1, "segunda": 2, "tercera": 3, "cuarta": 4,
    "quinta": 5, "sexta": 6, "septima": 7, "octava": 8,
    "novena": 9, "ultima": 9,
}

NUM_UNIDADES = {
    "cero": 0, "uno": 1, "un": 1, "dos": 2, "tres": 3, "cuatro": 4,
    "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9,
    "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14,
    "quince": 15, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19,
    "veinte": 20, "veintiuno": 21, "veintidos": 22, "veintitres": 23,
    "veinticuatro": 24, "veinticinco": 25, "veintiseis": 26,
    "veintisiete": 27, "veintiocho": 28, "veintinueve": 29,
}
NUM_DECENAS = {
    "treinta": 30, "cuarenta": 40, "cincuenta": 50,
    "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100,
}

# Gramática cerrada para comandos: hace que Vosk sea mucho más rápido y liviano en PCs viejas
GRAMATICA = [
    "sol", "soul", "todo", "lo", "de", "gran", "hermano",
    "pon", "pone", "abrir", "abre", "netflix", "neflix", "net", "flix",
    "youtube", "inicio", "volver", "google", "dormir", "silencio", "despertar",
    "busca", "buscar", "busco", "buscame", "en", "selecciona", "elige", "cambia", "ir", "ve", "a",
    "cierra", "cerrar", "esta",
    "primer", "primera", "segunda", "tercera", "cuarta", "quinta", "sexta", "septima", "octava", "novena", "ultima",
    "pestana", "video", "pelicula", "serie", "enlace", "link", "resultado",
    "ultimo", "que", "vi", "seguir", "viendo",
    "sube", "subeme", "subi", "baja", "bajame", "volumen", "mi", "computadora", "pc", "del", "el", "la",
    "mas", "menos", "un", "al", "por", "ciento", "porciento", "y",
    "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
    "diez", "once", "doce", "quince", "veinte", "veinticinco",
    "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa", "cien",
    "[unk]",
]

COMANDOS = [
    {
        "nombre": "Todo lo de Gran Hermano",
        "frases": [re.compile(r"todo.*gran hermano")],
        "items": [
            ("https://www.directvgo.com/", ["directv", "dgo"]),
            ("https://www.youtube.com/results?search_query=gran+hermano+hoy", ["youtube"]),
        ],
    },
    {
        "nombre": "Gran Hermano (DGO)",
        "frases": ["gran hermano"],
        "items": [("https://www.directvgo.com/", ["directv", "dgo"])],
    },
    {
        "nombre": "Netflix",
        "frases": [NETFLIX_RE],
        "items": [("https://www.netflix.com/browse", ["netflix"])],
    },
    {
        "nombre": "YouTube",
        "frases": ["youtube"],
        "items": [("https://www.youtube.com/", ["youtube"])],
    },
    {
        "nombre": "Google",
        "frases": ["inicio", "volver", "google"],
        "items": [("https://www.google.com/", ["google"])],
    },
]


def ruta_modelo() -> Path:
    """Usa la carpeta del ejecutable si tiene permiso de escritura; si no, AppData."""
    local = APP_DIR / MODEL_NAME
    if local.exists():
        return local
    try:
        test = APP_DIR / ".write_test"
        test.touch()
        test.unlink()
        return local
    except OSError:
        base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SoulVoz"
        base.mkdir(parents=True, exist_ok=True)
        return base / MODEL_NAME


def encontrar_chrome() -> str | None:
    """Busca Google Chrome en Windows para abrirlo en lugar del navegador por defecto."""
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
    if CHROME_PATH:
        subprocess.Popen([CHROME_PATH, url])
    else:
        webbrowser.open_new_tab(url)


def texto_a_numero(texto: str) -> int | None:
    m = re.search(r"\b(\d{1,3})\b", texto)
    if m:
        return max(1, min(100, int(m.group(1))))
    total = 0
    encontrado = False
    for pal in texto.split():
        if pal in NUM_DECENAS:
            total += NUM_DECENAS[pal]
            encontrado = True
        elif pal in NUM_UNIDADES:
            total += NUM_UNIDADES[pal]
            encontrado = True
    return max(1, min(100, total)) if encontrado else None


def cambiar_volumen_pc(subir: bool, porcentaje: int = 10) -> None:
    """Sube o baja el volumen maestro de Windows (cada pulsación equivale a 2%)."""
    if sys.platform != "win32":
        return
    pasos = max(1, round(porcentaje / 2))
    vk = 0xAF if subir else 0xAE  # VK_VOLUME_UP / VK_VOLUME_DOWN
    keyeventf_keyup = 0x0002
    for _ in range(pasos):
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, keyeventf_keyup, 0)


def _enfocar_navegador_visible():
    """Devuelve el HWND del navegador visible más al frente y lo enfoca."""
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


def _enviar_ctrl(vk_tecla: int) -> None:
    user32 = ctypes.windll.user32
    vk_ctrl = 0x11
    keyup = 0x0002
    user32.keybd_event(vk_ctrl, 0, 0, 0)
    user32.keybd_event(vk_tecla, 0, 0, 0)
    user32.keybd_event(vk_tecla, 0, keyup, 0)
    user32.keybd_event(vk_ctrl, 0, keyup, 0)


def seleccionar_pestana_navegador(indice: int) -> bool:
    if not _enfocar_navegador_visible():
        return False
    _enviar_ctrl(0x30 + max(1, min(9, indice)))
    return True


def cerrar_pestana_navegador(indice: int | None = None) -> bool:
    if not _enfocar_navegador_visible():
        return False
    if indice is not None:
        _enviar_ctrl(0x30 + max(1, min(9, indice)))
        time.sleep(0.06)
    _enviar_ctrl(0x57)  # Ctrl + W
    return True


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


def coincide(orden: str, patron) -> bool:
    return bool(patron.search(orden)) if isinstance(patron, re.Pattern) else patron in orden


def normalizar_plataforma(texto: str) -> str:
    if "youtube" in texto:
        return "youtube"
    if "google" in texto:
        return "google"
    return "netflix"


def primer_video_youtube(consulta: str) -> str | None:
    """Fallback sin Tampermonkey: obtiene el primer videoId de la búsqueda en YouTube."""
    try:
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(consulta)}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=5).read().decode("utf-8", errors="ignore")
        m = re.search(r'"videoId":"([A-Za-z0-9_-]{11})"', html)
        if m:
            return f"https://www.youtube.com/watch?v={m.group(1)}"
    except Exception:
        pass
    return None


class SoulVozApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Soul Voz")
        self.root.geometry("465x510")
        self.root.resizable(False, False)
        self.root.configure(bg="#0F172A")

        ico = RES_DIR / "soul.ico"
        if ico.exists():
            try:
                self.root.iconbitmap(str(ico))
            except tk.TclError:
                pass

        self.dormido = False
        self.pausado = False
        self.cerrando = False
        self.armado_hasta = 0.0
        self.busqueda_pendiente: tuple[str, float] | None = None
        self.ultima_busqueda_yt: str | None = None
        self.accion_pendiente: dict | None = None
        self.accion_lock = threading.Lock()
        self.audio_q: queue.Queue[bytes] = queue.Queue()
        self._ultimo_estado_ui: tuple[str, str, str] | None = None
        self._ganancia_agc = 1.0

        self._construir_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._al_cerrar)
        threading.Thread(target=self._iniciar_puente_http, daemon=True).start()
        threading.Thread(target=self._iniciar_motor, daemon=True).start()

    def _construir_ui(self) -> None:
        header = tk.Frame(self.root, bg="#0F172A")
        header.pack(fill="x", padx=22, pady=(18, 10))

        png = RES_DIR / "soul.png"
        if png.exists():
            try:
                self.logo_img = tk.PhotoImage(file=str(png)).subsample(2, 2)
                tk.Label(header, image=self.logo_img, bg="#0F172A").pack(side="left", padx=(0, 12))
            except tk.TclError:
                pass

        titulos = tk.Frame(header, bg="#0F172A")
        titulos.pack(side="left", fill="x")
        tk.Label(titulos, text="Soul Voz", font=("Segoe UI", 18, "bold"), fg="#F8FAFC", bg="#0F172A").pack(anchor="w")
        tk.Label(
            titulos,
            text="Control por voz local y liviano",
            font=("Segoe UI", 9),
            fg="#94A3B8",
            bg="#0F172A",
        ).pack(anchor="w")

        card = tk.Frame(self.root, bg="#1E293B", highlightbackground="#334155", highlightthickness=1)
        card.pack(fill="x", padx=22, pady=8)

        self.lbl_estado = tk.Label(
            card,
            text="⏳ Preparando motor de voz...",
            font=("Segoe UI", 12, "bold"),
            fg="#38BDF8",
            bg="#1E293B",
            anchor="w",
        )
        self.lbl_estado.pack(fill="x", padx=14, pady=(12, 4))

        self.lbl_detalle = tk.Label(
            card,
            text="Iniciando...",
            font=("Segoe UI", 9),
            fg="#CBD5E1",
            bg="#1E293B",
            anchor="w",
        )
        self.lbl_detalle.pack(fill="x", padx=14, pady=(0, 10))

        self.barra = ttk.Progressbar(card, mode="determinate", maximum=100)
        self.barra.pack(fill="x", padx=14, pady=(0, 12))

        guia = tk.Frame(self.root, bg="#1E293B", highlightbackground="#334155", highlightthickness=1)
        guia.pack(fill="both", expand=True, padx=22, pady=8)

        tk.Label(
            guia,
            text='Decí "Soul" seguido de lo que quieras hacer:',
            font=("Segoe UI", 9, "bold"),
            fg="#E2E8F0",
            bg="#1E293B",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(10, 6))

        ejemplos = (
            '• "Soul, todo lo de gran hermano"  /  "gran hermano"\n'
            '• "Soul, netflix"  /  "youtube"  /  "inicio"\n'
            '• "Soul, busca en youtube / google / netflix <texto>"\n'
            '• "Soul, pon lo último que vi en netflix"\n'
            '• "Soul, selecciona el primer video / enlace / primera pestaña"\n'
            '• "Soul, cierra la pestaña"  /  "cierra la segunda pestaña"\n'
            '• "Soul, subeme / bajame el volumen (un 20%)" (video o PC)\n'
            '• "Soul, dormir"  /  "Soul, despertar"'
        )
        tk.Label(
            guia,
            text=ejemplos,
            font=("Segoe UI", 9),
            fg="#94A3B8",
            bg="#1E293B",
            justify="left",
            anchor="nw",
        ).pack(fill="both", expand=True, padx=14, pady=(0, 10))

        self.btn_pausa = tk.Button(
            self.root,
            text="⏸  Pausar escucha",
            font=("Segoe UI", 10, "bold"),
            fg="#F8FAFC",
            bg="#334155",
            activebackground="#475569",
            activeforeground="#F8FAFC",
            relief="flat",
            cursor="hand2",
            command=self._toggle_pausa,
            state="disabled",
        )
        self.btn_pausa.pack(fill="x", padx=22, pady=(4, 16), ipady=6)

    def _iniciar_puente_http(self) -> None:
        """Servidor local mínimo para que Tampermonkey interactúe con la pestaña activa."""
        app = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/accion":
                    with app.accion_lock:
                        payload = app.accion_pendiente or {"accion": None}
                        app.accion_pendiente = None
                    body = json.dumps(payload).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, *_args):
                pass

        try:
            ThreadingHTTPServer(("127.0.0.1", BRIDGE_PORT), Handler).serve_forever()
        except OSError:
            pass

    def _ui(self, fn) -> None:
        if not self.cerrando:
            self.root.after(0, fn)

    def _set_estado(self, texto: str, detalle: str = "", color: str = "#38BDF8") -> None:
        estado = (texto, detalle, color)
        if estado == self._ultimo_estado_ui:
            return
        self._ultimo_estado_ui = estado

        def _upd():
            self.lbl_estado.config(text=texto, fg=color)
            self.lbl_detalle.config(text=detalle)
        self._ui(_upd)

    def _toggle_pausa(self) -> None:
        self.pausado = not self.pausado
        if self.pausado:
            self.btn_pausa.config(text="▶  Reanudar escucha", bg="#0284C7")
            self._set_estado("⏸ Pausado", "Tocá Reanudar para volver a escuchar", "#FBBF24")
        else:
            self.btn_pausa.config(text="⏸  Pausar escucha", bg="#334155")
            self._estado_reposo()

    def _estado_reposo(self) -> None:
        if self.pausado:
            return
        if self.dormido:
            self._set_estado("😴 Dormido", 'Decí "Soul, despertar" para reactivar', "#94A3B8")
        else:
            self._set_estado('✅ Listo — Escuchando ("Soul ...")', "Hablá normalmente (también desde lejos)", "#4ADE80")

    def _asegurar_modelo(self) -> Model:
        model_dir = ruta_modelo()
        if model_dir.exists():
            self._ui(lambda: self.barra.pack_forget())
            self._set_estado("💿 Cargando modelo desde disco...", "En HDD viejo puede tardar unos segundos", "#38BDF8")
            return Model(str(model_dir))

        zip_path = model_dir.parent / f"{MODEL_NAME}.zip"
        self._set_estado("⬇ Descargando modelo de voz...", "Solo se hace la primera vez (~40 MB)", "#38BDF8")

        def progreso(bloques, tam_bloque, total):
            if total > 0:
                pct = min(100, int(bloques * tam_bloque * 100 / total))
                self._ui(lambda p=pct: (self.barra.config(value=p), self.lbl_detalle.config(text=f"Descargando... {p}%")))

        urllib.request.urlretrieve(MODEL_URL, zip_path, reporthook=progreso)
        self._set_estado("📦 Instalando modelo...", "Descomprimiendo archivos...", "#38BDF8")
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(model_dir.parent)
        zip_path.unlink(missing_ok=True)
        self._ui(lambda: self.barra.pack_forget())
        return Model(str(model_dir))

    def _amplificar_lejos(self, data: bytes) -> bytes:
        """AGC liviano en C (audioop): amplifica voces lejanas/bajas sin saturar el silencio."""
        rms = audioop.rms(data, 2)
        if rms > 70:
            objetivo = 4500.0
            deseada = min(8.0, max(1.0, objetivo / rms))
            self._ganancia_agc = self._ganancia_agc * 0.5 + deseada * 0.5
        else:
            self._ganancia_agc = max(1.0, self._ganancia_agc * 0.8)
        if self._ganancia_agc > 1.15:
            return audioop.mul(data, 2, self._ganancia_agc)
        return data

    def _abrir_faltantes(self, cmd: dict) -> None:
        titulos = titulos_ventanas_abiertas()
        faltantes = [
            url for url, palabras in cmd["items"]
            if not any(p in t for t in titulos for p in palabras)
        ]
        if not faltantes:
            self._set_estado("✅ Ya está abierto", cmd["nombre"], "#4ADE80")
        else:
            self._set_estado(f"🚀 Abriendo {cmd['nombre']}...", f"{len(faltantes)} pestaña(s)", "#38BDF8")
            for url in faltantes:
                abrir_en_chrome(url)
        self.root.after(2500, self._estado_reposo)

    def _buscar(self, plataforma: str, consulta: str) -> None:
        q = urllib.parse.quote_plus(consulta)
        if plataforma == "youtube":
            self.ultima_busqueda_yt = consulta
            url = f"https://www.youtube.com/results?search_query={q}"
            self._set_estado("🔍 Buscando en YouTube...", consulta, "#38BDF8")
        elif plataforma == "netflix":
            url = f"https://www.netflix.com/search?q={q}"
            self._set_estado("🔍 Buscando en Netflix...", consulta, "#38BDF8")
        else:
            url = f"https://www.google.com/search?q={q}"
            self._set_estado("🔍 Buscando en Google...", consulta, "#38BDF8")
        abrir_en_chrome(url)
        self.root.after(2500, self._estado_reposo)

    def _ultimo_netflix(self) -> None:
        self._set_estado("▶ Abriendo lo último que viste...", "Netflix — Seguir viendo", "#38BDF8")
        en_netflix = any("netflix" in t for t in titulos_ventanas_abiertas())
        if en_netflix:
            with self.accion_lock:
                self.accion_pendiente = {"accion": "netflix_ultimo"}
        else:
            abrir_en_chrome("https://www.netflix.com/browse#soul-ultimo")
        self.root.after(2500, self._estado_reposo)

    def _ajustar_volumen_video(self, subir: bool, porcentaje: int, fallback_pc: bool) -> None:
        delta = (porcentaje / 100.0) * (1 if subir else -1)
        payload = {"accion": "vol_video", "delta": delta}
        with self.accion_lock:
            self.accion_pendiente = payload
        ico = "🔊" if subir else "🔉"
        accion_txt = "Subiendo" if subir else "Bajando"
        self._set_estado(f"{ico} {accion_txt} volumen del video ({porcentaje}%)", "", "#4ADE80")

        def verificar_fallback():
            time.sleep(0.9)
            with self.accion_lock:
                sin_consumir = self.accion_pendiente == payload
                if sin_consumir:
                    self.accion_pendiente = None
            if sin_consumir and fallback_pc:
                cambiar_volumen_pc(subir, porcentaje)
                self._set_estado(f"{ico} {accion_txt} volumen de la PC ({porcentaje}%)", "", "#4ADE80")
            self._ui(lambda: self.root.after(1200, self._estado_reposo))

        threading.Thread(target=verificar_fallback, daemon=True).start()

    def _seleccionar_primero(self, tipo: str) -> None:
        payload = {"accion": tipo}
        with self.accion_lock:
            self.accion_pendiente = payload
        etiqueta = "primer video" if tipo == "primer_video" else "primer enlace"
        self._set_estado(f"👆 Seleccionando {etiqueta}...", "Ejecutando en el navegador", "#38BDF8")

        def verificar_fallback():
            time.sleep(1.2)
            with self.accion_lock:
                sin_consumir = self.accion_pendiente == payload
                if sin_consumir:
                    self.accion_pendiente = None
            if sin_consumir and tipo == "primer_video" and self.ultima_busqueda_yt:
                video_url = primer_video_youtube(self.ultima_busqueda_yt)
                if video_url:
                    abrir_en_chrome(video_url)
            self._ui(lambda: self.root.after(1500, self._estado_reposo))

        threading.Thread(target=verificar_fallback, daemon=True).start()

    def _procesar_busqueda_libre(self, texto: str, es_final: bool) -> bool:
        consulta = texto.strip().lower()
        if not consulta:
            return False
        plataforma, _ = self.busqueda_pendiente
        if not es_final:
            self._set_estado(f"🔍 Buscando en {plataforma.title()}...", consulta, "#FACC15")
            return False
        self.busqueda_pendiente = None
        self._ui(lambda p=plataforma, c=consulta: self._buscar(p, c))
        return True

    def _extraer_busqueda(self, orden: str) -> tuple[str, str] | None:
        bm1 = BUSCAR_EN_RE.search(orden)
        bm2 = BUSCAR_X_EN_RE.search(orden)
        if bm1:
            return normalizar_plataforma(bm1.group(1)), (bm1.group(2) or "").strip()
        if bm2:
            return normalizar_plataforma(bm2.group(2)), bm2.group(1).strip()
        return None

    def _procesar(self, texto: str, es_final: bool, recodificar_libre=None) -> bool:
        dicho = texto.strip().lower()
        if not dicho or self.pausado:
            return False

        m = WAKE_RE.search(dicho)
        if m:
            orden = dicho[m.end():].strip()
            if not orden:
                self.armado_hasta = time.monotonic() + 8.0
                self._set_estado("👂 Te escucho...", "Decime qué querés hacer", "#FACC15")
                return False
        elif time.monotonic() < self.armado_hasta:
            orden = dicho
        else:
            return False

        if "despertar" in orden:
            self.armado_hasta = 0.0
            self.dormido = False
            self._estado_reposo()
            return True

        if self.dormido:
            return False

        if "dormir" in orden or "silencio" in orden:
            self.armado_hasta = 0.0
            self.dormido = True
            self._estado_reposo()
            return True

        # Control de volumen: siempre esperamos es_final para no cortar antes de "un X por ciento"
        es_subir = bool(VOL_SUBIR_RE.search(orden))
        es_bajar = bool(VOL_BAJAR_RE.search(orden))
        if es_subir or es_bajar:
            if not es_final:
                return False
            pm = PORCENTAJE_RE.search(orden)
            porcentaje = texto_a_numero(pm.group(1)) if pm else texto_a_numero(orden)
            porcentaje = porcentaje or 10
            subir = es_subir

            self.armado_hasta = 0.0
            if re.search(r"\b(?:pc|computadora)\b", orden):
                cambiar_volumen_pc(subir, porcentaje)
                ico = "🔊" if subir else "🔉"
                txt = "Subiendo" if subir else "Bajando"
                self._set_estado(f"{ico} {txt} volumen de la PC ({porcentaje}%)", "", "#4ADE80")
                self._ui(lambda: self.root.after(1500, self._estado_reposo))
            elif "video" in orden:
                self._ui(lambda s=subir, p=porcentaje: self._ajustar_volumen_video(s, p, fallback_pc=False))
            else:
                self._ui(lambda s=subir, p=porcentaje: self._ajustar_volumen_video(s, p, fallback_pc=True))
            return True

        # Cerrar pestaña actual o una pestaña específica
        cm = CERRAR_PESTANA_RE.search(orden)
        if cm:
            val = cm.group(1)
            idx = (int(val) if val.isdigit() else ORDINALES_PESTANA.get(val, 1)) if val else None
            self.armado_hasta = 0.0
            if cerrar_pestana_navegador(idx):
                msg = f"✖ Cerrando pestaña {idx}" if idx else "✖ Cerrando pestaña actual"
                self._set_estado(msg, "", "#4ADE80")
            else:
                self._set_estado("❓ No encontré un navegador visible", "", "#F87171")
            self._ui(lambda: self.root.after(1500, self._estado_reposo))
            return True

        # Cambiar de pestaña en el navegador visible en pantalla
        tm = PESTANA_RE.search(orden)
        if tm:
            val = tm.group(1)
            idx = int(val) if val.isdigit() else ORDINALES_PESTANA.get(val, 1)
            self.armado_hasta = 0.0
            if seleccionar_pestana_navegador(idx):
                self._set_estado(f"🗂 Mostrando pestaña {idx}", "", "#4ADE80")
            else:
                self._set_estado("❓ No encontré un navegador visible", "", "#F87171")
            self._ui(lambda: self.root.after(1500, self._estado_reposo))
            return True

        # Lo último visto en Netflix ("Seguir viendo")
        if ULTIMO_NETFLIX_RE.search(orden):
            self.armado_hasta = 0.0
            self._ui(self._ultimo_netflix)
            return True

        # Si hay [unk] o la frase es larga (ej. búsqueda), re-decodificamos con vocabulario completo
        if es_final and recodificar_libre is not None and ("[unk]" in orden or len(orden.split()) >= 3):
            texto_libre = recodificar_libre()
            m_lib = WAKE_RE.search(texto_libre)
            orden_lib = texto_libre[m_lib.end():].strip() if m_lib else texto_libre
            if orden_lib:
                orden = orden_lib

        # Búsqueda libre ("Busca en X Y")
        busq = self._extraer_busqueda(orden)
        if busq:
            plataforma, consulta = busq
            if not es_final:
                self._set_estado(f"🔍 Buscando en {plataforma.title()}...", "...", "#FACC15")
                return False

            self.armado_hasta = 0.0
            if not consulta or "[unk]" in consulta:
                self.busqueda_pendiente = (plataforma, time.monotonic() + 8.0)
                self._set_estado(f"🔍 ¿Qué busco en {plataforma.title()}?", "Decilo ahora...", "#FACC15")
                return True

            self._ui(lambda p=plataforma, c=consulta: self._buscar(p, c))
            return True

        # Selección de primer video / primer enlace
        if PRIMER_VIDEO_RE.search(orden):
            self.armado_hasta = 0.0
            self._ui(lambda: self._seleccionar_primero("primer_video"))
            return True

        if PRIMER_ENLACE_RE.search(orden):
            self.armado_hasta = 0.0
            self._ui(lambda: self._seleccionar_primero("primer_enlace"))
            return True

        # Solo ejecutamos COMANDOS en es_final para que "youtube"/"netflix"/"google" no pisen "busca en..." ni "ultimo que vi"
        if es_final:
            for cmd in COMANDOS:
                if any(coincide(orden, f) for f in cmd["frases"]):
                    self.armado_hasta = 0.0
                    self._ui(lambda c=cmd: self._abrir_faltantes(c))
                    return True

        if es_final:
            self.armado_hasta = 0.0
            self._set_estado("❓ No entendí", f'Escuché: "{orden}"', "#F87171")
            self.root.after(2500, self._estado_reposo)
        return False

    def _iniciar_motor(self) -> None:
        try:
            model = self._asegurar_modelo()
            self._set_estado("⚙ Cargando micrófono...", "Un segundo...", "#38BDF8")
            rec_cmd = KaldiRecognizer(model, SAMPLE_RATE, json.dumps(GRAMATICA, ensure_ascii=False))
            rec_cmd.SetWords(False)
            rec_libre = None
            buffer_frase: deque[bytes] = deque(maxlen=24)  # ~6 segundos de audio de la frase actual

            def decodificar_buffer_libre() -> str:
                nonlocal rec_libre
                if not buffer_frase:
                    return ""
                if rec_libre is None:
                    rec_libre = KaldiRecognizer(model, SAMPLE_RATE)
                    rec_libre.SetWords(False)
                rec_libre.Reset()
                rec_libre.AcceptWaveform(b"".join(buffer_frase))
                return json.loads(rec_libre.FinalResult()).get("text", "").strip().lower()

            def audio_callback(indata, _frames, _time_info, _status):
                if not self.pausado and not self.cerrando:
                    self.audio_q.put(bytes(indata))

            with sd.RawInputStream(
                samplerate=SAMPLE_RATE,
                blocksize=BLOCK_SIZE,
                dtype="int16",
                channels=1,
                callback=audio_callback,
            ):
                self._ui(lambda: self.btn_pausa.config(state="normal"))
                self._estado_reposo()

                while not self.cerrando:
                    try:
                        data = self.audio_q.get(timeout=0.3)
                    except queue.Empty:
                        if self.busqueda_pendiente and time.monotonic() > self.busqueda_pendiente[1]:
                            self.busqueda_pendiente = None
                            if rec_libre:
                                rec_libre.Reset()
                            self._estado_reposo()
                        continue

                    data = self._amplificar_lejos(data)

                    if self.busqueda_pendiente:
                        if time.monotonic() > self.busqueda_pendiente[1]:
                            self.busqueda_pendiente = None
                            if rec_libre:
                                rec_libre.Reset()
                            self._estado_reposo()
                            continue
                        if rec_libre is None:
                            rec_libre = KaldiRecognizer(model, SAMPLE_RATE)
                            rec_libre.SetWords(False)
                        if rec_libre.AcceptWaveform(data):
                            res = json.loads(rec_libre.Result())
                            if self._procesar_busqueda_libre(res.get("text", ""), es_final=True):
                                rec_cmd.Reset()
                                buffer_frase.clear()
                        else:
                            parcial = json.loads(rec_libre.PartialResult()).get("partial", "")
                            if parcial:
                                self._procesar_busqueda_libre(parcial, es_final=False)
                        continue

                    buffer_frase.append(data)
                    if rec_cmd.AcceptWaveform(data):
                        res = json.loads(rec_cmd.Result())
                        self._procesar(res.get("text", ""), es_final=True, recodificar_libre=decodificar_buffer_libre)
                        buffer_frase.clear()
                    elif not self.dormido:
                        parcial = json.loads(rec_cmd.PartialResult()).get("partial", "")
                        if parcial and self._procesar(parcial, es_final=False):
                            rec_cmd.Reset()
                            buffer_frase.clear()
        except Exception as exc:
            self._ui(lambda: self.barra.pack_forget())
            self._set_estado("❌ Error al iniciar", str(exc), "#F87171")

    def _al_cerrar(self) -> None:
        self.cerrando = True
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    SoulVozApp(root)
    root.mainloop()
