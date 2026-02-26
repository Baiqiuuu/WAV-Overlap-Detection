import os
import tempfile
from flask import Flask, request, jsonify, send_from_directory

from overlap import get_overlap_table

app = Flask(__name__, static_folder="static")


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/overlap", methods=["POST"])
def overlap():
    if "file1" not in request.files or "file2" not in request.files:
        return jsonify({"error": "Please upload two WAV files"}), 400
    f1 = request.files["file1"]
    f2 = request.files["file2"]
    if not f1.filename or not f2.filename:
        return jsonify({"error": "Please select two WAV files"}), 400
    if not (f1.filename.lower().endswith(".wav") and f2.filename.lower().endswith(".wav")):
        return jsonify({"error": "Only WAV format is supported"}), 400

    decimals = request.form.get("decimals", "1").strip()
    try:
        decimals = int(decimals)
        if decimals < 1 or decimals > 3:
            decimals = 1
    except ValueError:
        decimals = 1

    round_mode = request.form.get("round_mode", "start_down_end_up").strip()
    if round_mode not in ("start_down_end_up", "round_up", "round_down"):
        round_mode = "start_down_end_up"

    grace_period = request.form.get("grace_period", "0.3").strip()
    try:
        grace_period = float(grace_period)
        if grace_period < 0:
            grace_period = 0.3
    except ValueError:
        grace_period = 0.3

    with tempfile.TemporaryDirectory() as tmp:
        p1 = os.path.join(tmp, "a.wav")
        p2 = os.path.join(tmp, "b.wav")
        f1.save(p1)
        f2.save(p2)
        try:
            rows, table_text = get_overlap_table(p1, p2, decimals=decimals, round_mode=round_mode, grace_period_sec=grace_period)
        except Exception as e:
            return jsonify({"error": str(e)}), 400
    return jsonify({"rows": rows, "table": table_text})


if __name__ == "__main__":
    app.run(port=5000, debug=True)
