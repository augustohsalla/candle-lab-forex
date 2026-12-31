"""Acesso pelo celular: senha, sessões e Tailscale (rede privada, só os seus aparelhos).
A senha fica só neste computador, em dados/acesso.json, e nunca em texto puro."""
import hashlib
import json
import os
import secrets
import subprocess
import time
from pathlib import Path

PORTA_CELULAR = 8766          # só o Tailscale encaminha para cá; aqui a senha é sempre exigida
ERROS_PERMITIDOS = 5
BLOQUEIO = 15 * 60            # segundos
DURACAO = 7 * 24 * 3600


def resumo(texto):
    return hashlib.sha256(texto.encode()).hexdigest()


def qr_svg(texto):
    """QR code gerado aqui mesmo (biblioteca segno). Sem ela, o painel mostra só o endereço."""
    try:
        import segno
    except ImportError:
        return ""
    return segno.make(texto, error="m").svg_inline(scale=5, border=4, dark="black", light="white")


class Acesso:
    def __init__(self, raiz):
        self.arquivo = Path(raiz) / "dados" / "acesso.json"
        self.erros, self.bloqueado_ate, self.par = 0, 0, None
        self.endereco = ""

    def dados(self):
        try:
            return json.loads(self.arquivo.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None

    def definir_senha(self, senha):
        if not isinstance(senha, str) or len(senha) < 8:
            raise ValueError("Use pelo menos 8 caracteres.")
        sal = secrets.token_bytes(16)
        self.arquivo.parent.mkdir(exist_ok=True)
        # senha nova derruba quem estava dentro
        self._gravar({"sal": sal.hex(), "hash": self._hash(senha, sal), "sessoes": {}})
        self.par = None

    def _gravar(self, dados):
        self.arquivo.write_text(json.dumps(dados), encoding="utf-8")

    def nova_sessao(self):
        """Grava só o resumo da sessão, para o celular continuar dentro se o robô reiniciar."""
        sessao, d = secrets.token_urlsafe(32), self.dados()
        vivas = {k: v for k, v in d.get("sessoes", {}).items() if v > time.time()}
        d["sessoes"] = {**vivas, resumo(sessao): time.time() + DURACAO}
        self._gravar(d)
        return sessao

    def par_ativo(self):
        return bool(self.par and self.par[1] > time.time())

    def novo_par(self, segundos=60):
        """Autorização que vai dentro do QR code: um uso só e vida curta (30 s a 5 min)."""
        codigo = secrets.token_urlsafe(24)
        self.par = (resumo(codigo), time.time() + segundos)
        return codigo

    def parear(self, codigo):
        par = self.par
        if not (par and self.dados() and par[1] > time.time() and secrets.compare_digest(par[0], resumo(str(codigo)))):
            return None
        self.par = None
        return self.nova_sessao()

    @staticmethod
    def _hash(senha, sal):
        return hashlib.pbkdf2_hmac("sha256", senha.encode(), sal, 300_000).hex()

    def entrar(self, senha):
        """Devolve (sessão, "") ou (None, motivo)."""
        d = self.dados()
        if not d:
            return None, "Crie a senha no painel do computador primeiro."
        if time.time() < self.bloqueado_ate:
            return None, "Muitas tentativas. Espere 15 minutos."
        if not secrets.compare_digest(self._hash(str(senha), bytes.fromhex(d["sal"])), d["hash"]):
            self.erros += 1
            if self.erros >= ERROS_PERMITIDOS:
                self.erros, self.bloqueado_ate = 0, time.time() + BLOQUEIO
            return None, "Senha incorreta."
        self.erros = 0
        return self.nova_sessao(), ""

    def valida(self, cookie):
        sessoes = (self.dados() or {}).get("sessoes", {})
        for parte in (cookie or "").split(";"):
            nome, _, valor = parte.strip().partition("=")
            if nome == "sessao" and sessoes.get(resumo(valor), 0) > time.time():
                return True
        return False

    def ligar_tailscale(self):
        """Publica a porta do celular só na sua rede Tailscale (nunca na internet aberta)."""
        exe = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tailscale" / "tailscale.exe"
        if not exe.is_file():
            return "Instale o Tailscale neste computador (tailscale.com/download) e abra o robô de novo."
        try:
            subprocess.run([str(exe), "serve", "--bg", str(PORTA_CELULAR)], capture_output=True, timeout=20, check=True)
            s = subprocess.run([str(exe), "status", "--json"], capture_output=True, timeout=10, check=True)
            nome = json.loads(s.stdout)["Self"]["DNSName"].rstrip(".")
        except (subprocess.SubprocessError, OSError, KeyError, ValueError):
            return f'O Tailscale não respondeu. Rode no Prompt de Comando: tailscale serve --bg {PORTA_CELULAR}'
        self.endereco = f"https://{nome}"
        return ""


PAGINA_SENHA = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Candle Lab</title>
<style>body{background:#0a0e14;color:#d7dee8;font:16px system-ui;display:grid;gap:12px;max-width:320px;margin:15vh auto;padding:0 16px}
input,button{font:inherit;padding:12px;border-radius:6px;border:1px solid #2a3647;background:#111823;color:#d7dee8}
button{background:#26d07c;color:#06120c;font-weight:600;border:0}</style></head><body>
<b>CANDLE LAB</b><form method="post" action="/entrar" style="display:grid;gap:12px">
<input type="password" name="senha" placeholder="Senha" autocomplete="current-password" required>
<button>Entrar</button></form><p>__AVISO__</p></body></html>"""


PAGINA_PAR = PAGINA_SENHA.split("<form")[0] + """<form method="post" action="/parear" style="display:grid;gap:12px">
<input type="hidden" name="c" value="__CODIGO__"><button>Entrar neste aparelho</button></form></body></html>"""
