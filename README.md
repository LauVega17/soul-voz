# Soul Voz

Control por voz local, liviano y offline para Windows usando Vosk.

## Comandos
### Sitios y Búsqueda
- **"Soul, todo lo de gran hermano"** → Abre DIRECTV GO y YouTube (búsqueda de Gran Hermano).
- **"Soul, gran hermano"** / **"Soul, netflix"** / **"Soul, youtube"** / **"Soul, inicio"** → Abre el sitio en Chrome (sin duplicar si ya está abierto en la ventana activa).
- **"Soul, busca en youtube / google / netflix \<lo que quieras\>"** → Busca directamente en esa plataforma.
- **"Soul, pon lo último que vi en netflix"** → Abre/continúa el primer título de "Seguir viendo" en Netflix (requiere `tampermonkey_puente.user.js`).
- **"Soul, selecciona el primer video / serie / película / enlace"** → Abre el primer resultado en YouTube, Netflix o Google.

### Video, Pestañas y Navegación
- **"Soul, pausa" / "play" / "pantalla completa" / "mute"** → Controla el reproductor activo.
- **"Soul, adelantá" / "retrocedé" / "siguiente episodio / video"** → Avanza, retrocede 10s o pasa al siguiente.
- **"Soul, bajá" / "subí" / "atrás"** → Scroll o volver a la página anterior.
- **"scrolea para abajo" / "scrolea para arriba"** → Hace scroll lento continuo (funciona sin decir "Soul"); decí **"para"** o **"detente"** para frenarlo.
- **"Soul, selecciona la primera / segunda / ... / última pestaña"** → Muestra esa pestaña en el navegador visible.
- **"Soul, cierra la pestaña"** / **"cierra la primera pestaña"** → Cierra la pestaña actual o la indicada.

### PC y Sistema
- **"sube / baja el volumen [un X por ciento] [de mi pc / del video]"** → Ajusta el volumen del video o de Windows (funciona con o sin decir "Soul").
- **"Soul, apagá la compu en X minutos"** / **"Soul, cancelá el apagado"** → Programa o cancela el apagado de Windows.
- **"Soul, dormir"** / **"Soul, despertar"** → Pausa y reactiva la escucha por voz.
- Podés editar o agregar sitios propios desde **`comandos.json`** (botón **📝 Comandos** en la app).

## Usar en otra PC sin Python
1. En una PC con Python, ejecutá `compilar_exe.bat` (genera `dist\SoulVoz.zip`).
2. Descomprimí en la otra PC y abrí **`SoulVoz.exe`**.
3. *(Opcional)* Pegá `tampermonkey_puente.user.js` en Tampermonkey para el control dentro de YouTube, Netflix, Google y DGO.
