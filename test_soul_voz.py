import queue
import threading
import unittest
from unittest.mock import patch

import soul_voz


def crear_app_prueba():
    """Crea una instancia de SoulVozApp sin levantar ventana Tkinter ni micrófono."""
    app = soul_voz.SoulVozApp.__new__(soul_voz.SoulVozApp)
    app.comandos, app.gramatica = soul_voz.compilar_comandos(soul_voz.COMANDOS_FILE, soul_voz.GRAMATICA_BASE)
    app.dormido = False
    app.pausado = False
    app.cerrando = False
    app.scrolleando = False
    app.armado_hasta = 0.0
    app.busqueda_pendiente = None
    app._ultimo_parcial_busq = ("", 0.0)
    app.dictado_pendiente = 0.0
    app._ultimo_parcial_dict = ("", 0.0)
    app.ultima_busqueda_yt = None
    app.accion_pendiente = None
    app.accion_lock = threading.Lock()
    app.tts_q = queue.Queue()
    app.var_tts = type("V", (), {"get": lambda self: False})()
    app.root = type("R", (), {"after": lambda self, _ms, fn: fn()})()
    app._ultimo_estado_ui = None
    app.eventos = []

    app._ui = lambda fn: fn()
    app._set_estado = lambda txt, det="", col="", pill=None: app.eventos.append(("estado", txt, det))
    app._hablar = lambda _msg: None
    app._abrir_faltantes = lambda cmd: app.eventos.append(("abrir", cmd["nombre"]))
    app._buscar = lambda plat, q: app.eventos.append(("buscar", plat, q))
    app._seleccionar_primero = lambda tipo, indice=1: app.eventos.append(("primero", tipo, indice))
    app._ajustar_volumen_video = lambda subir, pct, fallback_pc=True: app.eventos.append(("vol_video", subir, pct, fallback_pc))
    app._enviar_puente_con_fallback = lambda payload, fb=None: app.eventos.append(("puente", payload))
    return app


class TestSoulVoz(unittest.TestCase):
    def test_texto_a_numero(self):
        self.assertEqual(soul_voz.texto_a_numero("30"), 30)
        self.assertEqual(soul_voz.texto_a_numero("un veinte"), 20)
        self.assertEqual(soul_voz.texto_a_numero("treinta y cinco"), 35)
        self.assertEqual(soul_voz.texto_a_numero("cien"), 100)
        self.assertIsNone(soul_voz.texto_a_numero("hola"))

    def test_normalizar_plataforma(self):
        self.assertEqual(soul_voz.normalizar_plataforma("youtube"), "youtube")
        self.assertEqual(soul_voz.normalizar_plataforma("ne flix"), "netflix")
        self.assertEqual(soul_voz.normalizar_plataforma("disney plus"), "disney")
        self.assertEqual(soul_voz.normalizar_plataforma("hbo"), "max")

    def test_todo_gran_hermano_variantes(self):
        app = crear_app_prueba()
        self.assertTrue(app._procesar("soul todo eran gran hermano", True))
        self.assertIn(("abrir", "Todo lo de Gran Hermano"), app.eventos)

    def test_ultimo_netflix_variantes(self):
        app = crear_app_prueba()
        with patch.object(app, "_ultimo_netflix") as mock_ult:
            self.assertTrue(app._procesar("soul pon lo ultimo de netflix", True))
            mock_ult.assert_called_once()

    def test_seleccionar_primer_video_inmediato(self):
        app = crear_app_prueba()
        self.assertTrue(app._procesar("soul selecciona el primer video", False))
        self.assertIn(("primero", "primer_video", 1), app.eventos)

        self.assertTrue(app._procesar("soul seleccionar el segundo video", True))
        self.assertIn(("primero", "primer_video", 2), app.eventos)

        self.assertTrue(app._procesar("soul tercer enlace", True))
        self.assertIn(("primero", "primer_enlace", 3), app.eventos)

        self.assertTrue(app._procesar("soul dale like", True))
        self.assertIn(("puente", {"accion": "like_video"}), app.eventos)

        self.assertTrue(app._procesar("soul ver comentarios", True))
        self.assertIn(("puente", {"accion": "ver_comentarios"}), app.eventos)

    def test_buscar_en_youtube(self):
        app = crear_app_prueba()
        self.assertTrue(app._procesar("soul busca en youtube musica relajante", True))
        self.assertIn(("buscar", "youtube", "musica relajante"), app.eventos)

    def test_volumen_sin_soul_pc_y_video(self):
        app = crear_app_prueba()
        with patch.object(soul_voz, "cambiar_volumen_pc") as mock_vol:
            self.assertTrue(app._procesar("sube el volumen un treinta por ciento de mi pc", True))
            mock_vol.assert_called_once_with(True, 30)

        self.assertTrue(app._procesar("baja el volumen un 20 por ciento", True))
        self.assertIn(("vol_video", False, 20, True), app.eventos)

    def test_scroll_continuo_y_freno(self):
        app = crear_app_prueba()
        self.assertTrue(app._procesar("scrolea para abajo", True))
        self.assertTrue(app.scrolleando)
        self.assertIn(("puente", {"accion": "scroll_start", "dir": 1}), app.eventos)

        # Mientras scrollea, "para" sin Soul frena incluso en parcial
        self.assertTrue(app._procesar("para", False))
        self.assertFalse(app.scrolleando)
        self.assertIn(("puente", {"accion": "scroll_stop"}), app.eventos)

        self.assertTrue(app._procesar("scrolea para arriba", True))
        self.assertTrue(app.scrolleando)
        self.assertIn(("puente", {"accion": "scroll_start", "dir": -1}), app.eventos)

    def test_pestanas_y_perfil_netflix(self):
        app = crear_app_prueba()
        with patch.object(soul_voz, "seleccionar_pestana_navegador", return_value=True) as mock_tab:
            self.assertTrue(app._procesar("soul selecciona la segunda pestana", True))
            mock_tab.assert_called_with(2)

            self.assertTrue(app._procesar("soul ultima pestana", True))
            mock_tab.assert_called_with(-1)

            self.assertTrue(app._procesar("soul penultima pestana", True))
            mock_tab.assert_called_with(-2)

            self.assertTrue(app._procesar("soul selecciona la pestana youtube", True))
            mock_tab.assert_called_with(nombre="youtube")

        self.assertTrue(app._procesar("soul toca suscribirse", True))
        self.assertIn(("puente", {"accion": "clic_texto", "texto": "suscribirse"}), app.eventos)

        with patch.object(soul_voz, "cerrar_pestana_navegador", return_value=True) as mock_close:
            self.assertTrue(app._procesar("soul cierra la pestana", True))
            mock_close.assert_called_once_with(None)

        self.assertTrue(app._procesar("soul selecciona el tercer perfil", True))
        self.assertIn(("puente", {"accion": "perfil_netflix", "indice": 3}), app.eventos)

    def test_dictado_texto(self):
        app = crear_app_prueba()
        with patch.object(soul_voz, "pegar_texto") as mock_pegar:
            self.assertTrue(app._procesar("soul escribi hola como estas", True))
            mock_pegar.assert_called_once_with(app.root, "hola como estas ")

    def test_dormir_bloquea_comandos_sin_wake(self):
        app = crear_app_prueba()
        self.assertTrue(app._procesar("soul dormir", True))
        self.assertTrue(app.dormido)
        self.assertFalse(app._procesar("sube el volumen", True))
        self.assertTrue(app._procesar("soul despertar", True))
        self.assertFalse(app.dormido)

    def test_capitulos_omitir_intro_y_america(self):
        app = crear_app_prueba()
        self.assertTrue(app._procesar("soul omitir intro", True))
        self.assertIn(("puente", {"accion": "omitir_intro"}), app.eventos)

        self.assertTrue(app._procesar("soul capitulo anterior", True))
        self.assertIn(("puente", {"accion": "anterior"}), app.eventos)

        # Parcial en capítulo no dispara prematuramente (evita confusión 3 -> 13)
        self.assertFalse(app._procesar("soul ve al capitulo trece", False))
        self.assertTrue(app._procesar("soul ve al capitulo 3", True))
        self.assertIn(("puente", {"accion": "ir_capitulo", "numero": 3}), app.eventos)

        self.assertTrue(app._procesar("soul ve al minuto 15", True))
        self.assertIn(("puente", {"accion": "ir_minuto", "minutos": 15, "segundos": 900}), app.eventos)

        self.assertTrue(app._procesar("soul tercer capitulo", True))
        self.assertIn(("puente", {"accion": "ir_capitulo", "numero": 3}), app.eventos)

        self.assertTrue(app._procesar("soul america tv", True))
        self.assertIn(("abrir", "América TV"), app.eventos)


if __name__ == "__main__":
    unittest.main()
