"""
EWS Field Node Gen-2 — Core Configuration
"""
import os

# ─── Jalur Direktori (Absolute Paths) ──────────────────────────
BASE_DIR     = "/home/orangepi/ews_field_node"
LOG_DIR      = os.path.join(BASE_DIR, "logs")
BLACKBOX_CSV = os.path.join(LOG_DIR, "blackbox_telemetry.csv")

# ─── Parameter Operasional ────────────────────────────────────
NODE_ID           = "ewsld_opi_01"
POLL_INTERVAL_SEC = 10.0           

# ─── HARDWARE PINOUT MAPPING (SUNXI MODE) ─────────────────────
PIN_LORA_RST  = "PD18"  # Pin Fisik 15
PIN_LORA_DIO0 = "PD15"  # Pin Fisik 16
PIN_ALARM     = "PD16"  # Pin Fisik 12 (Sirine)

# ─── KOMUNIKASI SERIAL RS485 (UART3) ──────────────────────────
# RS485_PORT     = "/dev/ttyS3"
# Ganti dari "/dev/ttyS3" ke "/dev/ttyS1"
RS485_PORT     = "/dev/ttyS1"
RS485_BAUDRATE = 9600
# PORT_COMMON = "/dev/ttyS3"
# BAUDRATE_COMMON = 9600

# ─── Peta Sensor Status Bitmask (1 Byte Integer) ──────────────
BIT_WL   = 0  
BIT_RAIN = 1  
BIT_PZ   = 2  
BIT_W1   = 3  
BIT_W2   = 4  
BIT_W3   = 5  
BIT_W4   = 6  
BIT_W5   = 7  

# ==============================================================
# === KONSTANTA & KALIBRASI SENSOR (DARI LEGACY SYSTEM) ========
# ==============================================================
MAX_RETRIES         = 3
RETRY_DELAY_SEC     = 0.5
MOUNT_HEIGHT_CM     = 100.0     # Default tinggi tiang sensor ultrasonik
PIEZO_CALIBRATION_K = 0.00133   # Konstanta Piezo N4AIA04
WIRE_MEMORY_FILE    = os.path.join(LOG_DIR, "wire_memory_lahar.txt")

# ─── BATTERY ADC CONFIG (LEGACY COMPATIBILITY) ───────────────
I2C_BUS             = 0
ADS_ADDR            = 0x48
ADS_GAIN            = 0x0200
ADS_LSB_SIZE        = 4.096 / 32768.0
ADS_DIVIDER_SCALE   = 10.90
# --- Mode Operasi Sistem ---
ENV_MODE = "DUMMY"  # Opsi: "DUMMY" atau "REAL"
