// ==UserScript==
// @name         Soul Voz - Puente Navegador
// @namespace    https://tampermonkey.net/
// @version      1.2
// @description  Permite que Soul Voz interactúe con la pestaña activa (primer resultado, Netflix, volumen de video)
// @author       Lau
// @match        https://www.youtube.com/*
// @match        https://www.google.com/*
// @match        https://www.google.com.ar/*
// @match        https://www.netflix.com/*
// @match        https://www.directvgo.com/*
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @run-at       document-idle
// ==/UserScript==

(function () {
  'use strict';
  if (window.top !== window.self) return;

  const clickConEspera = (selectores, intentos = 20) => {
    for (const sel of selectores) {
      const lista = document.querySelectorAll(sel);
      for (const el of lista) {
        const rect = el.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
          el.click();
          return;
        }
      }
    }
    if (intentos > 0) {
      setTimeout(() => clickConEspera(selectores, intentos - 1), 400);
    }
  };

  const ejecutar = data => {
    const accion = data.accion;
    if (accion === 'primer_video') {
      if (location.hostname.includes('youtube.com')) {
        clickConEspera([
          'ytd-video-renderer a#video-title',
          'ytd-video-renderer a#thumbnail',
          'yt-lockup-view-model a[href*="/watch?v="]',
          'ytd-rich-item-renderer a[href*="/watch?v="]',
          '#contents a[href*="/watch?v="]',
        ], 8);
      } else if (location.hostname.includes('netflix.com')) {
        clickConEspera(['[data-uia="search-page"] .title-card a', '.galleryContent .title-card a', '.title-card a'], 8);
      }
    } else if (accion === 'primer_enlace' && location.hostname.includes('google.')) {
      clickConEspera(['#search a:has(h3)', '#rso a:has(h3)'], 5);
    } else if (accion === 'netflix_ultimo' && location.hostname.includes('netflix.com')) {
      clickConEspera([
        '[data-list-context="continueWatching"] .title-card a',
        '[data-list-context="continueWatching"] a.slider-refocus',
        '[data-uia="continue-watching"] a',
      ], 20);
    } else if (accion === 'vol_video') {
      const v = document.querySelector('video');
      if (v) {
        v.muted = false;
        v.volume = Math.max(0, Math.min(1, v.volume + (data.delta || 0)));
      }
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
          if (data.accion) ejecutar(data);
        } catch (_) {}
      },
    });
  }, 650);
})();
