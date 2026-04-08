from flask import Flask, jsonify, render_template_string, request, send_file
from pathlib import Path
import re
import tempfile

import yt_dlp

app = Flask(__name__)

ALLOWED_DOMAINS = {
    "youtube": ["youtube.com", "youtu.be"],
    "instagram": ["instagram.com"],
    "tiktok": ["tiktok.com"],
    "facebook": ["facebook.com", "fb.watch"],
    "linkedin": ["linkedin.com"],
}

HTML = """
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Descargador de Videos</title>
    <style>
      body { font-family: Arial, sans-serif; max-width: 760px; margin: 40px auto; line-height: 1.5; }
      h1 { color: #0b7285; }
      label, input, select, button { display: block; width: 100%; margin-bottom: 10px; }
      input, select, button { padding: 10px; font-size: 14px; }
      .note { color: #555; font-size: 13px; }
    </style>
  </head>
  <body>
    <h1>Descargador de Videos</h1>
    <p>Pega una URL de YouTube, Instagram, TikTok, Facebook o LinkedIn.</p>
    <form method="post" action="/download">
      <label for="platform">Red social</label>
      <select id="platform" name="platform" required>
        <option value="youtube">YouTube</option>
        <option value="instagram">Instagram</option>
        <option value="tiktok">TikTok</option>
        <option value="facebook">Facebook</option>
        <option value="linkedin">LinkedIn</option>
      </select>

      <label for="url">URL del video</label>
      <input id="url" name="url" type="url" required placeholder="https://..." />

      <button type="submit">Descargar</button>
    </form>
    <p class="note">Solo para contenido permitido por derechos de autor y terminos de uso de cada plataforma.</p>
  </body>
</html>
"""


def is_valid_url_for_platform(url: str, platform: str) -> bool:
    if platform not in ALLOWED_DOMAINS:
        return False
    lowered = url.lower().strip()
    return any(domain in lowered for domain in ALLOWED_DOMAINS[platform])


def safe_filename(name: str) -> str:
    # Reemplaza caracteres no permitidos para evitar rutas invalidas.
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", name).strip("._") or "video"


@app.get("/")
def home():
    return render_template_string(HTML)


@app.post("/download")
def download():
    url = request.form.get("url", "").strip()
    platform = request.form.get("platform", "").strip().lower()

    if not url or not platform:
        return jsonify({"error": "Debes enviar platform y url."}), 400

    if not is_valid_url_for_platform(url, platform):
        return jsonify({"error": "La URL no coincide con la red social seleccionada."}), 400

    with tempfile.TemporaryDirectory() as tmp:
        outtmpl = str(Path(tmp) / "%(title).80s.%(ext)s")
        opts = {
            "outtmpl": outtmpl,
            "format": "bestvideo+bestaudio/best",
            "noplaylist": True,
            "quiet": True,
            "merge_output_format": "mp4",
        }

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                downloaded_file = Path(ydl.prepare_filename(info))

                if not downloaded_file.exists():
                    candidates = list(Path(tmp).glob("*"))
                    if not candidates:
                        return jsonify({"error": "No se pudo generar el archivo."}), 500
                    downloaded_file = max(candidates, key=lambda p: p.stat().st_mtime)

                download_name = f"{safe_filename(info.get('title', 'video'))}.mp4"
                return send_file(
                    downloaded_file,
                    as_attachment=True,
                    download_name=download_name,
                    mimetype="video/mp4",
                )
        except Exception as exc:
            return jsonify({"error": f"Fallo al descargar: {exc}"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
