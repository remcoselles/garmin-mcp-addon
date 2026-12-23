"""Start garmin-mcp en biedt een inlogpagina voor Garmin (met verificatiecode).

De MCP-server luistert op poort 8000. De inlogpagina draait op poort 8099 en is
alleen via Home Assistant (ingress) te openen. Het wachtwoord wordt nergens
opgeslagen; alleen de inlogtokens van Garmin komen in /data.
"""

import asyncio
import html
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import parse_qs

import uvicorn
from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectTooManyRequestsError,
)
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, PlainTextResponse
from starlette.routing import Route

DATA_DIR = "/data"
TOKEN_DIR = os.path.join(DATA_DIR, "garminconnect")
INGRESS_PROXY = "172.30.32.2"  # vast adres van de Home Assistant-ingress
MFA_TIMEOUT = 600


def build_env(options: dict) -> dict:
    env = {
        # /data blijft bewaard bij herstarten en bijwerken.
        "GARMINTOKENS": TOKEN_DIR,
        "GARMIN_MCP_TRANSPORT": "streamable-http",
        "GARMIN_MCP_HOST": "0.0.0.0",
        "GARMIN_MCP_PORT": "8000",
        # Zonder sessies: anders faalt de eerste aanroep na 30 minuten stilte.
        "GARMIN_MCP_STATELESS_HTTP": "true",
    }
    if options.get("disabled_tools"):
        env["GARMIN_DISABLED_TOOLS"] = options["disabled_tools"]
    return env


class Server:
    """Het garmin-mcp-proces. Valt het onverwacht uit, dan stopt de add-on."""

    def __init__(self, env: dict):
        self._env = {**os.environ, **env}
        self._process = None

    def start(self) -> None:
        self._process = subprocess.Popen(["garmin-mcp"], env=self._env)
        threading.Thread(target=self._watch, args=(self._process,), daemon=True).start()

    def stop(self) -> None:
        process, self._process = self._process, None
        if process:
            process.terminate()
            try:
                process.wait(10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    def _watch(self, process) -> None:
        code = process.wait()
        if process is self._process:
            print(f"garmin-mcp is gestopt (code {code}).", file=sys.stderr, flush=True)
            os._exit(1)

    def status(self) -> str:
        """ready, pending of failed; pending zolang de server nog opstart."""
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/readyz", timeout=3) as r:
                return json.load(r)["status"]
        except urllib.error.HTTPError as error:
            return json.load(error)["status"]
        except OSError:
            return "pending"


class Login:
    """Inloggen in twee stappen: wachtwoord, daarna zo nodig de code."""

    def __init__(self, server: Server):
        self._server = server
        self._lock = threading.Lock()
        self._garmin = None
        self._since = 0.0

    @property
    def needs_code(self) -> bool:
        return self._garmin is not None and time.monotonic() - self._since < MFA_TIMEOUT

    def begin(self, email: str, password: str) -> None:
        with self._lock:
            self._garmin = None
            garmin = Garmin(email=email, password=password, return_on_mfa=True)
            result, _ = garmin.client.login(email, password, return_on_mfa=True)
            if result == "needs_mfa":
                self._garmin, self._since = garmin, time.monotonic()
            else:
                self._save(garmin)

    def finish(self, code: str) -> None:
        with self._lock:
            if not self.needs_code:
                self._garmin = None
                raise GarminConnectAuthenticationError("code verlopen")
            self._garmin.client.resume_login(None, code)
            garmin, self._garmin = self._garmin, None
            self._save(garmin)

    def _save(self, garmin) -> None:
        # Eerst controleren of de nieuwe tokens werken, dan pas de oude vervangen.
        new = TOKEN_DIR + ".new"
        shutil.rmtree(new, ignore_errors=True)
        os.makedirs(new, mode=0o700)
        try:
            garmin.client.dump(new)
            Garmin().login(new)
            self._server.stop()
            try:
                shutil.rmtree(TOKEN_DIR, ignore_errors=True)
                os.replace(new, TOKEN_DIR)
            finally:
                self._server.start()
        finally:
            shutil.rmtree(new, ignore_errors=True)


STATUS_TEXT = {
    "ready": "Verbonden met Garmin.",
    "pending": "Bezig met verbinden. Ververs de pagina over een paar tellen.",
    "failed": "Niet verbonden met Garmin. Log hieronder in.",
}

PAGE = """<!doctype html><html lang="nl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Garmin MCP</title>
<style>:root{{color-scheme:light dark}}body{{font:16px system-ui;max-width:24rem;margin:2rem auto;padding:0 1rem}}
label{{display:block;margin:1rem 0}}input,button{{font:inherit;width:100%;padding:.6rem;box-sizing:border-box}}
.error{{color:#d33}}</style><h1>Garmin MCP</h1><p>{status}</p>{error}{form}</html>"""

LOGIN_FORM = """<form method="post">
<label>E-mailadres<input name="email" type="email" autocomplete="username" required></label>
<label>Wachtwoord<input name="password" type="password" autocomplete="current-password" required></label>
<button>Inloggen</button></form><p>Je wachtwoord wordt niet opgeslagen.</p>"""

CODE_FORM = """<form method="post">
<label>Code van Garmin<input name="code" inputmode="numeric" autocomplete="one-time-code" required autofocus></label>
<button>Bevestigen</button></form>
<form method="post"><p><button name="restart" value="1">Opnieuw beginnen</button></p></form>"""


def explain(error: Exception) -> str:
    if isinstance(error, GarminConnectTooManyRequestsError):
        return "Garmin blokkeert tijdelijk nieuwe pogingen. Wacht een uur en probeer het dan opnieuw."
    if isinstance(error, GarminConnectAuthenticationError):
        return "Garmin weigerde de inlog. Controleer je gegevens of de code."
    return f"Inloggen lukte niet ({type(error).__name__}). Probeer het later opnieuw."


def build_app(server: Server) -> Starlette:
    login = Login(server)

    def submit(form: dict) -> None:
        if "restart" in form:
            login._garmin = None
        elif "code" in form:
            login.finish(form["code"].strip())
        elif form.get("email") and form.get("password"):
            login.begin(form["email"].strip(), form["password"])

    async def page(request):
        if request.client is None or request.client.host != INGRESS_PROXY:
            return PlainTextResponse("Open deze pagina via Home Assistant.", 403)
        error = ""
        if request.method == "POST":
            body = (await request.body()).decode()
            form = {key: values[0] for key, values in parse_qs(body).items()}
            try:
                await asyncio.to_thread(submit, form)
            except Exception as exc:  # noqa: BLE001 - tonen in plaats van een foutpagina
                print(f"Inloggen bij Garmin mislukt: {type(exc).__name__}", file=sys.stderr, flush=True)
                error = f'<p class="error">{html.escape(explain(exc))}</p>'
        if login.needs_code:
            status, form_html = "Garmin heeft je een code gestuurd, of vraagt die uit je app.", CODE_FORM
        else:
            status = STATUS_TEXT[await asyncio.to_thread(server.status)]
            form_html = LOGIN_FORM
        return HTMLResponse(
            PAGE.format(status=status, error=error, form=form_html),
            headers={"Cache-Control": "no-store"},
        )

    return Starlette(routes=[Route("/", page, methods=["GET", "POST"])])


def main() -> None:
    with open(os.path.join(DATA_DIR, "options.json"), encoding="utf-8") as f:
        server = Server(build_env(json.load(f)))
    server.start()
    try:
        uvicorn.run(
            build_app(server), host="0.0.0.0", port=8099,
            proxy_headers=False, access_log=False, log_level="warning",
        )
    finally:
        server.stop()


if __name__ == "__main__":
    main()
