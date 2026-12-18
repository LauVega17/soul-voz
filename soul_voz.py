import audioop
from collections import deque
import json
import os
import queue
import re
import subprocess
import sys

# Usa 2 hilos para responder más rápido (acorde a dual-core como Athlon X2)
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
sys.dont_write_bytecode = True

import threading
import time
import tkinter as tk
from tkinter import ttk
import urllib.parse
import urllib.request
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import sounddevice as sd
from vosk import KaldiRecognizer, Model, SetLogLevel

try:
    import pyttsx3
except Exception:
    pyttsx3 = None

try:
    import pystray
    from PIL import Image
except Exception:
    pystray = None
    Image = None

from editor_comandos import EditorComandosDialog, cargar_config, compilar_comandos, guardar_config
from sistema_win import (
    abrir_en_chrome,
    abrir_lupa_windows,
    alternar_narrador_windows,
    autostart_activo,
    cambiar_volumen_pc,
    cerrar_pestana_navegador,
    configurar_autostart,
    enfocar_navegador_visible,
    enviar_combo,
    pegar_texto,
    pulsar_tecla,
    seleccionar_pestana_navegador,
    titulos_ventanas_abiertas,
)

SetLogLevel(-1)

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
    RES_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
else:
    APP_DIR = Path(__file__).resolve().parent
    RES_DIR = APP_DIR

COMANDOS_FILE = APP_DIR / "comandos.json"
CONFIG_FILE = APP_DIR / "config.json"

IDIOMAS = {
    "es": ("Español", "vosk-model-small-es-0.42"),
    "en": ("English", "vosk-model-small-en-us-0.15"),
    "pt": ("Português", "vosk-model-small-pt-0.3"),
}

SAMPLE_RATE = 16000
BLOCK_SIZE = 2000  # 125 ms: respuesta más rápida al hablar
BRIDGE_PORT = 8765

PLATAFORMAS_PAT = r"youtube|google|netflix|ne[tf]?\s*fli[cxks]*|disney(?:\s*plus)?|max|hbo|prime(?:\s*video)?|flow|twitch"
WAKE_RE = re.compile(r"\b(?:soul|sou|sol)\b")
BUSCAR_EN_RE = re.compile(rf"\bbusc(?:a(?:r|me)?|o)\s+(?:en\s+)?({PLATAFORMAS_PAT})(?:\s+(.*))?$")
BUSCAR_X_EN_RE = re.compile(rf"\bbusc(?:a(?:r|me)?|o)\s+(.+?)\s+en\s+({PLATAFORMAS_PAT})\b")
ESCRIBI_RE = re.compile(r"\b(?:escrib[ieí]|dicta(?:r)?|texto)\b(?:\s+(.*))?$")
ULTIMO_NETFLIX_RE = re.compile(
    r"\b(?:lo\s+)?ultimo\s+que\s+(?:vi|mi)\b|\bultimo\b.*\bnetflix\b|\bseguir\s+viendo\b"
)
VOL_SUBIR_RE = re.compile(r"\b(?:sub[ieí](?:me)?|aumenta(?:r)?|mas)\b.*\bvolumen\b|\bvolumen\s+(?:arriba|mas|alto)\b")
VOL_BAJAR_RE = re.compile(r"\b(?:baj[ae](?:me)?|disminu[iy](?:e)?|menos)\b.*\bvolumen\b|\bvolumen\s+(?:abajo|menos|bajo)\b")
PORCENTAJE_RE = re.compile(r"\b(?:un|al|en)?\s*([a-z0-9\s]+?)\s+por\s*ciento\b")
PESTANA_RE = re.compile(
    r"\b(?:selecciona(?:r)?|elegi(?:r)?|anda|ir|ve|pone|pon|cambia(?:r)?|mostra(?:r)?)?\s*(?:a\s+)?(?:la\s+)?"
    r"(?:(primera|segunda|tercera|cuarta|quinta|sexta|septima|octava|novena|penultima|ultima|\d)\s+pestana"
    r"|pestana\s+(?:de\s+|la\s+)?(.+?))\b"
)
CLIC_TEXTO_RE = re.compile(
    r"\b(?:toca(?:r)?|apreta(?:r)?|presiona(?:r)?|cl?ic(?:k)?(?:\s+en)?)\s+(?:en\s+|el\s+|la\s+|los\s+|las\s+|donde\s+dice\s+)?(.+)"
)
CERRAR_PESTANA_RE = re.compile(
    r"\b(?:cierra|cerrar)\s+(?:(?:la\s+)?(primera|segunda|tercera|cuarta|quinta|sexta|septima|octava|novena|ultima|\d)\s+pestana|(?:esta\s+|la\s+)?pestana)\b"
)
ORDINAL_SELECCION_PAT = (
    r"primer[ao]?|segund[ao]|tercer[ao]?|cuart[ao]|quint[ao]|sext[ao]|septim[ao]|octav[ao]|noven[ao]|decim[ao]|ultim[ao]|\d{1,2}"
)
PRIMER_VIDEO_RE = re.compile(
    rf"\b(?:({ORDINAL_SELECCION_PAT})\s+(?:videos?|peliculas?|series?|resultados?)|(?:videos?|peliculas?|series?|resultados?)\s+(?:numero\s+)?(\d{{1,2}}|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez))\b"
)
PRIMER_ENLACE_RE = re.compile(
    rf"\b(?:({ORDINAL_SELECCION_PAT})\s+(?:enlaces?|links?)|(?:enlaces?|links?)\s+(?:numero\s+)?(\d{{1,2}}|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez))\b"
)
LIKE_RE = re.compile(r"\b(?:da(?:r|le)?\s+)?(?:like|me\s+gusta)\b")
COMENTARIOS_RE = re.compile(r"\b(?:ver\s+|ir\s+a\s+|abre\s+|abrir\s+|mostra(?:r)?\s+)?(?:los\s+)?comentarios?\b")
PERFIL_RE = re.compile(
    r"\b(?:selecciona(?:r)?|elegi(?:r)?|entra(?:r)?(?:\s+al)?|abre|abrir)?\s*"
    r"(?:el\s+|al\s+)?(?:(primer|primero|segundo|segunda|tercer|tercero|tercera|\d)\s+)?perfil(?:\s+(\d))?\b"
)

PAUSA_PLAY_RE = re.compile(r"\b(?:pausa(?:r)?|play|reanuda(?:r)?|segui(?:r)?)\b")
PANTALLA_COMPLETA_RE = re.compile(r"\bpantalla\s+completa\b")
MUTE_RE = re.compile(r"\b(?:mute|silencia(?:r)?|quita(?:r)?\s+(?:el\s+)?sonido|sonido)\b")
ADELANTA_RE = re.compile(r"\badelant(?:a(?:r)?|e)\b")
RETROCEDE_RE = re.compile(r"\bretroced(?:e(?:r)?|a)\b|\batras\s+video\b")
SIGUIENTE_RE = re.compile(r"\bsiguiente\s+(?:video|episodio|capitulo)\b|\bproximo\s+(?:video|episodio|capitulo)\b")
ANTERIOR_RE = re.compile(r"\b(?:anterior\s+(?:video|episodio|capitulo)|(?:video|episodio|capitulo)\s+anterior)\b")
IR_CAPITULO_RE = re.compile(
    r"\b(?:(primer|primero|segundo|tercer|tercero|cuarto|quinto|sexto|septimo|octavo|noveno|decimo)\s+)?"
    r"(?:capitulo|episodio)(?:\s+([a-z0-9 ]+))?\b"
)
IR_MINUTO_RE = re.compile(
    r"\b(?:(?:ve|anda|ir|pon(?:e)?|salta(?:r)?)\s+(?:al\s+|a\s+los\s+)?)?"
    r"(?:minuto\s+([a-z0-9 ]+)|([a-z0-9 ]+)\s+minutos?)\b"
)
OMITIR_INTRO_RE = re.compile(
    r"\b(?:omit[ei](?:r)?|salt(?:a(?:r)?|e)|skip)\s+(?:la\s+|el\s+)?(?:intro(?:duccion)?|resumen)\b"
)
ATRAS_RE = re.compile(r"\b(?:volv(?:e|er)\s+)?atras\b")
SCROLL_BAJA_RE = re.compile(r"\b(?:baja(?:r)?|abajo)\b")
SCROLL_SUBE_RE = re.compile(r"\b(?:sub[ieí](?:r)?|arriba)\b")
SCROLL_CONT_ABAJO_RE = re.compile(r"\b(?:e?scrol+ea(?:r)?|desliza(?:r)?)\s+(?:para\s+|hacia\s+)?abajo\b")
SCROLL_CONT_ARRIBA_RE = re.compile(r"\b(?:e?scrol+ea(?:r)?|desliza(?:r)?)\s+(?:para\s+|hacia\s+)?arriba\b")
PARAR_SCROLL_RE = re.compile(r"\b(?:para(?:r)?(?!\s+(?:abajo|arriba))|deten(?:te|er)?)\b")
APAGAR_RE = re.compile(r"\bapaga(?:r)?\s+(?:la\s+)?(?:compu|computadora|pc)\b")
CANCELAR_APAGADO_RE = re.compile(r"\bcancela(?:r)?\s+(?:el\s+)?apagado\b")
LUPA_RE = re.compile(r"\b(?:abre\s+|abrir\s+)?(?:la\s+)?lupa\b")
NARRADOR_RE = re.compile(r"\bnarrador\b|\blee\s+esto\b")

ORDINALES_PESTANA = {
    "primera": 1, "primero": 1, "primer": 1,
    "segunda": 2, "segundo": 2,
    "tercera": 3, "tercero": 3, "tercer": 3,
    "cuarta": 4, "cuarto": 4, "quinta": 5, "quinto": 5, "sexta": 6, "sexto": 6,
    "septima": 7, "septimo": 7, "octava": 8, "octavo": 8, "novena": 9, "noveno": 9,
    "decimo": 10, "penultima": -2, "penultimo": -2, "ultima": -1, "ultimo": -1,
}

NUM_UNIDADES = {
    "cero": 0, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4,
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

GRAMATICA_BASE = [
    "sol", "soul", "todo", "lo", "de", "gran", "hermano",
    "pon", "pone", "abrir", "abre", "netflix",
    "youtube", "inicio", "volver", "google", "disney", "plus", "max", "hbo", "prime", "flow", "america", "tv", "twitch", "whatsapp",
    "dormir", "silencio", "despertar", "escribi", "escribe", "escribir", "dicta", "dictar",
    "busca", "buscar", "busco", "en", "selecciona", "seleccionar", "elige", "elegir", "cambia", "ir", "ve", "a",
    "cierra", "cerrar", "esta", "entra", "entrar",
    "primer", "primera", "primero", "segunda", "segundo", "tercer", "tercera", "tercero",
    "cuarta", "cuarto", "quinta", "quinto", "sexta", "sexto", "septima", "septimo", "octava", "octavo", "novena", "noveno", "decima", "decimo",
    "penultima", "penultimo", "ultima", "ultimo",
    "toca", "tocar", "apreta", "apretar", "presiona", "presionar", "clic", "click",
    "pestana", "perfil", "video", "videos", "pelicula", "serie", "enlace", "link", "resultado", "numero",
    "like", "dale", "me", "gusta", "comentarios", "comentario", "ver",
    "ultimo", "que", "vi", "seguir", "viendo",
    "sube", "subi", "baja", "volumen", "mi", "computadora", "pc", "del", "el", "la",
    "mas", "menos", "un", "una", "al", "por", "ciento", "porciento", "y",
    "pausa", "pausar", "play", "reanuda", "reanudar", "pantalla", "completa",
    "mute", "silenciar", "sonido", "adelanta", "adelantar", "retrocede", "retroceder",
    "siguiente", "proximo", "anterior", "episodio", "capitulo", "atras", "arriba", "abajo",
    "omitir", "omite", "saltar", "salta", "intro", "introduccion", "resumen",
    "desliza", "deslizar", "para", "detente", "detener",
    "lupa", "narrador", "lee", "esto", "llama", "llamar",
    "apaga", "apagar", "compu", "cancela", "cancelar", "apagado", "minuto", "minutos", "hora",
    "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
    "diez", "once", "doce", "trece", "catorce", "quince", "dieciseis", "diecisiete", "dieciocho", "diecinueve",
    "veinte", "veinticinco",
    "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa", "cien",
    "[unk]",
]


def ruta_modelo(model_name: str) -> Path:
    local = APP_DIR / model_name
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
        return base / model_name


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


def coincide(orden: str, patron) -> bool:
    return bool(patron.search(orden)) if isinstance(patron, re.Pattern) else patron in orden


def normalizar_plataforma(texto: str) -> str:
    if "youtube" in texto:
        return "youtube"
    if "google" in texto:
        return "google"
    if "disney" in texto:
        return "disney"
    if "max" in texto or "hbo" in texto:
        return "max"
    if "prime" in texto:
        return "prime"
    if "flow" in texto:
        return "flow"
    if "twitch" in texto:
        return "twitch"
    return "netflix"


def primer_video_youtube(consulta: str) -> str | None:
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


def listar_microfonos() -> list[tuple[int | None, str]]:
    """Lista dispositivos de entrada disponibles sin duplicados obvios."""
    dispositivos: list[tuple[int | None, str]] = [(None, "Predeterminado de Windows")]
    try:
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) > 0:
                nombre = dev.get("name", f"Mic {idx}")[:36]
                dispositivos.append((idx, f"{idx}: {nombre}"))
    except Exception:
        pass
    return dispositivos


class SoulVozApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Soul Voz")
        self.root.resizable(False, False)

        ico = RES_DIR / "soul.ico"
        if ico.exists():
            try:
                self.root.iconbitmap(str(ico))
            except tk.TclError:
                pass

        self.cfg = cargar_config(CONFIG_FILE)
        self.comandos, self.gramatica = compilar_comandos(COMANDOS_FILE, GRAMATICA_BASE)

        self.dormido = False
        self.pausado = False
        self.cerrando = False
        self.scrolleando = False
        self.reiniciar_audio = threading.Event()
        self.recargar_modelo = threading.Event()
        self.armado_hasta = 0.0
        self.busqueda_pendiente: tuple[str, float] | None = None
        self._ultimo_parcial_busq: tuple[str, float] = ("", 0.0)
        self.dictado_pendiente: float = 0.0
        self._ultimo_parcial_dict: tuple[str, float] = ("", 0.0)
        self.ultima_busqueda_yt: str | None = None
        self.accion_pendiente: dict | None = None
        self.accion_lock = threading.Lock()
        self.audio_q: queue.Queue[bytes] = queue.Queue()
        self.tts_q: queue.Queue[str] = queue.Queue()
        self._ultimo_estado_ui: tuple[str, str, str, str] | None = None
        self._ganancia_agc = 1.0
        self._nivel_vu = 0
        self._tray_icon = None

        self.var_autostart = tk.BooleanVar(value=autostart_activo())
        self.var_tts = tk.BooleanVar(value=bool(self.cfg.get("tts", True)))
        self.var_alto_contraste = tk.BooleanVar(value=bool(self.cfg.get("alto_contraste", False)))
        self.microfonos = listar_microfonos()

        self._configurar_estilos()
        self._construir_ui()
        self._aplicar_tema()
        self.root.protocol("WM_DELETE_WINDOW", self._al_cerrar)

        threading.Thread(target=self._worker_tts, daemon=True).start()
        threading.Thread(target=self._iniciar_puente_http, daemon=True).start()
        threading.Thread(target=self._iniciar_motor, daemon=True).start()

    def _configurar_estilos(self) -> None:
        self.style = ttk.Style()
        self.style.theme_use("clam")

    def _construir_ui(self) -> None:
        self.header = tk.Frame(self.root)
        self.header.pack(fill="x", padx=20, pady=(14, 8))

        png = RES_DIR / "soul.png"
        if png.exists():
            try:
                self.logo_img = tk.PhotoImage(file=str(png)).subsample(2, 2)
                self.lbl_logo = tk.Label(self.header, image=self.logo_img)
                self.lbl_logo.pack(side="left", padx=(0, 12))
            except tk.TclError:
                self.lbl_logo = None
        else:
            self.lbl_logo = None

        self.titulos_box = tk.Frame(self.header)
        self.titulos_box.pack(side="left", fill="x", expand=True)
        self.lbl_titulo = tk.Label(self.titulos_box, text="Soul Voz")
        self.lbl_titulo.pack(anchor="w")
        self.lbl_subtitulo = tk.Label(self.titulos_box, text="Asistente de voz local para tu PC")
        self.lbl_subtitulo.pack(anchor="w")

        self.pill = tk.Label(self.header, text="● INICIANDO", padx=10, pady=4)
        self.pill.pack(side="right", anchor="n", pady=4)

        # Tarjeta de estado + VU meter
        self.card = tk.Frame(self.root, highlightthickness=1)
        self.card.pack(fill="x", padx=20, pady=6)

        self.lbl_estado = tk.Label(self.card, text="⏳ Preparando motor de voz...", anchor="w")
        self.lbl_estado.pack(fill="x", padx=14, pady=(10, 2))

        self.lbl_detalle = tk.Label(self.card, text="Iniciando...", anchor="w")
        self.lbl_detalle.pack(fill="x", padx=14, pady=(0, 6))

        self.barra = ttk.Progressbar(self.card, mode="determinate", maximum=100, style="Soul.Horizontal.TProgressbar")
        self.barra.pack(fill="x", padx=14, pady=(0, 6))

        self.vu_frame = tk.Frame(self.card)
        self.vu_frame.pack(fill="x", padx=14, pady=(0, 10))
        self.lbl_vu = tk.Label(self.vu_frame, text="🎤 Nivel:", font=("Segoe UI", 8))
        self.lbl_vu.pack(side="left", padx=(0, 6))
        self.vu_bar = ttk.Progressbar(self.vu_frame, mode="determinate", maximum=100, style="VU.Horizontal.TProgressbar")
        self.vu_bar.pack(side="left", fill="x", expand=True)

        # Selectores de micrófono e idioma
        self.ctrl_row = tk.Frame(self.root)
        self.ctrl_row.pack(fill="x", padx=20, pady=4)

        self.lbl_mic = tk.Label(self.ctrl_row, text="Mic:", font=("Segoe UI", 8))
        self.lbl_mic.pack(side="left", padx=(0, 4))
        self.cbo_mic = ttk.Combobox(self.ctrl_row, state="readonly", width=25, values=[n for _, n in self.microfonos])
        mic_actual = self.cfg.get("mic_index")
        idx_sel = next((i for i, (dev_id, _) in enumerate(self.microfonos) if dev_id == mic_actual), 0)
        self.cbo_mic.current(idx_sel)
        self.cbo_mic.bind("<<ComboboxSelected>>", self._al_cambiar_mic)
        self.cbo_mic.pack(side="left", fill="x", expand=True)

        self.lbl_lang = tk.Label(self.ctrl_row, text="Idioma:", font=("Segoe UI", 8))
        self.lbl_lang.pack(side="left", padx=(10, 4))
        codigos = list(IDIOMAS.keys())
        self.cbo_lang = ttk.Combobox(self.ctrl_row, state="readonly", width=10, values=[IDIOMAS[k][0] for k in codigos])
        lang_actual = self.cfg.get("idioma", "es")
        self.cbo_lang.current(codigos.index(lang_actual) if lang_actual in codigos else 0)
        self.cbo_lang.bind("<<ComboboxSelected>>", self._al_cambiar_idioma)
        self.cbo_lang.pack(side="left")

        # Pestañas de guía
        self.nb = ttk.Notebook(self.root, style="Soul.TNotebook")
        self.nb.pack(fill="both", expand=True, padx=20, pady=6)

        tabs = [
            (
                "📺 Sitios y Búsqueda",
                '• "Soul, todo lo de gran hermano"  /  "gran hermano"\n'
                '• "Soul, netflix" / "youtube" / "disney" / "max" / "prime" / "flow" / "america tv"\n'
                '• "Soul, busca en youtube / google / netflix / disney <texto>"\n'
                '• "Soul, pon lo último que vi en netflix"  /  "primer perfil"\n'
                '• "Soul, selecciona el primer video / serie / enlace"',
            ),
            (
                "🎬 Video y Pestañas",
                '• "Soul, pausa" / "play" / "pantalla completa" / "mute"\n'
                '• "Soul, adelantá" / "retrocedé" / "siguiente / anterior capítulo"\n'
                '• "Soul, omitir intro"  /  "ve al capítulo <número>"\n'
                '• "sube / baja el volumen (un 20%)" (sin decir Soul)\n'
                '• "scrolea para abajo / arriba"  →  "para" / "detente"\n'
                '• "Soul, selecciona la primera pestaña" / "cierra la pestaña"',
            ),
            (
                "⚙ PC y Accesibilidad",
                '• "Soul, escribí <lo que quieras>" (dicta en cualquier chat)\n'
                '• "Soul, whatsapp"  /  "Soul, lupa"  /  "Soul, narrador"\n'
                '• "Soul, apagá la compu en 30 minutos" / "cancelá el apagado"\n'
                '• "Soul, dormir" / "despertar"  |  "📝 Comandos" para editar',
            ),
        ]

        self.tab_frames: list[tuple[tk.Frame, tk.Label]] = []
        for titulo_tab, cuerpo in tabs:
            frame = tk.Frame(self.nb)
            lbl = tk.Label(frame, text=cuerpo, justify="left", anchor="nw")
            lbl.pack(fill="both", expand=True, padx=14, pady=10)
            self.nb.add(frame, text=titulo_tab)
            self.tab_frames.append((frame, lbl))

        # Barra inferior de botones
        self.footer = tk.Frame(self.root)
        self.footer.pack(fill="x", padx=20, pady=(4, 4))

        self.btn_pausa = tk.Button(self.footer, text="⏸ Pausar", relief="flat", cursor="hand2", command=self._toggle_pausa, state="disabled", padx=10, pady=5)
        self.btn_pausa.pack(side="left")

        self.btn_comandos = tk.Button(self.footer, text="📝 Comandos", relief="flat", cursor="hand2", command=self._abrir_editor_comandos, padx=10, pady=5)
        self.btn_comandos.pack(side="left", padx=6)

        self.btn_tray = tk.Button(self.footer, text="🗕 Bandeja", relief="flat", cursor="hand2", command=self._enviar_a_bandeja, padx=10, pady=5)
        self.btn_tray.pack(side="left")

        self.footer2 = tk.Frame(self.root)
        self.footer2.pack(fill="x", padx=20, pady=(2, 12))

        self.chk_tts = tk.Checkbutton(self.footer2, text="Voz (TTS)", variable=self.var_tts, command=self._guardar_prefs, cursor="hand2")
        self.chk_tts.pack(side="left")

        self.chk_grande = tk.Checkbutton(self.footer2, text="Alto contraste / Grande", variable=self.var_alto_contraste, command=self._toggle_accesibilidad, cursor="hand2")
        self.chk_grande.pack(side="left", padx=10)

        self.chk_auto = tk.Checkbutton(
            self.footer2,
            text="Iniciar con Windows",
            variable=self.var_autostart,
            command=lambda: configurar_autostart(self.var_autostart.get(), Path(__file__)),
            cursor="hand2",
        )
        self.chk_auto.pack(side="right")

    def _aplicar_tema(self) -> None:
        ac = self.var_alto_contraste.get()
        bg = "#000000" if ac else "#0B1120"
        card = "#111111" if ac else "#162032"
        btn_bg = "#222222" if ac else "#1E293B"
        fg = "#FFFFFF" if ac else "#F8FAFC"
        sub_fg = "#FACC15" if ac else "#CBD5E1"
        border = "#FACC15" if ac else "#263449"
        f_title = 21 if ac else 18
        f_state = 14 if ac else 12
        f_body = 11 if ac else 9

        self.root.geometry("560x620" if ac else "500x575")
        self.root.configure(bg=bg)

        for w in (self.header, self.titulos_box, self.ctrl_row, self.footer, self.footer2):
            w.configure(bg=bg)
        if self.lbl_logo:
            self.lbl_logo.configure(bg=bg)
        self.lbl_titulo.configure(bg=bg, fg=fg, font=("Segoe UI", f_title, "bold"))
        self.lbl_subtitulo.configure(bg=bg, fg=sub_fg, font=("Segoe UI", f_body))
        self.pill.configure(bg=card, font=("Segoe UI", 9 if ac else 8, "bold"))

        self.card.configure(bg=card, highlightbackground=border)
        self.vu_frame.configure(bg=card)
        self.lbl_estado.configure(bg=card, font=("Segoe UI", f_state, "bold"))
        self.lbl_detalle.configure(bg=card, fg=sub_fg, font=("Segoe UI", f_body))
        self.lbl_vu.configure(bg=card, fg=sub_fg)
        self.lbl_mic.configure(bg=bg, fg=sub_fg)
        self.lbl_lang.configure(bg=bg, fg=sub_fg)

        self.style.configure("Soul.Horizontal.TProgressbar", troughcolor=bg, background="#38BDF8", thickness=8)
        self.style.configure("VU.Horizontal.TProgressbar", troughcolor=bg, background="#22C55E", thickness=6)
        self.style.configure("Soul.TNotebook", background=card, borderwidth=0)
        self.style.configure("Soul.TNotebook.Tab", background=btn_bg, foreground=sub_fg, padding=(10, 5), font=("Segoe UI", f_body, "bold"))
        self.style.map("Soul.TNotebook.Tab", background=[("selected", "#0284C7")], foreground=[("selected", "#FFFFFF")])

        for frame, lbl in self.tab_frames:
            frame.configure(bg=card)
            lbl.configure(bg=card, fg=fg, font=("Segoe UI", f_body))

        for btn in (self.btn_pausa, self.btn_comandos, self.btn_tray):
            btn.configure(bg=btn_bg, fg=fg, activebackground="#334155", activeforeground=fg, font=("Segoe UI", f_body, "bold"))
        for chk in (self.chk_tts, self.chk_grande, self.chk_auto):
            chk.configure(bg=bg, fg=sub_fg, selectcolor=card, activebackground=bg, activeforeground=fg, font=("Segoe UI", 9 if ac else 8))

    def _toggle_accesibilidad(self) -> None:
        self._aplicar_tema()
        self._guardar_prefs()

    def _guardar_prefs(self) -> None:
        self.cfg["tts"] = self.var_tts.get()
        self.cfg["alto_contraste"] = self.var_alto_contraste.get()
        guardar_config(CONFIG_FILE, self.cfg)

    def _al_cambiar_mic(self, _evt=None) -> None:
        idx = self.cbo_mic.current()
        if 0 <= idx < len(self.microfonos):
            self.cfg["mic_index"] = self.microfonos[idx][0]
            guardar_config(CONFIG_FILE, self.cfg)
            self.reiniciar_audio.set()
            self._set_estado("🎤 Cambiando micrófono...", self.microfonos[idx][1], "#38BDF8")

    def _al_cambiar_idioma(self, _evt=None) -> None:
        codigos = list(IDIOMAS.keys())
        idx = self.cbo_lang.current()
        if 0 <= idx < len(codigos):
            self.cfg["idioma"] = codigos[idx]
            guardar_config(CONFIG_FILE, self.cfg)
            self.recargar_modelo.set()
            self._set_estado("🌐 Cambiando idioma...", IDIOMAS[codigos[idx]][0], "#38BDF8")

    def _abrir_editor_comandos(self) -> None:
        def al_guardar():
            self.comandos, self.gramatica = compilar_comandos(COMANDOS_FILE, GRAMATICA_BASE)
            self.recargar_modelo.set()
            self._set_estado("✅ Comandos actualizados", "", "#4ADE80")
            self.root.after(1500, self._estado_reposo)

        EditorComandosDialog(self.root, COMANDOS_FILE, al_guardar)

    def _worker_tts(self) -> None:
        engine = None
        while not self.cerrando:
            try:
                frase = self.tts_q.get(timeout=0.5)
            except queue.Empty:
                continue
            if not self.var_tts.get() or pyttsx3 is None:
                continue
            try:
                if engine is None:
                    engine = pyttsx3.init()
                    engine.setProperty("rate", 185)
                engine.say(frase)
                engine.runAndWait()
            except Exception:
                engine = None

    def _hablar(self, frase: str) -> None:
        if self.var_tts.get() and pyttsx3 is not None and self.tts_q.qsize() < 2:
            self.tts_q.put(frase)

    def _enviar_a_bandeja(self) -> None:
        if pystray is None or Image is None or not (RES_DIR / "soul.png").exists():
            self.root.iconify()
            return
        self.root.withdraw()
        if self._tray_icon is not None:
            return
        img = Image.open(RES_DIR / "soul.png")
        menu = pystray.Menu(
            pystray.MenuItem("Mostrar Soul Voz", lambda: self._ui(self._restaurar_desde_bandeja), default=True),
            pystray.MenuItem("Pausar / Reanudar", lambda: self._ui(self._toggle_pausa)),
            pystray.MenuItem("Salir", lambda: self._ui(self._al_cerrar)),
        )
        self._tray_icon = pystray.Icon("SoulVoz", img, "Soul Voz", menu)
        threading.Thread(target=self._tray_icon.run, daemon=True).start()

    def _restaurar_desde_bandeja(self) -> None:
        if self._tray_icon is not None:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
            self._tray_icon = None
        self.root.deiconify()
        self.root.lift()

    def _iniciar_puente_http(self) -> None:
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

    def _set_estado(self, texto: str, detalle: str = "", color: str = "#38BDF8", pill: str | None = None) -> None:
        pill_txt = pill or ("● ACTIVO" if color == "#4ADE80" else "● SOUL")
        estado = (texto, detalle, color, pill_txt)
        if estado == self._ultimo_estado_ui:
            return
        self._ultimo_estado_ui = estado

        def _upd():
            self.lbl_estado.config(text=texto, fg=color)
            self.lbl_detalle.config(text=detalle)
            self.pill.config(text=pill_txt, fg=color)
        self._ui(_upd)

    def _toggle_pausa(self) -> None:
        self.pausado = not self.pausado
        if self.pausado:
            self.btn_pausa.config(text="▶ Reanudar", bg="#0284C7")
            self._set_estado("⏸ Pausado", "Tocá Reanudar para volver a escuchar", "#FBBF24", "● PAUSADO")
        else:
            self.btn_pausa.config(text="⏸ Pausar", bg="#222222" if self.var_alto_contraste.get() else "#1E293B")
            self._estado_reposo()

    def _estado_reposo(self) -> None:
        if self.pausado:
            return
        if self.dormido:
            self._set_estado("😴 Dormido", 'Decí "Soul, despertar" para reactivar', "#94A3B8", "● DORMIDO")
        else:
            self._set_estado('✅ Listo — Escuchando ("Soul ...")', "Hablá normalmente (también desde lejos)", "#4ADE80", "● LISTO")

    def _asegurar_modelo(self) -> Model:
        lang = self.cfg.get("idioma", "es")
        _, model_name = IDIOMAS.get(lang, IDIOMAS["es"])
        model_dir = ruta_modelo(model_name)
        if model_dir.exists():
            self._ui(lambda: self.barra.pack_forget())
            self._set_estado("💿 Cargando modelo desde disco...", "En HDD viejo puede tardar unos segundos", "#38BDF8", "● CARGANDO")
            return Model(str(model_dir))

        model_url = f"https://alphacephei.com/vosk/models/{model_name}.zip"
        zip_path = model_dir.parent / f"{model_name}.zip"
        self._ui(lambda: self.barra.pack(fill="x", padx=14, pady=(0, 6)))
        self._set_estado("⬇ Descargando modelo de voz...", f"{model_name} (~40 MB)", "#38BDF8", "● DESCARGANDO")

        def progreso(bloques, tam_bloque, total):
            if total > 0:
                pct = min(100, int(bloques * tam_bloque * 100 / total))
                self._ui(lambda p=pct: (self.barra.config(value=p), self.lbl_detalle.config(text=f"Descargando... {p}%")))

        urllib.request.urlretrieve(model_url, zip_path, reporthook=progreso)
        self._set_estado("📦 Instalando modelo...", "Descomprimiendo archivos...", "#38BDF8", "● INSTALANDO")
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(model_dir.parent)
        zip_path.unlink(missing_ok=True)
        self._ui(lambda: self.barra.pack_forget())
        return Model(str(model_dir))

    def _amplificar_lejos(self, data: bytes) -> bytes:
        rms = audioop.rms(data, 2)
        nivel = min(100, int(rms / 35))
        if abs(nivel - self._nivel_vu) >= 4:
            self._nivel_vu = nivel
            self._ui(lambda n=nivel: self.vu_bar.config(value=n))

        if rms > 45:
            objetivo = 6500.0
            deseada = min(14.0, max(1.0, objetivo / rms))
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
            self._hablar(f"{cmd['nombre']} ya está abierto")
        else:
            self._set_estado(f"🚀 Abriendo {cmd['nombre']}...", f"{len(faltantes)} pestaña(s)", "#38BDF8")
            self._hablar(f"Abriendo {cmd['nombre']}")
            for url in faltantes:
                abrir_en_chrome(url)
        self.root.after(2500, self._estado_reposo)

    def _buscar(self, plataforma: str, consulta: str) -> None:
        q = urllib.parse.quote_plus(consulta)
        urls = {
            "youtube": f"https://www.youtube.com/results?search_query={q}",
            "netflix": f"https://www.netflix.com/search?q={q}",
            "google": f"https://www.google.com/search?q={q}",
            "disney": f"https://www.disneyplus.com/search?q={q}",
            "max": f"https://play.max.com/search?q={q}",
            "prime": f"https://www.primevideo.com/search/ref=atv_nb_sr?phrase={q}",
            "flow": f"https://portal.app.flow.com.ar/buscar?q={q}",
            "twitch": f"https://www.twitch.tv/search?term={q}",
        }
        if plataforma == "youtube":
            self.ultima_busqueda_yt = consulta
        self._set_estado(f"🔍 Buscando en {plataforma.title()}...", consulta, "#38BDF8")
        self._hablar(f"Buscando {consulta} en {plataforma}")
        abrir_en_chrome(urls.get(plataforma, urls["google"]))
        self.root.after(2500, self._estado_reposo)

    def _ultimo_netflix(self) -> None:
        self._set_estado("▶ Abriendo lo último que viste...", "Netflix — Seguir viendo", "#38BDF8")
        self._hablar("Abriendo lo último que viste en Netflix")
        if any("netflix" in t for t in titulos_ventanas_abiertas()):
            with self.accion_lock:
                self.accion_pendiente = {"accion": "netflix_ultimo"}
        else:
            abrir_en_chrome("https://www.netflix.com/browse#soul-ultimo")
        self.root.after(2500, self._estado_reposo)

    def _enviar_puente_con_fallback(self, payload: dict, fallback_fn=None) -> None:
        with self.accion_lock:
            self.accion_pendiente = payload

        def verificar():
            time.sleep(2.5)
            with self.accion_lock:
                sin_consumir = self.accion_pendiente == payload
                if sin_consumir:
                    self.accion_pendiente = None
            if sin_consumir and fallback_fn is not None:
                fallback_fn()
            self._ui(lambda: self.root.after(1200, self._estado_reposo))

        threading.Thread(target=verificar, daemon=True).start()

    def _ajustar_volumen_video(self, subir: bool, porcentaje: int, fallback_pc: bool) -> None:
        delta = (porcentaje / 100.0) * (1 if subir else -1)
        ico = "🔊" if subir else "🔉"
        accion_txt = "Subiendo" if subir else "Bajando"
        self._set_estado(f"{ico} {accion_txt} volumen del video ({porcentaje}%)", "", "#4ADE80")

        def fb():
            if fallback_pc:
                cambiar_volumen_pc(subir, porcentaje)
                self._set_estado(f"{ico} {accion_txt} volumen de la PC ({porcentaje}%)", "", "#4ADE80")

        self._enviar_puente_con_fallback({"accion": "vol_video", "delta": delta}, fb)

    def _seleccionar_primero(self, tipo: str, indice: int = 1) -> None:
        etiqueta = f"video {indice}" if tipo == "primer_video" else f"enlace {indice}"
        self._set_estado(f"👆 Seleccionando {etiqueta}...", "Ejecutando en el navegador", "#38BDF8")

        def fb():
            if tipo == "primer_video" and indice == 1 and self.ultima_busqueda_yt:
                video_url = primer_video_youtube(self.ultima_busqueda_yt)
                if video_url:
                    abrir_en_chrome(video_url)

        self._enviar_puente_con_fallback({"accion": tipo, "indice": indice}, fb)

    def _procesar_busqueda_libre(self, texto: str, es_final: bool) -> bool:
        consulta = texto.replace("[unk]", "").strip().lower()
        if not consulta:
            return False
        plataforma, _ = self.busqueda_pendiente
        if not es_final:
            if consulta != self._ultimo_parcial_busq[0]:
                self._ultimo_parcial_busq = (consulta, time.monotonic())
            self._set_estado(f"🔍 Buscando en {plataforma.title()}...", consulta, "#FACC15")
            return False
        self.busqueda_pendiente = None
        self._ultimo_parcial_busq = ("", 0.0)
        self._ui(lambda p=plataforma, c=consulta: self._buscar(p, c))
        return True

    def _procesar_dictado(self, texto: str, es_final: bool) -> bool:
        t = texto.replace("[unk]", "").strip()
        if not t:
            return False
        if not es_final:
            if t != self._ultimo_parcial_dict[0]:
                self._ultimo_parcial_dict = (t, time.monotonic())
            self._set_estado("✍ Dictando...", t, "#FACC15")
            return False
        self.dictado_pendiente = 0.0
        self._ultimo_parcial_dict = ("", 0.0)
        self._set_estado("✍ Texto escrito", t, "#4ADE80")
        self._ui(lambda s=t: (pegar_texto(self.root, s + " "), self.root.after(1500, self._estado_reposo)))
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
        sin_wake = False
        if m:
            orden = dicho[m.end():].strip()
            if not orden:
                self.armado_hasta = time.monotonic() + 8.0
                self._set_estado("👂 Te escucho...", "Decime qué querés hacer", "#FACC15", "● OYENDO")
                return False
        elif time.monotonic() < self.armado_hasta:
            orden = dicho
        elif not self.dormido and (
            (self.scrolleando and PARAR_SCROLL_RE.search(dicho))
            or (
                es_final
                and (
                    VOL_SUBIR_RE.search(dicho)
                    or VOL_BAJAR_RE.search(dicho)
                    or SCROLL_CONT_ABAJO_RE.search(dicho)
                    or SCROLL_CONT_ARRIBA_RE.search(dicho)
                    or PARAR_SCROLL_RE.search(dicho)
                )
            )
        ):
            orden = dicho
            sin_wake = True
        else:
            return False

        if "despertar" in orden:
            self.armado_hasta = 0.0
            self.dormido = False
            self._hablar("Despierto")
            self._estado_reposo()
            return True

        if self.dormido:
            return False

        if "dormir" in orden or "silencio" in orden:
            self.armado_hasta = 0.0
            self.dormido = True
            self._hablar("Me duermo")
            self._estado_reposo()
            return True

        if SCROLL_CONT_ABAJO_RE.search(orden):
            if not es_final:
                return False
            self.armado_hasta = 0.0
            self.scrolleando = True
            self._set_estado("⬇ Scroleando lento...", 'Decí "para" o "detente" para frenar', "#38BDF8")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "scroll_start", "dir": 1}))
            return True

        if SCROLL_CONT_ARRIBA_RE.search(orden):
            if not es_final:
                return False
            self.armado_hasta = 0.0
            self.scrolleando = True
            self._set_estado("⬆ Scroleando hacia arriba...", 'Decí "para" o "detente" para frenar', "#38BDF8")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "scroll_start", "dir": -1}))
            return True

        if PARAR_SCROLL_RE.search(orden):
            if not self.scrolleando and sin_wake and not es_final:
                return False
            self.armado_hasta = 0.0
            self.scrolleando = False
            self._set_estado("⏹ Scroll detenido", "", "#4ADE80")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "scroll_stop"}))
            return True

        if CANCELAR_APAGADO_RE.search(orden):
            self.armado_hasta = 0.0
            subprocess.Popen(["shutdown", "/a"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self._set_estado("✅ Apagado cancelado", "", "#4ADE80")
            self._hablar("Apagado cancelado")
            self._ui(lambda: self.root.after(2000, self._estado_reposo))
            return True

        if APAGAR_RE.search(orden):
            if not es_final:
                return False
            self.armado_hasta = 0.0
            minutos = texto_a_numero(orden) or 30
            if "hora" in orden and minutos <= 5:
                minutos *= 60
            subprocess.Popen(["shutdown", "/s", "/t", str(minutos * 60)], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self._set_estado(f"⏻ Apagado en {minutos} min", 'Decí "Soul, cancelá el apagado" para anular', "#FBBF24")
            self._hablar(f"Apagando en {minutos} minutos")
            self._ui(lambda: self.root.after(3000, self._estado_reposo))
            return True

        if LUPA_RE.search(orden):
            self.armado_hasta = 0.0
            abrir_lupa_windows()
            self._set_estado("🔎 Abriendo Lupa de Windows", "", "#4ADE80")
            self._hablar("Abriendo lupa")
            self._ui(lambda: self.root.after(1500, self._estado_reposo))
            return True

        if NARRADOR_RE.search(orden):
            self.armado_hasta = 0.0
            alternar_narrador_windows()
            self._set_estado("🗣 Narrador de Windows", "", "#4ADE80")
            self._ui(lambda: self.root.after(1500, self._estado_reposo))
            return True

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

        if MUTE_RE.search(orden):
            self.armado_hasta = 0.0
            self._set_estado("🔇 Silencio / Sonido", "", "#4ADE80")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "mute"}, lambda: pulsar_tecla(0xAD)))
            return True

        if PAUSA_PLAY_RE.search(orden):
            self.armado_hasta = 0.0
            self._set_estado("⏯ Pausa / Play", "", "#4ADE80")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "play_pause"}, lambda: pulsar_tecla(0xB3)))
            return True

        if PANTALLA_COMPLETA_RE.search(orden):
            self.armado_hasta = 0.0
            if enfocar_navegador_visible():
                pulsar_tecla(0x46)
                self._set_estado("⛶ Pantalla completa", "", "#4ADE80")
            self._ui(lambda: self.root.after(1500, self._estado_reposo))
            return True

        if ADELANTA_RE.search(orden):
            self.armado_hasta = 0.0
            if enfocar_navegador_visible():
                pulsar_tecla(0x27)  # Flecha derecha nativa (evita error DRM M7375 en Netflix)
                self._set_estado("⏩ Adelantando", "", "#4ADE80")
            self._ui(lambda: self.root.after(1200, self._estado_reposo))
            return True

        if RETROCEDE_RE.search(orden):
            self.armado_hasta = 0.0
            if enfocar_navegador_visible():
                pulsar_tecla(0x25)  # Flecha izquierda nativa (evita error DRM M7375 en Netflix)
                self._set_estado("⏪ Retrocediendo", "", "#4ADE80")
            self._ui(lambda: self.root.after(1200, self._estado_reposo))
            return True

        if SIGUIENTE_RE.search(orden):
            self.armado_hasta = 0.0
            self._set_estado("⏭ Siguiente episodio / video", "", "#4ADE80")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "siguiente"}))
            return True

        if OMITIR_INTRO_RE.search(orden):
            self.armado_hasta = 0.0
            self._set_estado("⏩ Omitiendo intro", "", "#4ADE80")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "omitir_intro"}))
            return True

        if ANTERIOR_RE.search(orden):
            self.armado_hasta = 0.0
            self._set_estado("⏮ Capítulo / video anterior", "", "#4ADE80")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "anterior"}))
            return True

        cap_m = IR_CAPITULO_RE.search(orden)
        if cap_m:
            if not es_final:
                return False
            ord_cap, num_txt = cap_m.group(1), cap_m.group(2)
            num_cap = ORDINALES_PESTANA.get(ord_cap) if ord_cap else texto_a_numero(num_txt or "")
            if num_cap is not None:
                self.armado_hasta = 0.0
                self._set_estado(f"🎬 Yendo al capítulo {num_cap}", orden, "#4ADE80")
                self._ui(lambda n=num_cap: self._enviar_puente_con_fallback({"accion": "ir_capitulo", "numero": n}))
                return True

        min_m = IR_MINUTO_RE.search(orden)
        if min_m:
            if not es_final:
                return False
            num_txt = min_m.group(1) or min_m.group(2) or ""
            mins = texto_a_numero(num_txt)
            if mins is not None:
                self.armado_hasta = 0.0
                self._set_estado(f"⏱ Yendo al minuto {mins}", "", "#4ADE80")
                self._ui(lambda m=mins: self._enviar_puente_con_fallback({"accion": "ir_minuto", "minutos": m, "segundos": m * 60}))
                return True

        if ATRAS_RE.search(orden):
            self.armado_hasta = 0.0
            if enfocar_navegador_visible():
                enviar_combo(0x12, 0x25)
                self._set_estado("⬅ Volviendo atrás", "", "#4ADE80")
            self._ui(lambda: self.root.after(1500, self._estado_reposo))
            return True

        cm = CERRAR_PESTANA_RE.search(orden)
        if cm:
            val = cm.group(1)
            idx = (int(val) if val.isdigit() else ORDINALES_PESTANA.get(val, 1)) if val else None
            self.armado_hasta = 0.0
            if cerrar_pestana_navegador(idx):
                self._set_estado(f"✖ Cerrando pestaña {idx}" if idx else "✖ Cerrando pestaña actual", "", "#4ADE80")
            else:
                self._set_estado("❓ No encontré un navegador visible", "", "#F87171")
            self._ui(lambda: self.root.after(1500, self._estado_reposo))
            return True

        tm = PESTANA_RE.search(orden)
        if tm and "[unk]" not in orden:
            val_ord, val_nom = tm.group(1), (tm.group(2) or "").strip()
            if val_ord:
                idx = int(val_ord) if val_ord.isdigit() else ORDINALES_PESTANA.get(val_ord, 1)
                self.armado_hasta = 0.0
                if seleccionar_pestana_navegador(idx):
                    etiq = "última" if idx == -1 else ("penúltima" if idx == -2 else str(idx))
                    self._set_estado(f"🗂 Mostrando pestaña {etiq}", "", "#4ADE80")
                else:
                    self._set_estado("❓ No encontré un navegador visible", "", "#F87171")
                self._ui(lambda: self.root.after(1500, self._estado_reposo))
                return True
            if val_nom in ORDINALES_PESTANA or val_nom.isdigit():
                idx = int(val_nom) if val_nom.isdigit() else ORDINALES_PESTANA[val_nom]
                self.armado_hasta = 0.0
                if seleccionar_pestana_navegador(idx):
                    self._set_estado(f"🗂 Mostrando pestaña", val_nom, "#4ADE80")
                else:
                    self._set_estado("❓ No encontré un navegador visible", "", "#F87171")
                self._ui(lambda: self.root.after(1500, self._estado_reposo))
                return True
            if val_nom:
                self.armado_hasta = 0.0
                if seleccionar_pestana_navegador(nombre=val_nom):
                    self._set_estado(f"🗂 Pestaña: {val_nom}", "", "#4ADE80")
                else:
                    self._set_estado(f"❓ No encontré pestaña '{val_nom}'", "", "#F87171")
                self._ui(lambda: self.root.after(1500, self._estado_reposo))
                return True

        if ULTIMO_NETFLIX_RE.search(orden):
            self.armado_hasta = 0.0
            self._ui(self._ultimo_netflix)
            return True

        vm = PRIMER_VIDEO_RE.search(orden)
        if vm:
            val = vm.group(1) or vm.group(2)
            idx = ORDINALES_PESTANA.get(val) or texto_a_numero(val) or 1
            self.armado_hasta = 0.0
            self._ui(lambda i=idx: self._seleccionar_primero("primer_video", i))
            return True

        em = PRIMER_ENLACE_RE.search(orden)
        if em:
            val = em.group(1) or em.group(2)
            idx = ORDINALES_PESTANA.get(val) or texto_a_numero(val) or 1
            self.armado_hasta = 0.0
            self._ui(lambda i=idx: self._seleccionar_primero("primer_enlace", i))
            return True

        if LIKE_RE.search(orden):
            self.armado_hasta = 0.0
            self._set_estado("👍 Dando Like", "", "#4ADE80")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "like_video"}))
            return True

        if COMENTARIOS_RE.search(orden):
            self.armado_hasta = 0.0
            self._set_estado("💬 Yendo a comentarios", "", "#4ADE80")
            self._ui(lambda: self._enviar_puente_con_fallback({"accion": "ver_comentarios"}))
            return True

        if es_final and recodificar_libre is not None and (
            "[unk]" in orden
            or (len(orden.split()) >= 2 and any(k in orden for k in ("toca", "apreta", "presiona", "clic", "click")))
            or (len(orden.split()) >= 3 and ("busc" in orden or "escrib" in orden or "dict" in orden))
        ):
            texto_libre = recodificar_libre()
            m_lib = WAKE_RE.search(texto_libre)
            orden_lib = texto_libre[m_lib.end():].strip() if m_lib else texto_libre
            if orden_lib:
                orden = orden_lib

        tm_lib = PESTANA_RE.search(orden)
        if tm_lib and tm_lib.group(2):
            val_nom = tm_lib.group(2).replace("[unk]", "").strip()
            if val_nom:
                self.armado_hasta = 0.0
                if seleccionar_pestana_navegador(nombre=val_nom):
                    self._set_estado(f"🗂 Pestaña: {val_nom}", "", "#4ADE80")
                else:
                    self._set_estado(f"❓ No encontré pestaña '{val_nom}'", "", "#F87171")
                self._ui(lambda: self.root.after(1500, self._estado_reposo))
                return True

        cm_txt = CLIC_TEXTO_RE.search(orden)
        if cm_txt and es_final:
            objetivo = cm_txt.group(1).replace("[unk]", "").strip()
            if objetivo:
                self.armado_hasta = 0.0
                self._set_estado(f"👆 Tocando: {objetivo}", "", "#4ADE80")
                self._ui(lambda o=objetivo: self._enviar_puente_con_fallback({"accion": "clic_texto", "texto": o}))
                return True

        # Dictado de texto libre
        dm = ESCRIBI_RE.search(orden)
        if dm:
            if not es_final:
                self._set_estado("✍ Escuchando dictado...", "...", "#FACC15")
                return False
            texto_dictado = (dm.group(1) or "").strip()
            self.armado_hasta = 0.0
            if not texto_dictado or "[unk]" in texto_dictado:
                self.dictado_pendiente = time.monotonic() + 8.0
                self._set_estado("✍ Decime qué querés escribir...", "", "#FACC15")
                return True
            self._set_estado("✍ Texto escrito", texto_dictado, "#4ADE80")
            self._ui(lambda s=texto_dictado: (pegar_texto(self.root, s + " "), self.root.after(1500, self._estado_reposo)))
            return True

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

        pm_perf = PERFIL_RE.search(orden)
        if pm_perf:
            val = pm_perf.group(1) or pm_perf.group(2)
            idx = (int(val) if val.isdigit() else ORDINALES_PESTANA.get(val, 1)) if val else 1
            self.armado_hasta = 0.0
            self._set_estado(f"👤 Seleccionando perfil {idx}...", "Netflix", "#4ADE80")
            self._ui(lambda i=idx: self._enviar_puente_con_fallback({"accion": "perfil_netflix", "indice": i}))
            return True

        if es_final:
            for cmd in self.comandos:
                if any(coincide(orden, f) for f in cmd["frases"]):
                    self.armado_hasta = 0.0
                    self._ui(lambda c=cmd: self._abrir_faltantes(c))
                    return True

            if SCROLL_BAJA_RE.search(orden):
                self.armado_hasta = 0.0
                self._set_estado("⬇ Bajando página", "", "#4ADE80")
                self._ui(lambda: self._enviar_puente_con_fallback(
                    {"accion": "scroll", "delta": 500},
                    lambda: (enfocar_navegador_visible() and pulsar_tecla(0x22)),
                ))
                return True

            if SCROLL_SUBE_RE.search(orden):
                self.armado_hasta = 0.0
                self._set_estado("⬆ Subiendo página", "", "#4ADE80")
                self._ui(lambda: self._enviar_puente_con_fallback(
                    {"accion": "scroll", "delta": -500},
                    lambda: (enfocar_navegador_visible() and pulsar_tecla(0x21)),
                ))
                return True

            self.armado_hasta = 0.0
            self._set_estado("❓ No entendí", f'Escuché: "{orden}"', "#F87171")
            self.root.after(2500, self._estado_reposo)
        return False

    def _iniciar_motor(self) -> None:
        while not self.cerrando:
            try:
                self.recargar_modelo.clear()
                self.reiniciar_audio.clear()
                model = self._asegurar_modelo()
                self._set_estado("⚙ Cargando micrófono...", "Un segundo...", "#38BDF8", "● CARGANDO")

                use_grammar = self.cfg.get("idioma", "es") == "es"
                rec_cmd = (
                    KaldiRecognizer(model, SAMPLE_RATE, json.dumps(self.gramatica, ensure_ascii=False))
                    if use_grammar
                    else KaldiRecognizer(model, SAMPLE_RATE)
                )
                rec_cmd.SetWords(False)
                rec_libre = None
                buffer_frase: deque[bytes] = deque(maxlen=48)  # ~6s con bloques de 125ms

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

                mic_dev = self.cfg.get("mic_index")
                with sd.RawInputStream(
                    device=mic_dev,
                    samplerate=SAMPLE_RATE,
                    blocksize=BLOCK_SIZE,
                    dtype="int16",
                    channels=1,
                    callback=audio_callback,
                ):
                    self._ui(lambda: self.btn_pausa.config(state="normal"))
                    self._estado_reposo()
                    self._hablar("Listo")

                    while not self.cerrando and not self.reiniciar_audio.is_set() and not self.recargar_modelo.is_set():
                        try:
                            data = self.audio_q.get(timeout=0.3)
                        except queue.Empty:
                            now = time.monotonic()
                            if self.busqueda_pendiente and now > self.busqueda_pendiente[1]:
                                self.busqueda_pendiente = None
                                if rec_libre:
                                    rec_libre.Reset()
                                self._estado_reposo()
                            if self.dictado_pendiente and now > self.dictado_pendiente:
                                self.dictado_pendiente = 0.0
                                if rec_libre:
                                    rec_libre.Reset()
                                self._estado_reposo()
                            continue

                        data = self._amplificar_lejos(data)

                        if self.busqueda_pendiente or self.dictado_pendiente:
                            if rec_libre is None:
                                rec_libre = KaldiRecognizer(model, SAMPLE_RATE)
                                rec_libre.SetWords(False)
                            if rec_libre.AcceptWaveform(data):
                                res = json.loads(rec_libre.Result())
                                txt = res.get("text", "")
                                ok = (
                                    self._procesar_busqueda_libre(txt, True)
                                    if self.busqueda_pendiente
                                    else self._procesar_dictado(txt, True)
                                )
                                if ok:
                                    rec_cmd.Reset()
                                    buffer_frase.clear()
                            else:
                                parcial = json.loads(rec_libre.PartialResult()).get("partial", "")
                                ahora = time.monotonic()
                                if parcial:
                                    if self.busqueda_pendiente:
                                        self._procesar_busqueda_libre(parcial, False)
                                    else:
                                        self._procesar_dictado(parcial, False)
                                # Si el parcial dejó de cambiar por 1.2s (ej. ruido de fondo), ejecutamos ya
                                if self.busqueda_pendiente and self._ultimo_parcial_busq[0] and (ahora - self._ultimo_parcial_busq[1] > 1.2):
                                    if self._procesar_busqueda_libre(self._ultimo_parcial_busq[0], True):
                                        rec_libre.Reset()
                                        rec_cmd.Reset()
                                        buffer_frase.clear()
                                elif self.dictado_pendiente and self._ultimo_parcial_dict[0] and (ahora - self._ultimo_parcial_dict[1] > 1.2):
                                    if self._procesar_dictado(self._ultimo_parcial_dict[0], True):
                                        rec_libre.Reset()
                                        rec_cmd.Reset()
                                        buffer_frase.clear()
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

                if not self.recargar_modelo.is_set() and self.reiniciar_audio.is_set():
                    # Si solo cambió el micrófono, re-entramos sin recargar el modelo desde disco
                    continue
            except Exception as exc:
                self._ui(lambda: self.barra.pack_forget())
                self._set_estado("❌ Error al iniciar", str(exc), "#F87171", "● ERROR")
                time.sleep(2)

    def _al_cerrar(self) -> None:
        self.cerrando = True
        if self._tray_icon is not None:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    SoulVozApp(root)
    root.mainloop()
