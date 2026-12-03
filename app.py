"""Локальный приём учебных материалов."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

app = Flask(__name__)
LIMIT = 10 * 1024 * 1024
SIGNATURES = {".pdf": b"%PDF-", ".png": bytes.fromhex("89504e470d0a1a0a"),
              ".jpg": bytes.fromhex("ffd8ff"), ".jpeg": bytes.fromhex("ffd8ff")}
app.config.update(MAX_CONTENT_LENGTH=LIMIT + 65536,
                  UPLOAD_DIR=Path(__file__).parent / "uploads")


def reject(message, status):
    return jsonify(error=message), status


@app.errorhandler(RequestEntityTooLarge)
def oversized(_error):
    return reject("Превышен допустимый размер запроса.", 413)


@app.get("/")
def index():
    return render_template("index.html", limit=LIMIT, extensions=list(SIGNATURES))


@app.post("/api/uploads")
def upload():
    parts = list(request.files.items(multi=True))
    if len(parts) != 1 or parts[0][0] != "file":
        return reject("Выберите один файл.", 400)
    file = parts[0][1]
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in SIGNATURES:
        return reject("Разрешены только PDF, PNG и JPEG.", 415)
    first = file.stream.read(8)
    if not first:
        return reject("Файл пуст.", 400)
    if not first.startswith(SIGNATURES[suffix]):
        return reject("Содержимое файла не соответствует расширению.", 415)
    folder = Path(app.config["UPLOAD_DIR"])
    temporary = None
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=folder, suffix=".part", delete=False) as output:
            temporary = Path(output.name)
            size = len(first)
            output.write(first)
            while chunk := file.stream.read(65536):
                size += len(chunk)
                if size > LIMIT:
                    return reject("Размер файла превышает 10 МиБ.", 413)
                output.write(chunk)
        identifier = uuid4().hex
        os.replace(temporary, folder / (identifier + suffix))
        return jsonify(id=identifier, size=size), 201
    except OSError:
        return reject("Не удалось сохранить файл на диске.", 500)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
