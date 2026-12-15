"""server.py — HTTP local do ARA 826, só em 127.0.0.1:8260.

GET / (palco italiano), GET /api/health, GET /api/demo,
POST /api/analisar, GET /api/ensaios?estreia=AAAA-MM-DD,
POST /api/ficha.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import core
from .web import pagina_html

PORTA_PADRAO = 8260
LIMITE_CORPO = 256 * 1024


class Manipulador(BaseHTTPRequestHandler):
    server_version = "ARA826/1.0"

    def log_message(self, formato, *args):  # silêncio no terminal
        pass

    def _json(self, status, dados):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(corpo)))
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _ler_json(self):
        tamanho = int(self.headers.get("content-length") or 0)
        if tamanho > LIMITE_CORPO:
            raise core.ErroTeatro("corpo da requisição grande demais")
        bruto = self.rfile.read(tamanho) if tamanho else b""
        if not bruto.strip():
            return {}
        try:
            dados = json.loads(bruto.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise core.ErroTeatro("JSON inválido no corpo da requisição")
        if not isinstance(dados, dict):
            raise core.ErroTeatro("o corpo precisa ser um objeto JSON")
        return dados

    def do_GET(self):
        url = urlparse(self.path)
        try:
            if url.path == "/":
                corpo = pagina_html().encode("utf-8")
                self.send_response(200)
                self.send_header("content-type", "text/html; charset=utf-8")
                self.send_header("content-length", str(len(corpo)))
                self.send_header("cache-control", "no-store")
                self.end_headers()
                self.wfile.write(corpo)
            elif url.path == "/api/health":
                self._json(200, {"ok": True, "agente": "ARA 826 Teatro",
                                 "porta": PORTA_PADRAO})
            elif url.path == "/api/demo":
                self._json(200, core.demo())
            elif url.path == "/api/ensaios":
                estreia = parse_qs(url.query).get("estreia", [""])[0]
                if not estreia:
                    raise core.ErroTeatro("informe ?estreia=AAAA-MM-DD")
                self._json(200, core.cronograma_ensaios(estreia))
            elif url.path.startswith("/api/"):
                self._json(404, {"ok": False, "erro": f"rota desconhecida: GET {url.path}"})
            else:
                self._json(404, {"ok": False, "erro": "não encontrado"})
        except core.ErroTeatro as erro:
            self._json(400, {"ok": False, "erro": str(erro)})

    def do_POST(self):
        url = urlparse(self.path)
        try:
            if url.path == "/api/analisar":
                dados = self._ler_json()
                self._json(200, core.analisar_texto(str(dados.get("texto", ""))))
            elif url.path == "/api/ficha":
                dados = self._ler_json()
                analise = core.analisar_texto(str(dados.get("texto", "")))
                ficha = core.ficha_producao(analise, dados.get("estreia") or None)
                ficha["texto"] = core.ficha_texto(ficha)
                self._json(200, ficha)
            elif url.path.startswith("/api/"):
                self._json(404, {"ok": False, "erro": f"rota desconhecida: POST {url.path}"})
            else:
                self._json(404, {"ok": False, "erro": "não encontrado"})
        except core.ErroTeatro as erro:
            self._json(400, {"ok": False, "erro": str(erro)})


def criar_servidor(porta=PORTA_PADRAO):
    return ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)


def servir(porta=PORTA_PADRAO):
    servidor = criar_servidor(porta)
    print(f"ARA 826 Teatro — palco em http://127.0.0.1:{porta}/ (Ctrl+C para fechar a cortina)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
    return 0
