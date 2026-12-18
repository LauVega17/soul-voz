# Soul Voz

Control por voz local, liviano y offline para Windows usando Vosk.

## Comandos
- **"Soul, todo lo de gran hermano"** → Abre DIRECTV GO y YouTube (búsqueda de Gran Hermano).
- **"Soul, gran hermano"** → Abre DIRECTV GO.
- **"Soul, netflix"** / **"Soul, youtube"** / **"Soul, inicio"** → Abre el sitio correspondiente (sin duplicar si ya está abierto en la ventana activa).
- **"Soul, busca en youtube \<lo que quieras\>"** → Busca directamente en YouTube.
- **"Soul, busca en google \<lo que quieras\>"** → Busca directamente en Google.
- **"Soul, busca en netflix \<lo que quieras\>"** → Busca directamente en Netflix.
- **"Soul, pon lo último que vi en netflix"** → Abre/continúa el primer título de "Seguir viendo" en Netflix (requiere `tampermonkey_puente.user.js`).
- **"Soul, selecciona el primer video / serie / película / enlace"** → Abre el primer resultado en YouTube, Netflix o Google (con `tampermonkey_puente.user.js` en la pestaña activa, o fallback automático en búsquedas de YouTube).
- **"Soul, dormir"** / **"Soul, despertar"** → Pausa y reactiva la escucha por voz.

## Usar en otra PC sin Python
1. En una PC con Python, ejecutá `compilar_exe.bat`.
2. Copiá la carpeta `dist\SoulVoz` a la otra PC y abrí **`SoulVoz.exe`**.
3. *(Opcional)* Para seleccionar el primer enlace/video en cualquier pestaña ya abierta de Google o YouTube, instalá `tampermonkey_puente.user.js` en Tampermonkey.

## Probar en desarrollo
Ejecutá `iniciar.bat`.
