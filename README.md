<div align="center">
  <img src="soul.png" alt="Soul Voz Logo" width="96" />
  <h1>Soul Voz</h1>
  <p>
    <strong>Control por voz 100% local, offline y ultraliviano para Windows.</strong><br/>
    Pensado para manejar YouTube, Netflix, DIRECTV GO, Google, pestañas y volumen desde lejos, incluso en PCs antiguas.
  </p>

  ![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
  ![Vosk](https://img.shields.io/badge/Motor-Vosk_Offline-0EA5E9)
  ![Windows](https://img.shields.io/badge/OS-Windows_10%2F11-0078D6?logo=windows&logoColor=white)
  ![License](https://img.shields.io/badge/License-MIT-22C55E)
</div>

---

## ✨ Características principales

- **100% Offline y privado:** Reconocimiento de voz local con [Vosk](https://alphacephei.com/vosk/) (`Español`, `English`, `Português` seleccionables desde la UI, ~40 MB) y confirmación por voz offline (**TTS**).
- **Optimizado para hardware modesto:** Probado y ajustado para procesadores dual-core antiguos (como **AMD Athlon II X2 245**) y discos mecánicos (**HDD**), usando gramática cerrada de bajo consumo y un solo hilo de inferencia (`OMP_NUM_THREADS=1`).
- **Accesibilidad real:** Modo **Alto Contraste / Letras Grandes**, barra de nivel de micrófono en vivo, selector de micrófono, dictado de texto (`"Soul, escribí ..."`), Lupa y Narrador de Windows.
- **Minimizable a la bandeja (System Tray):** Queda en segundo plano junto al reloj de Windows sin ocupar lugar en la barra de tareas.
- **Editor visual de comandos:** Agregá o eliminá sitios y frases desde la propia ventana (guarda en `comandos.json` y recarga en vivo).
- **Listo para usar sin instalar Python:** Compilable en paquete portable (`SoulVoz.zip`) o instalador clásico (`SoulVoz-Setup.exe` con Inno Setup).
- **Puente opcional con Chrome (Tampermonkey):** Controla YouTube, Netflix, DIRECTV GO, Disney+, Max, Prime Video, Flow, Twitch y Google.

---

## 📸 Capturas

<div align="center">
  <table>
    <tr>
      <td align="center"><img src="assets/soulCaptura1.jpg" alt="Sitios y Búsqueda" width="270"/><br/><sub><b>Sitios y Búsqueda</b></sub></td>
      <td align="center"><img src="assets/soulCaptura2.jpg" alt="Video y Pestañas" width="270"/><br/><sub><b>Video y Pestañas</b></sub></td>
      <td align="center"><img src="assets/soulCaptura3.jpg" alt="PC y Sistema" width="270"/><br/><sub><b>PC y Sistema</b></sub></td>
    </tr>
  </table>
</div>

---

## 🎙️ Comandos de voz

### 📺 Sitios y Búsqueda
| Comando | Acción |
| :--- | :--- |
| `"Soul, todo lo de gran hermano"` | Abre DIRECTV GO y búsqueda de Gran Hermano en YouTube |
| `"Soul, gran hermano"` / `"netflix"` / `"youtube"` / `"américa tv"` / `"inicio"` | Abre el sitio en Google Chrome (sin duplicar si ya está visible) |
| `"Soul, busca en youtube / google / netflix <texto>"` | Busca directamente lo que dictes en esa plataforma |
| `"Soul, pon lo último que vi en netflix"` | Continúa el primer título de *Seguir viendo* en Netflix *(requiere puente)* |
| `"Soul, selecciona el primer perfil / segundo / tercer perfil"` | Elige el perfil en la pantalla de *¿Quién está viendo?* de Netflix *(requiere puente)* |
| `"Soul, selecciona el primer video / serie / enlace"` | Abre el primer resultado en YouTube, Netflix o Google |

### 🎬 Video, Pestañas y Navegación
| Comando | Acción |
| :--- | :--- |
| `"Soul, pausa"` / `"play"` / `"pantalla completa"` / `"mute"` | Controla el reproductor de video activo |
| `"Soul, adelantá"` / `"retrocedé"` / `"siguiente"` / `"capítulo anterior"` | Avanza o retrocede 10s, o pasa al siguiente/anterior capítulo |
| `"Soul, omitir intro"` / `"ve al capítulo <número>"` | Salta la intro/resumen o abre un capítulo específico en Netflix *(requiere puente)* |
| `"scrolea para abajo"` / `"scrolea para arriba"` *(sin decir Soul)* | Scroll lento y continuo hasta que digas `"para"` o `"detente"` |
| `"Soul, bajá"` / `"subí"` / `"atrás"` | Scroll puntual o volver a la página anterior |
| `"Soul, selecciona la primera / segunda / ... / última pestaña"` | Cambia a esa pestaña en el navegador visible en pantalla |
| `"Soul, cierra la pestaña"` / `"cierra la primera pestaña"` | Cierra la pestaña actual o la indicada |

### ⚙️ PC, Dictado y Accesibilidad
| Comando | Acción |
| :--- | :--- |
| `"Soul, escribí <texto>"` | Dicta y pega texto en cualquier chat o formulario |
| `"Soul, whatsapp"` / `"lupa"` / `"narrador"` | Abre WhatsApp Web, Lupa o Narrador de Windows |
| `"sube / baja el volumen [un X por ciento]"` *(sin decir Soul)* | Ajusta el volumen del video activo (o de Windows si no hay puente) |
| `"sube / baja el volumen [un X por ciento] de mi pc"` | Ajusta directamente el volumen maestro de Windows |
| `"Soul, apagá la compu en X minutos"` / `"cancelá el apagado"` | Programa o anula el apagado automático de Windows |
| `"Soul, dormir"` / `"Soul, despertar"` | Pausa y reactiva la escucha de comandos |

---

## 🚀 Instalación y uso

### Opción 1: PC sin Python (Recomendada)
1. Descargá **`SoulVoz.zip`** desde la sección [**Releases**](../../releases) de este repositorio.
2. Descomprimí la carpeta en cualquier lugar de tu PC y abrí **`SoulVoz.exe`**.
3. La primera vez descargará automáticamente el modelo de voz en español (~40 MB) y te avisará con **`✅ Listo — Escuchando`**.

### Opción 2: Con Python (Desarrollo / Compilar `.exe`)
```powershell
git clone https://github.com/TU_USUARIO/soul-voz.git
cd soul-voz
```
- **Para ejecutar directo:** Hacé doble clic en `iniciar.bat`.
- **Para compilar `SoulVoz.exe` y `dist\SoulVoz.zip`:** Hacé doble clic en `compilar_exe.bat`.

### 🧩 Puente opcional para navegador (Tampermonkey)
Para habilitar las acciones **dentro de las páginas web** (clic en primer video/enlace, *Seguir viendo* y perfiles de Netflix, volumen del `<video>`, scroll continuo):
1. Instalá la extensión **Tampermonkey** en Google Chrome.
2. Creá un nuevo script y pegá el contenido de [`tampermonkey_puente.user.js`](tampermonkey_puente.user.js).
3. Guardá (`Ctrl + S`) y recargá tus pestañas abiertas.

---

## 📁 Estructura del proyecto

```text
soul-voz/
├── soul_voz.py                  # Aplicación principal (UI Tkinter + motor Vosk + puente HTTP)
├── tampermonkey_puente.user.js  # Userscript compañero para Chrome
├── generar_logo.py              # Generador procedural de soul.png y soul.ico
├── iniciar.bat                  # Crea .venv, instala dependencias y ejecuta la app
├── compilar_exe.bat             # Compila el ejecutable portable y genera dist/SoulVoz.zip
├── requirements.txt             # Dependencias Python (vosk, sounddevice)
├── assets/                      # Capturas de pantalla para documentación
└── LICENSE                      # Licencia MIT
```
