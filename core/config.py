"""
EWS Field Node Gen-2 — Core Configuration
"""
import os

# ─── Jalur Direktori (Absolute Paths) ──────────────────────────
# Mengunci path secara absolut untuk mencegah error saat dijalankan via systemd service
BASE_DIR     = "/home/orangepi/ews_field_node"
LOG_DIR      = os.path.join(BASE_DIR, "logs")
BLACKBOX_CSV = os.path.join(LOG_DIR, "blackbox_telemetry.csv")

# ─── Parameter Operasional ────────────────────────────────────
NODE_ID           = "ewsld_opi_01" # ID Unik Field Node
POLL_INTERVAL_SEC = 10.0           # Interval pembacaan (Aman untuk siklus kerja LoRa)

# ─── Peta Sensor Status Bitmask (1 Byte Integer) ──────────────
# Menghemat transmisi radio. Setiap sensor dialokasikan ke 1-bit memori (1=OK, 0=Error)
# Representasi Biner: [W5][W4][W3][W2][W1][PZ][RN][WL]
BIT_WL   = 0  # Water Level -> Bit ke-0 (Nilai Desimal: 1)
BIT_RAIN = 1  # Rain Gauge  -> Bit ke-1 (Nilai Desimal: 2)
BIT_PZ   = 2  # Piezo       -> Bit ke-2 (Nilai Desimal: 4)
BIT_W1   = 3  # Wire 1      -> Bit ke-3 (Nilai Desimal: 8)
BIT_W2   = 4  # Wire 2      -> Bit ke-4 (Nilai Desimal: 16)
BIT_W3   = 5  # Wire 3      -> Bit ke-5 (Nilai Desimal: 32)
BIT_W4   = 6  # Wire 4      -> Bit ke-6 (Nilai Desimal: 64)
BIT_W5   = 7  # Wire 5      -> Bit ke-7 (Nilai Desimal: 128)
