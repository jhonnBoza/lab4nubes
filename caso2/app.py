from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

ONPE_URL = "https://consultaelectoral.onpe.gob.pe/inicio"
ONPE_RESULT_URL = "https://consultaelectoral.onpe.gob.pe/mi-local-de-votacion"


@dataclass
class ResultadoConsulta:
    es_miembro_mesa: bool
    dni: str
    ubicacion: Optional[str]
    direccion_local: Optional[str]
    mensaje: str


HTML = """
<!doctype html>
<html lang="es">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Consulta ONPE - Miembro de Mesa</title>
    <style>
      body { font-family: Arial, sans-serif; max-width: 780px; margin: 40px auto; line-height: 1.45; }
      h1 { color: #0b7285; }
      input, button { width: 100%; padding: 10px; font-size: 14px; margin-top: 8px; margin-bottom: 12px; }
      .card { border: 1px solid #d9d9d9; border-radius: 10px; padding: 14px; background: #fafafa; }
      .ok { color: #177245; font-weight: bold; }
      .no { color: #b42318; font-weight: bold; }
      .small { color: #666; font-size: 13px; }
      .warn { background: #fff3cd; border: 1px solid #ffec99; padding: 10px; border-radius: 8px; }
    </style>
  </head>
  <body>
    <h1>Consulta ONPE</h1>
    <p>Ingresa el DNI para consultar si eres miembro de mesa.</p>
    <form method="post" action="/consultar">
      <label for="dni">DNI</label>
      <input id="dni" name="dni" maxlength="8" minlength="8" pattern="[0-9]{8}" required placeholder="12345678" />
      <button type="submit">Consultar</button>
    </form>

    {% if resultado %}
      <div class="card">
        <p class="{{ 'ok' if resultado.es_miembro_mesa else 'no' }}">
          {{ 'SI es miembro de mesa' if resultado.es_miembro_mesa else 'NO es miembro de mesa' }}
        </p>
        <p><strong>DNI:</strong> {{ resultado.dni }}</p>
        <p><strong>Ubicacion:</strong> {{ resultado.ubicacion or 'No disponible' }}</p>
        <p><strong>Direccion del local de votacion:</strong> {{ resultado.direccion_local or 'No disponible' }}</p>
      </div>
    {% endif %}

    <p class="small">Fuente: <a href="{{ onpe_url }}" target="_blank">{{ onpe_url }}</a></p>
  </body>
</html>
"""


def limpiar_texto(texto: str) -> str:
    return re.sub(r"\s+", " ", texto or "").strip()


def detectar_miembro(texto_global: str) -> Optional[bool]:
    t = texto_global.lower()
    positivos = [
        "miembro de mesa",
        "fuiste seleccionado",
        "es miembro de mesa",
    ]
    negativos = [
        "no eres miembro de mesa",
        "no fue seleccionado",
        "no es miembro de mesa",
    ]
    if any(p in t for p in negativos):
        return False
    if any(p in t for p in positivos):
        return True
    return None


def extraer_campo(texto_global: str, etiquetas: list[str]) -> Optional[str]:
    for etiqueta in etiquetas:
        patron = rf"{etiqueta}\s*[:\-]\s*([^\n\r]+)"
        m = re.search(patron, texto_global, flags=re.IGNORECASE)
        if m:
            return limpiar_texto(m.group(1))
    return None


def consultar_onpe(dni: str) -> ResultadoConsulta:
    try:
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
                )
            }
        )
        textos = []
        for url in (ONPE_URL, ONPE_RESULT_URL):
            resp = session.get(url, timeout=25)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            textos.append(soup.get_text("\n"))
        texto = limpiar_texto("\n".join(textos))

        es_miembro = detectar_miembro(texto)
        ubicacion = extraer_campo(texto, ["ubicacion", "region/provincia/distrito", "distrito"])
        direccion = extraer_campo(texto, ["direccion del local de votacion", "local de votacion", "direccion"])

        if es_miembro is None and not ubicacion and not direccion:
            return ResultadoConsulta(
                es_miembro_mesa=False,
                dni=dni,
                ubicacion=None,
                direccion_local=None,
                mensaje=(
                    "No se pudo extraer informacion automatica desde ONPE. "
                    "El portal usa protecciones (captcha/flujo JS) y puede bloquear consultas automatizadas."
                ),
            )

        return ResultadoConsulta(
            es_miembro_mesa=bool(es_miembro),
            dni=dni,
            ubicacion=ubicacion,
            direccion_local=direccion,
            mensaje="Consulta procesada correctamente.",
        )
    except Exception as exc:
        return ResultadoConsulta(
            es_miembro_mesa=False,
            dni=dni,
            ubicacion=None,
            direccion_local=None,
            mensaje=f"Error durante la consulta: {exc}",
        )


@app.get("/")
def index():
    return render_template_string(HTML, resultado=None, onpe_url=ONPE_URL)


@app.post("/consultar")
def consultar():
    dni = (request.form.get("dni") or "").strip()
    if not re.fullmatch(r"\d{8}", dni):
        return render_template_string(
            HTML,
            resultado=ResultadoConsulta(
                es_miembro_mesa=False,
                dni=dni,
                ubicacion=None,
                direccion_local=None,
                mensaje="DNI invalido. Debe tener 8 digitos.",
            ),
            onpe_url=ONPE_URL,
        )

    resultado = consultar_onpe(dni)
    return render_template_string(HTML, resultado=resultado, onpe_url=ONPE_URL)


@app.get("/api/consultar")
def consultar_api():
    dni = (request.args.get("dni") or "").strip()
    if not re.fullmatch(r"\d{8}", dni):
        return jsonify({"error": "DNI invalido. Debe tener 8 digitos."}), 400
    resultado = consultar_onpe(dni)
    return jsonify(resultado.__dict__)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
