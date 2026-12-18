"""Gestión de config.json, comandos.json y editor visual de comandos para Soul Voz."""
import json
import os
import re
import sys
import tkinter as tk
from pathlib import Path

COMANDOS_DEFAULT = [
    {
        "nombre": "Todo lo de Gran Hermano",
        "frases": ["todo lo de gran hermano", "todo gran hermano"],
        "items": [
            {"url": "https://www.directvgo.com/", "titulo": ["directv", "dgo"]},
            {"url": "https://www.youtube.com/results?search_query=gran+hermano+hoy", "titulo": ["youtube"]},
        ],
    },
    {
        "nombre": "Gran Hermano (DGO)",
        "frases": ["gran hermano"],
        "items": [{"url": "https://www.directvgo.com/", "titulo": ["directv", "dgo"]}],
    },
    {
        "nombre": "Netflix",
        "frases": ["netflix"],
        "items": [{"url": "https://www.netflix.com/browse", "titulo": ["netflix"]}],
    },
    {
        "nombre": "YouTube",
        "frases": ["youtube"],
        "items": [{"url": "https://www.youtube.com/", "titulo": ["youtube"]}],
    },
    {
        "nombre": "Disney+",
        "frases": ["disney", "disney plus"],
        "items": [{"url": "https://www.disneyplus.com/", "titulo": ["disney"]}],
    },
    {
        "nombre": "Max",
        "frases": ["max", "hbo"],
        "items": [{"url": "https://play.max.com/", "titulo": ["max"]}],
    },
    {
        "nombre": "Prime Video",
        "frases": ["prime video", "amazon prime"],
        "items": [{"url": "https://www.primevideo.com/", "titulo": ["prime video"]}],
    },
    {
        "nombre": "Flow",
        "frases": ["flow"],
        "items": [{"url": "https://portal.app.flow.com.ar/", "titulo": ["flow"]}],
    },
    {
        "nombre": "América TV",
        "frases": ["america tv", "america"],
        "items": [{"url": "https://www.americatv.com.ar/vivo", "titulo": ["america"]}],
    },
    {
        "nombre": "Twitch",
        "frases": ["twitch"],
        "items": [{"url": "https://www.twitch.tv/", "titulo": ["twitch"]}],
    },
    {
        "nombre": "WhatsApp",
        "frases": ["whatsapp", "llama", "llamar"],
        "items": [{"url": "https://web.whatsapp.com/", "titulo": ["whatsapp"]}],
    },
    {
        "nombre": "Google",
        "frases": ["inicio", "volver", "google"],
        "items": [{"url": "https://www.google.com/", "titulo": ["google"]}],
    },
]

NETFLIX_RE = re.compile(r"\b(?:netflix|ne[tf]?\s*fli[cxks]*)\b")


def cargar_config(config_file: Path) -> dict:
    defaults = {"idioma": "es", "tts": True, "alto_contraste": False, "mic_index": None}
    if config_file.exists():
        try:
            data = json.loads(config_file.read_text(encoding="utf-8"))
            defaults.update(data)
        except Exception:
            pass
    return defaults


def guardar_config(config_file: Path, cfg: dict) -> None:
    try:
        config_file.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def leer_comandos_raw(comandos_file: Path) -> list[dict]:
    if not comandos_file.exists():
        try:
            comandos_file.write_text(json.dumps(COMANDOS_DEFAULT, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
        return [dict(c) for c in COMANDOS_DEFAULT]
    try:
        return json.loads(comandos_file.read_text(encoding="utf-8"))
    except Exception:
        return [dict(c) for c in COMANDOS_DEFAULT]


def compilar_comandos(comandos_file: Path, gramatica_base: list[str]) -> tuple[list[dict], list[str]]:
    raw = leer_comandos_raw(comandos_file)
    palabras_extra = set()
    comandos = []
    for c in raw:
        frases = []
        for f in c.get("frases", []):
            palabras_extra.update(f.lower().split())
            if f.lower() == "netflix":
                frases.append(NETFLIX_RE)
            elif "todo" in f.lower() and "gran hermano" in f.lower():
                frases.append(re.compile(r"\btodo\b.*\bhermano\b"))
            else:
                frases.append(f.lower())
        items = [(it["url"], it.get("titulo", [])) for it in c.get("items", [])]
        comandos.append({"nombre": c.get("nombre", "Sitio"), "frases": frases, "items": items})

    gramatica = list(dict.fromkeys(gramatica_base + sorted(palabras_extra)))
    return comandos, gramatica


class EditorComandosDialog(tk.Toplevel):
    """Ventana visual para agregar o quitar sitios de comandos.json sin editar JSON a mano."""

    def __init__(self, parent: tk.Tk, comandos_file: Path, on_saved) -> None:
        super().__init__(parent)
        self.comandos_file = comandos_file
        self.on_saved = on_saved
        self.datos = leer_comandos_raw(comandos_file)

        self.title("Editor de Comandos — Soul Voz")
        self.geometry("500x430")
        self.resizable(False, False)
        self.configure(bg="#0B1120")
        self.transient(parent)
        self.grab_set()

        self._construir_ui()
        self._refrescar_lista()

    def _construir_ui(self) -> None:
        tk.Label(
            self,
            text="Comandos personalizados (se activan diciendo 'Soul, ...')",
            font=("Segoe UI", 10, "bold"),
            fg="#F8FAFC",
            bg="#0B1120",
        ).pack(anchor="w", padx=16, pady=(14, 6))

        frame_list = tk.Frame(self, bg="#162032")
        frame_list.pack(fill="both", expand=True, padx=16, pady=4)

        self.listbox = tk.Listbox(
            frame_list,
            bg="#162032",
            fg="#E2E8F0",
            selectbackground="#0284C7",
            font=("Segoe UI", 9),
            borderwidth=0,
            highlightthickness=0,
        )
        self.listbox.pack(fill="both", expand=True, padx=8, pady=8)

        form = tk.Frame(self, bg="#162032", highlightbackground="#263449", highlightthickness=1)
        form.pack(fill="x", padx=16, pady=8)

        tk.Label(form, text="Nombre:", fg="#94A3B8", bg="#162032", font=("Segoe UI", 8)).grid(row=0, column=0, sticky="w", padx=8, pady=(8, 2))
        self.ent_nombre = tk.Entry(form, bg="#0F172A", fg="#F8FAFC", insertbackground="#F8FAFC", relief="flat")
        self.ent_nombre.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(8, 2))

        tk.Label(form, text="Frase (sin Soul):", fg="#94A3B8", bg="#162032", font=("Segoe UI", 8)).grid(row=1, column=0, sticky="w", padx=8, pady=2)
        self.ent_frase = tk.Entry(form, bg="#0F172A", fg="#F8FAFC", insertbackground="#F8FAFC", relief="flat")
        self.ent_frase.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=2)

        tk.Label(form, text="URL a abrir:", fg="#94A3B8", bg="#162032", font=("Segoe UI", 8)).grid(row=2, column=0, sticky="w", padx=8, pady=(2, 8))
        self.ent_url = tk.Entry(form, bg="#0F172A", fg="#F8FAFC", insertbackground="#F8FAFC", relief="flat")
        self.ent_url.grid(row=2, column=1, sticky="ew", padx=(0, 8), pady=(2, 8))
        form.columnconfigure(1, weight=1)

        btns = tk.Frame(self, bg="#0B1120")
        btns.pack(fill="x", padx=16, pady=(4, 14))

        tk.Button(btns, text="➕ Agregar", bg="#0284C7", fg="#FFF", relief="flat", padx=10, pady=5, cursor="hand2", command=self._agregar).pack(side="left")
        tk.Button(btns, text="🗑 Eliminar", bg="#991B1B", fg="#FFF", relief="flat", padx=10, pady=5, cursor="hand2", command=self._eliminar).pack(side="left", padx=6)
        tk.Button(btns, text="📄 Abrir JSON", bg="#1E293B", fg="#CBD5E1", relief="flat", padx=10, pady=5, cursor="hand2", command=self._abrir_json).pack(side="left")
        tk.Button(btns, text="💾 Guardar y aplicar", bg="#16A34A", fg="#FFF", relief="flat", padx=12, pady=5, cursor="hand2", command=self._guardar).pack(side="right")

    def _refrescar_lista(self) -> None:
        self.listbox.delete(0, tk.END)
        for c in self.datos:
            frases = ", ".join(c.get("frases", []))
            url = c.get("items", [{}])[0].get("url", "")
            self.listbox.insert(tk.END, f"{c.get('nombre', '')}  |  \"{frases}\"  →  {url}")

    def _agregar(self) -> None:
        nombre = self.ent_nombre.get().strip()
        frase = self.ent_frase.get().strip().lower()
        url = self.ent_url.get().strip()
        if not nombre or not frase or not url:
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        self.datos.insert(0, {"nombre": nombre, "frases": [frase], "items": [{"url": url, "titulo": [nombre.lower()]}]})
        self.ent_nombre.delete(0, tk.END)
        self.ent_frase.delete(0, tk.END)
        self.ent_url.delete(0, tk.END)
        self._refrescar_lista()

    def _eliminar(self) -> None:
        sel = self.listbox.curselection()
        if not sel:
            return
        del self.datos[sel[0]]
        self._refrescar_lista()

    def _abrir_json(self) -> None:
        if self.comandos_file.exists() and sys.platform == "win32":
            os.startfile(str(self.comandos_file))

    def _guardar(self) -> None:
        self.comandos_file.write_text(json.dumps(self.datos, indent=2, ensure_ascii=False), encoding="utf-8")
        self.on_saved()
        self.destroy()
