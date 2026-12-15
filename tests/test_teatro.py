"""Testes do ARA 826 Teatro: núcleo, demo, gráfico e servidor."""
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from teatro import core
from teatro.server import criar_servidor

RAIZ = Path(__file__).resolve().parent.parent


class TestParser(unittest.TestCase):
    def test_demo_estrutura(self):
        a = core.analisar_texto(core.TEXTO_DEMO)
        self.assertEqual(a["titulo"], "A Última Sessão")
        self.assertEqual(len(a["atos"]), 2)
        self.assertEqual(a["total_cenas"], 4)
        self.assertEqual(a["total_falas"], 13)
        self.assertEqual(a["total_palavras"], 105)
        self.assertEqual(a["total_rubricas"], 9)

    def test_elenco_por_volume(self):
        a = core.analisar_texto(core.TEXTO_DEMO)
        elenco = [(p["nome"], p["falas"], p["palavras"]) for p in a["personagens"]]
        self.assertEqual(elenco, [("Marina", 5, 39), ("Lia", 4, 34), ("Teo", 4, 32)])

    def test_presenca_e_entradas(self):
        a = core.analisar_texto(core.TEXTO_DEMO)
        self.assertEqual(a["presenca"][0]["personagens"], ["Marina", "Teo"])
        lia = next(p for p in a["personagens"] if p["nome"] == "Lia")
        self.assertEqual(lia["cenas"], [1, 2, 3])
        self.assertEqual(lia["eventos"], [{"tipo": "entra", "cena": 1}])

    def test_saida_e_reentrada(self):
        texto = ("ATO I\nCENA 1\nANA: oi\nCENA 2\nBETO: sozinho\n"
                 "CENA 3\nANA: voltei\nBETO: que bom\n")
        a = core.analisar_texto(texto)
        ana = next(p for p in a["personagens"] if p["nome"] == "Ana")
        self.assertEqual([e["tipo"] for e in ana["eventos"]],
                         ["entra", "sai", "entra"])

    def test_cues_numeradas(self):
        a = core.analisar_texto(core.TEXTO_DEMO)
        self.assertEqual([c["id"] for c in a["cues"]],
                         ["LX1", "SQ1", "LX2", "LX3", "SQ2", "LX4", "SQ3"])

    def test_tempo_estimado(self):
        a = core.analisar_texto(core.TEXTO_DEMO)
        self.assertEqual(core.formatar_duracao(a["segundos_estimados"]), "2min44s")
        cena1 = a["atos"][0]["cenas"][0]
        self.assertEqual(cena1["palavras"], 25)
        self.assertEqual(cena1["segundos"], 44)

    def test_fala_continuada_e_erros(self):
        a = core.analisar_texto("CENA 1\nANA: primeira parte\nsegunda parte\n")
        self.assertEqual(a["atos"][0]["cenas"][0]["falas"][0]["texto"],
                         "primeira parte segunda parte")
        with self.assertRaises(core.ErroTeatro):
            core.analisar_texto("")
        with self.assertRaises(core.ErroTeatro):
            core.analisar_texto("ATO I\nCENA 1\n[só rubrica]\n")


class TestCronogramaEFicha(unittest.TestCase):
    def test_cronograma_regressivo(self):
        c = core.cronograma_ensaios("2026-12-20")
        self.assertEqual(len(c["sessoes"]), 11)
        self.assertEqual(c["sessoes"][0]["data"], "2026-11-15")
        self.assertEqual(c["sessoes"][0]["tipo"], "leitura de mesa")
        self.assertEqual(c["sessoes"][-1]["data"], "2026-12-20")
        self.assertEqual(c["sessoes"][-1]["tipo"], "estreia")

    def test_data_invalida(self):
        with self.assertRaises(core.ErroTeatro):
            core.cronograma_ensaios("20/12/2026")

    def test_ficha(self):
        ficha = core.ficha_producao(core.analisar_texto(core.TEXTO_DEMO), "2026-12-20")
        self.assertEqual(ficha["duracao_estimada"], "2min44s")
        self.assertEqual(len(ficha["cues_luz"]), 4)
        self.assertEqual(len(ficha["cues_som"]), 3)
        texto = core.ficha_texto(ficha)
        self.assertIn("FICHA DE PRODUÇÃO — A Última Sessão", texto)
        self.assertIn("LX4", texto)


class TestDemoEGrafico(unittest.TestCase):
    def test_demo_deterministica(self):
        self.assertEqual(core.relatorio_demo(), core.relatorio_demo())
        d = core.demo()
        self.assertEqual(d["falas"], 13)
        self.assertEqual(d["duracao_estimada"], "2min44s")

    def test_grafico_confere_com_assets(self):
        esperado = (RAIZ / "assets" / "grafico.svg").read_text(encoding="utf-8")
        self.assertEqual(core.grafico_svg(), esperado)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.porta}"

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _get(self, caminho):
        with urllib.request.urlopen(self.base + caminho, timeout=5) as r:
            return r.status, r.read().decode("utf-8")

    def _post(self, caminho, dados):
        req = urllib.request.Request(
            self.base + caminho,
            data=json.dumps(dados).encode("utf-8"),
            headers={"content-type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as erro:
            return erro.code, json.loads(erro.read().decode("utf-8"))

    def test_palco_e_health(self):
        status, html = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("ARA 826", html)
        status, corpo = self._get("/api/health")
        self.assertEqual(json.loads(corpo)["porta"], 8260)

    def test_analisar_e_ensaios(self):
        status, dados = self._post("/api/analisar", {"texto": core.TEXTO_DEMO})
        self.assertEqual(status, 200)
        self.assertEqual(dados["total_falas"], 13)
        status, corpo = self._get("/api/ensaios?estreia=2026-12-20")
        self.assertEqual(len(json.loads(corpo)["sessoes"]), 11)

    def test_erros_400_e_404(self):
        status, _ = self._post("/api/analisar", {"texto": ""})
        self.assertEqual(status, 400)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._get("/api/inexistente")
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
