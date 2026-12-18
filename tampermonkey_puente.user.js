// ==UserScript==
// @name         Soul Voz - Puente Navegador
// @namespace    https://tampermonkey.net/
// @version      1.0
// @description  Permite que Soul Voz seleccione el primer video de YouTube o primer enlace de Google en la pestaña activa
// @author       Lau
// @match        https://www.youtube.com/*
// @match        https://www.google.com/*
// @match        https://www.google.com.ar/*
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @run-at       document-idle
// ==/UserScript==

(function () {
  'use strict';
  if (window.top !== window.self) return;

  const ejecutar = accion => {
    if (accion === 'primer_video' && location.hostname.includes('youtube.com')) {
      const el = document.querySelector('ytd-video-renderer a#video-title, ytd-video-renderer a#thumbnail');
      if (el) el.click();
    } else if (accion === 'primer_enlace' && location.hostname.includes('google.')) {
      const el = document.querySelector('#search a:has(h3), #rso a:has(h3)');
      if (el) el.click();
    }
  };

  setInterval(() => {
    if (document.visibilityState !== 'visible') return;
    GM_xmlhttpRequest({
      method: 'GET',
      url: 'http://127.0.0.1:8765/accion',
      timeout: 350,
      onload: res => {
        try {
          const data = JSON.parse(res.responseText);
          if (data.accion) ejecutar(data.accion);
        } catch (_) {}
      },
    });
  }, 400);
})();
