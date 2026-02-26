# WAV Overlap Detection

Detect overlapping (both non-silent) time segments between two WAV files. Output is a table of segments as `MM:SS.X - MM:SS.X`.

## Run

**Web UI:**
```bash
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

**CLI:**
```bash
python cli.py "file1.wav" "file2.wav"
```

## Options (Web)

- **Decimal places**: 1, 2, or 3
- **Round**: Start down / End up (default), Round up, or Round down
- Row highlight (click #) and copy button per segment
