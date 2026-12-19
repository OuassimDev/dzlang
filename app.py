import os

from flask import Flask, jsonify, request, send_from_directory

from compiler import compile_source, run_source

app = Flask(__name__)
HERE = os.path.dirname(os.path.abspath(__file__))


@app.get("/")
def home():
    return send_from_directory(HERE, "index.html")


def read_code(data):
    code = str(data.get("code", ""))
    if len(code) > 200_000:
        return None
    return code


@app.post("/analyze")
def analyze_code():
    code = read_code(request.get_json(silent=True) or {})
    if code is None:
        return jsonify(error="The program is too big (limit: 200,000 characters)"), 400
    try:
        return jsonify(compile_source(code))
    except RecursionError:
        return jsonify(error="The program is nested too deeply"), 400


@app.post("/run")
def run_code():
    data = request.get_json(silent=True) or {}
    code = read_code(data)
    inputs = data.get("inputs", [])
    if code is None:
        return jsonify(error="The program is too big (limit: 200,000 characters)"), 400
    valid = isinstance(inputs, list) and len(inputs) <= 200 and all(
        isinstance(item, str) and len(item) <= 1000 for item in inputs)
    if not valid:
        return jsonify(error="Invalid input values"), 400
    try:
        return jsonify(run_source(code, inputs))
    except RecursionError:
        return jsonify(error="The program is nested too deeply"), 400


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=5000)
