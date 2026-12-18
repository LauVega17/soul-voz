// ==UserScript==
// @name         Soul Voz - Puente Navegador
// @namespace    https://tampermonkey.net/
// @version      2.0
// @description  Control de video, reproducción, scroll continuo y selección en la pestaña activa para Soul Voz
// @author       Lau
// @match        https://www.youtube.com/*
// @match        https://www.google.com/*
// @match        https://www.google.com.ar/*
// @match        https://www.netflix.com/*
// @match        https://www.directvgo.com/*
// @match        https://www.disneyplus.com/*
// @match        https://play.max.com/*
// @match        https://www.primevideo.com/*
// @match        https://portal.app.flow.com.ar/*
// @match        https://www.americatv.com.ar/*
// @match        https://www.twitch.tv/*
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @run-at       document-idle
// ==/UserScript==

(function () {
  'use strict';
  if (window.top !== window.self) return;

  const clickEnIndice = (selectores, indice = 1, intentos = 10, onFound = null) => {
    const idx = Math.max(0, (parseInt(indice, 10) || 1) - 1);
    const vistos = new Set();
    const candidatos = [];
    for (const sel of selectores) {
      for (const el of document.querySelectorAll(sel)) {
        const r = el.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0) continue;
        const clave = el.href || el.closest('ytd-video-renderer, ytd-rich-item-renderer, yt-lockup-view-model, [data-uia="video-card"], .title-card') || el;
        if (vistos.has(clave)) continue;
        vistos.add(clave);
        candidatos.push(el);
      }
      if (candidatos.length > idx) break;
    }
    const target = candidatos[idx];
    if (target) {
      target.scrollIntoView({ block: 'center', behavior: 'smooth' });
      if (onFound) onFound(target);
      else target.click();
      return true;
    }
    if (intentos > 0) {
      setTimeout(() => clickEnIndice(selectores, indice, intentos - 1, onFound), 400);
    }
    return false;
  };

  const clickConEspera = (selectores, intentos = 20, onClicked = null) => {
    for (const sel of selectores) {
      const lista = document.querySelectorAll(sel);
      for (const el of lista) {
        const rect = el.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
          el.click();
          if (onClicked) onClicked(el);
          return;
        }
      }
    }
    if (intentos > 0) {
      setTimeout(() => clickConEspera(selectores, intentos - 1, onClicked), 400);
    }
  };

  let scrollTimer = null;
  const detenerScroll = () => {
    if (scrollTimer) {
      clearInterval(scrollTimer);
      scrollTimer = null;
    }
  };

  const despertarPlayerNetflix = cb => {
    const targets = [
      document.querySelector('[data-uia="watch-video"]'),
      document.querySelector('[data-uia="player"]'),
      document.querySelector('[data-uia="video-canvas"]'),
      document.querySelector('video'),
      document.body,
    ].filter(Boolean);
    const enviarMov = (x, y) => {
      for (const t of targets) {
        if (typeof PointerEvent !== 'undefined') {
          t.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, cancelable: true, clientX: x, clientY: y }));
        }
        t.dispatchEvent(new MouseEvent('mousemove', { bubbles: true, cancelable: true, clientX: x, clientY: y }));
      }
    };
    enviarMov(280, 280);
    setTimeout(() => enviarMov(360, 320), 60);
    setTimeout(cb, 280);
  };

  const buscarItemsEpisodioNetflix = () => {
    const visibles = els => [...els].filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    });
    let items = visibles(document.querySelectorAll(
      '[data-uia="episode-pane-item"], [data-uia^="episode-item"], [data-uia="episode-list"] li, .episode-list li'
    ));
    if (!items.length) {
      const panel = document.querySelector('[data-uia="selector-episode"], [data-uia="episode-pane"], [role="dialog"]');
      if (panel) {
        items = visibles(panel.querySelectorAll('[role="option"], li, [role="button"], button, a')).filter(el =>
          /^\s*\d{1,3}(?:[\.\s:\n-]|$)/.test((el.innerText || '').trim())
        );
      }
    }
    return items;
  };

  const abrirEpisodioNetflix = (numero, delta = 0) => {
    const intentarAbrir = (reintentos = 3) => {
      despertarPlayerNetflix(() => {
        const btnEp = document.querySelector('[data-uia="control-episodes"], button[aria-label*="Episodios"], button[aria-label*="Episodes"]');
        if (!btnEp) {
          if (reintentos > 0) setTimeout(() => intentarAbrir(reintentos - 1), 350);
          else console.warn('[SoulPuente] No apareció el botón de episodios');
          return;
        }
        btnEp.click();
        const esperarLista = (intentos = 12) => {
          const items = buscarItemsEpisodioNetflix();
          if (!items.length) {
            if (intentos > 0) setTimeout(() => esperarLista(intentos - 1), 250);
            else console.warn('[SoulPuente] No encontré la lista de episodios en Netflix');
            return;
          }
          let target = null;
          if (numero != null) {
            const reNum = new RegExp(`^\\s*${numero}(?:[\\.\\s:\\n-]|$)`);
            target = items.find(el => reNum.test((el.innerText || '').trim())) || items[numero - 1];
          } else if (delta !== 0) {
            const curIdx = items.findIndex(el =>
              el.querySelector('[data-uia="episode-pane-item-now-playing"], [data-uia="episode-pane-item-preview-open"]') ||
              el.matches('.current, [aria-current="true"]') ||
              el.querySelector('.current, [aria-current="true"], [data-uia*="playing"]')
            );
            if (curIdx >= 0) target = items[curIdx + delta];
          }
          if (!target) {
            console.warn('[SoulPuente] No encontré el episodio pedido entre', items.length, 'ítems');
            return;
          }
          target.scrollIntoView({ block: 'center' });
          const simularClic = el => {
            if (!el) return;
            for (const ev of ['pointerover', 'mouseover', 'mouseenter', 'pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
              el.dispatchEvent(new MouseEvent(ev, { bubbles: true, cancelable: true }));
            }
            if (typeof el.click === 'function') el.click();
          };
          console.log('[SoulPuente] Click episodio:', target.innerText.trim().slice(0, 40));
          simularClic(target);
          // Al hacer clic/hover en un episodio de Netflix se abre su preview; tocamos la miniatura/botón Play
          setTimeout(() => {
            const preview = target.querySelector('[data-uia="episode-pane-item-preview-open"]')
              || document.querySelector('[data-uia="episode-pane-item-preview-open"]');
            const playInterno = target.querySelector(
              'a[href*="/watch/"], [data-uia*="play"], button[aria-label*="Reproducir"], button[aria-label*="Play"]'
            ) || (preview && (preview.querySelector('a, button, [role="button"], img, svg') || preview));
            if (playInterno && playInterno !== target) {
              console.log('[SoulPuente] Click reproducir episodio:', playInterno.tagName, playInterno.dataset?.uia || '');
              simularClic(playInterno);
            } else {
              console.warn('[SoulPuente] No encontré botón Play dentro del episodio');
            }
          }, 400);
        };
        setTimeout(() => esperarLista(), 250);
      });
    };
    intentarAbrir();
  };

  const activarTarjetaNetflix = el => {
    if (!el) return;
    el.scrollIntoView({ block: 'center' });
    el.focus();
    el.dispatchEvent(new MouseEvent('mouseenter', { bubbles: true }));
    const watchDirecto = el.matches('a[href*="/watch/"]') ? el : el.querySelector('a[href*="/watch/"]');
    if (watchDirecto) {
      watchDirecto.click();
      return;
    }
    el.click();
    // Si abrió la ficha/modal de la serie, reintentamos buscar Reproducir (PCs lentas tardan >700ms)
    const intentarPlay = (restantes = 8) => {
      if (location.pathname.includes('/watch/')) return;
      const playBtn = document.querySelector(
        '[role="dialog"] [data-uia="play-button"], [role="dialog"] [aria-label*="Reproducir"], ' +
        '[role="dialog"] [aria-label*="Play"], [role="dialog"] a[href*="/watch/"], ' +
        '[data-uia="play-button"], [aria-label="Reproducir"], [aria-label="Play"]'
      );
      if (playBtn && playBtn !== el) {
        const r = playBtn.getBoundingClientRect();
        if (r.width > 0 && r.height > 0) {
          playBtn.click();
          return;
        }
      }
      if (restantes > 0) setTimeout(() => intentarPlay(restantes - 1), 350);
    };
    setTimeout(() => intentarPlay(), 450);
  };

  const ejecutar = data => {
    const accion = data.accion;
    const host = location.hostname;
    const v = document.querySelector('video');

    if (accion === 'primer_video') {
      const idx = parseInt(data.indice, 10) || 1;
      if (host.includes('youtube.com')) {
        clickEnIndice([
          'ytd-video-renderer:not([is-shorts]) a#video-title',
          'ytd-video-renderer a#video-title',
          'ytd-video-renderer a#thumbnail',
          'yt-lockup-view-model a[href*="/watch?v="]',
          'ytd-rich-item-renderer a#video-title-link',
          'ytd-rich-item-renderer a[href*="/watch?v="]',
          '#contents a[href*="/watch?v="]',
        ], idx, 10);
      } else if (host.includes('netflix.com')) {
        clickEnIndice([
          '[data-uia="search-page"] [data-uia="video-card"]',
          '[data-uia="search-page"] .title-card a',
          '[data-uia="video-card"] a',
          '[data-uia="video-card"]',
          '.galleryContent .title-card a',
          '.title-card a',
          'a[role="link"][href*="/watch/"]',
          'a[role="link"][href*="/title/"]',
        ], idx, 8, card => activarTarjetaNetflix(card));
      } else if (host.includes('disneyplus.com')) {
        clickEnIndice(['[data-testid="search-results"] a', 'a[href*="/video/"]', 'a[href*="/browse/"]'], idx, 8);
      } else if (host.includes('max.com')) {
        clickEnIndice(['[data-testid*="tile"] a', 'a[href*="/video/"]'], idx, 8);
      } else if (host.includes('primevideo.com')) {
        clickEnIndice(['[data-testid="card"] a', 'a[href*="/detail/"]'], idx, 8);
      } else if (host.includes('twitch.tv')) {
        clickEnIndice(['a[data-a-target="preview-card-image-link"]', 'article a[href^="/"]'], idx, 8);
      } else if (host.includes('flow.com.ar')) {
        clickEnIndice(['a[href*="/player"]', '.slick-slide a', 'article a'], idx, 8);
      }
    } else if (accion === 'primer_enlace' && host.includes('google.')) {
      clickEnIndice(['#search a:has(h3)', '#rso a:has(h3)'], parseInt(data.indice, 10) || 1, 5);
    } else if (accion === 'like_video') {
      if (host.includes('youtube.com')) {
        clickConEspera([
          'like-button-view-model button',
          '#top-level-buttons-computed like-button-view-model button',
          'ytd-segmented-like-dislike-button-renderer like-button-view-model button',
          'button[aria-label*="Me gusta"]',
          'button[aria-label*="like" i]',
        ], 5);
      }
    } else if (accion === 'ver_comentarios') {
      if (host.includes('youtube.com')) {
        const com = document.querySelector('ytd-comments#comments, #comments');
        if (com) com.scrollIntoView({ behavior: 'smooth', block: 'start' });
        else window.scrollBy({ top: 650, behavior: 'smooth' });
      }
    } else if (accion === 'clic_texto') {
      const normTxt = s => (s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\s+/g, ' ').trim();
      const buscado = normTxt(data.texto);
      if (!buscado) return;
      const candidatos = [...document.querySelectorAll(
        'button, a, [role="button"], [role="tab"], [role="menuitem"], [role="option"], input[type="button"], input[type="submit"], summary'
      )].filter(el => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.height > 0;
      });
      let mejor = null;
      let mejorPuntaje = 0;
      for (const el of candidatos) {
        const textos = [
          normTxt(el.innerText),
          normTxt(el.getAttribute('aria-label')),
          normTxt(el.getAttribute('title')),
          normTxt(el.value),
        ].filter(Boolean);
        for (const t of textos) {
          let pts = 0;
          if (t === buscado) pts = 3;
          else if (t.startsWith(buscado)) pts = 2;
          else if (t.includes(buscado)) pts = 1;
          if (pts > mejorPuntaje) {
            mejorPuntaje = pts;
            mejor = el;
          }
        }
      }
      if (mejor) {
        console.log('[SoulPuente] Clic por texto:', buscado, mejor);
        mejor.scrollIntoView({ block: 'center', behavior: 'smooth' });
        mejor.click();
      } else {
        console.warn('[SoulPuente] No encontré elemento visible con texto:', buscado);
      }
    } else if (accion === 'netflix_ultimo' && host.includes('netflix.com')) {
      if (!location.pathname.startsWith('/browse')) {
        location.href = 'https://www.netflix.com/browse#soul-ultimo';
        return;
      }
      const buscarSeguirViendo = (intentos = 15) => {
        const selectores = [
          '[data-list-context="continueWatching"] a[href*="/watch/"]',
          '[data-list-context="continueWatching"] [data-uia="video-card"]',
          '[data-list-context="continueWatching"] .title-card a',
          '[data-list-context="continueWatching"] a[role="link"]',
          '[data-uia="continue-watching"] a',
          '[data-uia*="continue"] a',
          '[data-uia*="continue"] button',
        ];
        for (const sel of selectores) {
          const el = document.querySelector(sel);
          if (el) {
            console.log('[SoulPuente] Click seguir viendo:', el);
            activarTarjetaNetflix(el);
            return;
          }
        }
        // Búsqueda jerárquica por LoLoMo (.lolomoRow -> h2 / header)
        const filas = Array.from(document.querySelectorAll('.lolomoRow, section, [data-list-context]'));
        for (const fila of filas) {
          const h = fila.querySelector('h2, .rowHeader, .row-header-title, [class*="rowHeader"]');
          const txt = (h?.innerText || '').toLowerCase();
          if (txt.includes('seguir viendo') || txt.includes('continuar viendo') || txt.includes('continue watching')) {
            const target = fila.querySelector('a[href*="/watch/"], [data-uia="video-card"], a[role="link"], a[href*="/title/"], .title-card a, button');
            if (target) {
              console.log('[SoulPuente] Click seguir viendo (lolomoRow):', target);
              activarTarjetaNetflix(target);
              return;
            }
          }
        }
        if (intentos === 11 || intentos === 7) window.scrollBy(0, 450); // Dispara lazy-loading
        const watchLink = document.querySelector('[data-uia="play-button"], a[href*="/watch/"]');
        if (watchLink && intentos < 5) {
          console.log('[SoulPuente] Click primer play/watch:', watchLink);
          activarTarjetaNetflix(watchLink);
          return;
        }
        if (intentos > 0) setTimeout(() => buscarSeguirViendo(intentos - 1), 400);
        else console.warn('[SoulPuente] No encontré "Seguir viendo" en Netflix');
      };
      buscarSeguirViendo();
    } else if (accion === 'perfil_netflix' && host.includes('netflix.com')) {
      const idx = Math.max(0, (data.indice || 1) - 1);
      const intentarPerfil = (intentos = 8) => {
        const grupos = [
          'li.profile a.profile-link',
          '.profiles-gate-container li.profile a',
          '.choose-profile .profile a',
          '[data-uia*="profile-gate"] a',
          '[data-uia*="profile-card"] a, [data-uia*="profile-card"] button',
          '[data-uia*="profile-button"]',
          'li.profile .profile-icon',
          // Fallback genérico: botones/enlaces con avatar o imagen dentro de la pantalla principal
          '#appMountPoint ul li a, #appMountPoint ul li button, #appMountPoint [role="list"] a, #appMountPoint [role="list"] button',
          // Último recurso: cualquier tarjeta/botón grande visible (avatares de perfil)
          'a, button, [role="button"]',
        ];
        for (const sel of grupos) {
          const minDim = sel.startsWith('a, button') ? 50 : 40;
          const visibles = Array.from(document.querySelectorAll(sel)).filter(el => {
            const r = el.getBoundingClientRect();
            const txt = (el.innerText || el.getAttribute('aria-label') || '').toLowerCase();
            return (
              r.width >= minDim &&
              r.height >= minDim &&
              !txt.includes('agregar') &&
              !txt.includes('añadir') &&
              !txt.includes('administrar') &&
              !txt.includes('cerrar')
            );
          });
          if (visibles[idx]) {
            console.log('[SoulPuente] Click perfil', idx + 1, visibles[idx]);
            visibles[idx].click();
            return;
          }
        }
        if (intentos > 0) setTimeout(() => intentarPerfil(intentos - 1), 350);
        else console.warn('[SoulPuente] No encontré perfiles en Netflix');
      };
      intentarPerfil();
    } else if (accion === 'vol_video' && v) {
      v.muted = false;
      v.volume = Math.max(0, Math.min(1, v.volume + (data.delta || 0)));
    } else if (accion === 'play_pause' && v) {
      if (v.paused) v.play();
      else v.pause();
    } else if (accion === 'mute' && v) {
      v.muted = !v.muted;
    } else if (accion === 'seek' && v && !host.includes('netflix.com')) {
      v.currentTime = Math.max(0, v.currentTime + (data.delta || 0));
    } else if (accion === 'ir_minuto' && v) {
      const segs = Math.max(0, Number(data.segundos) || (Number(data.minutos) || 0) * 60);
      if (host.includes('netflix.com')) {
        despertarPlayerNetflix(() => {
          const bar = document.querySelector('[data-uia="timeline-bar"], [data-uia="timeline"]');
          if (!bar || !v.duration) return;
          const r = bar.getBoundingClientRect();
          const frac = Math.max(0, Math.min(0.995, segs / v.duration));
          const cx = r.left + r.width * frac;
          const cy = r.top + r.height / 2;
          for (const ev of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
            bar.dispatchEvent(new MouseEvent(ev, { bubbles: true, cancelable: true, clientX: cx, clientY: cy }));
          }
        });
      } else {
        const dur = Number.isFinite(v.duration) && v.duration > 0 ? v.duration : segs;
        v.currentTime = Math.max(0, Math.min(dur, segs));
      }
    } else if (accion === 'siguiente') {
      if (host.includes('youtube.com')) {
        clickConEspera(['.ytp-next-button'], 3);
      } else if (host.includes('netflix.com')) {
        // Cuando está reproduciendo sin mover el mouse (.inactive), Netflix oculta los controles
        despertarPlayerNetflix(() => {
          clickConEspera([
            '[data-uia="next-episode-seamless-button"]',
            '[data-uia="control-next"]',
            '[data-uia="control-next-episode"]',
            'button[aria-label*="Siguiente episodio"]',
            'button[aria-label*="Siguiente"]',
          ], 8);
        });
      } else if (host.includes('disneyplus.com') || host.includes('max.com') || host.includes('primevideo.com')) {
        clickConEspera(['button[aria-label*="Siguiente"]', 'button[aria-label*="Next"]', '[data-testid*="next"]'], 5);
      }
    } else if (accion === 'anterior') {
      if (host.includes('youtube.com')) {
        const prev = document.querySelector('.ytp-prev-button');
        if (prev && prev.getAttribute('aria-disabled') !== 'true') prev.click();
        else history.back();
      } else if (host.includes('netflix.com')) {
        despertarPlayerNetflix(() => {
          const prev = document.querySelector('[data-uia="control-previous"], button[aria-label*="Anterior"]');
          if (prev) prev.click();
          else abrirEpisodioNetflix(null, -1);
        });
      } else if (host.includes('disneyplus.com') || host.includes('max.com') || host.includes('primevideo.com')) {
        clickConEspera(['button[aria-label*="Anterior"]', 'button[aria-label*="Previous"]', '[data-testid*="prev"]'], 5);
      }
    } else if (accion === 'ir_capitulo') {
      const num = parseInt(data.numero, 10);
      if (host.includes('netflix.com') && num > 0) {
        abrirEpisodioNetflix(num, 0);
      }
    } else if (accion === 'omitir_intro') {
      if (host.includes('netflix.com')) {
        despertarPlayerNetflix(() => {
          const sel = [
            '[data-uia="player-skip-intro"]',
            '[data-uia="player-skip-recap"]',
            'button[aria-label*="Omitir"]',
            'button[aria-label*="Skip"]',
          ];
          const btnTexto = [...document.querySelectorAll('button')].find(b => {
            const t = (b.innerText || '').toLowerCase();
            const r = b.getBoundingClientRect();
            return r.width > 0 && r.height > 0 && (t.includes('omitir intro') || t.includes('omitir resumen') || t.includes('skip intro'));
          });
          if (btnTexto) btnTexto.click();
          else clickConEspera(sel, 6);
        });
      } else if (host.includes('youtube.com')) {
        clickConEspera(['.ytp-skip-ad-button', '.ytp-ad-skip-button-modern'], 3);
      } else if (host.includes('disneyplus.com') || host.includes('max.com') || host.includes('primevideo.com')) {
        clickConEspera([
          'button[aria-label*="Omitir"]',
          'button[aria-label*="Skip"]',
          '.atvwebplayersdk-skipelement-button',
          '[data-testid*="skip"]',
        ], 5);
      }
    } else if (accion === 'scroll') {
      window.scrollBy({ top: data.delta || 500, behavior: 'smooth' });
    } else if (accion === 'scroll_start') {
      detenerScroll();
      const paso = (data.dir || 1) * 2;
      scrollTimer = setInterval(() => {
        if (document.visibilityState !== 'visible') {
          detenerScroll();
          return;
        }
        window.scrollBy(0, paso);
      }, 25);
    } else if (accion === 'scroll_stop') {
      detenerScroll();
    }
  };

  if (location.hostname.includes('netflix.com') && location.hash === '#soul-ultimo') {
    history.replaceState(null, '', location.pathname + location.search);
    ejecutar({ accion: 'netflix_ultimo' });
  }

  setInterval(() => {
    if (document.visibilityState !== 'visible') return;
    GM_xmlhttpRequest({
      method: 'GET',
      url: 'http://127.0.0.1:8765/accion',
      timeout: 350,
      onload: res => {
        try {
          const data = JSON.parse(res.responseText);
          if (data.accion) {
            console.log('[SoulPuente] Acción recibida:', data);
            ejecutar(data);
          }
        } catch (err) {
          console.warn('[SoulPuente] Error parseando respuesta:', err);
        }
      },
      onerror: err => {
        console.warn('[SoulPuente] No conecta con SoulVoz (127.0.0.1:8765):', err);
      },
    });
  }, 350);
})();
