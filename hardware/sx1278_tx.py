import spidev
import OPi.GPIO as GPIO
import time
import logging

class SX1278_TX:
    """Driver Transmisi LoRa SX1278 Khusus Orange Pi (Mode SUNXI)."""
    
    # --- Peta Register Internal ---
    REG_FIFO               = 0x00
    REG_OP_MODE            = 0x01
    REG_FRF_MSB            = 0x06
    REG_PA_CONFIG          = 0x09
    REG_MODEM_CONFIG_1     = 0x1D
    REG_MODEM_CONFIG_2     = 0x1E
    REG_MODEM_CONFIG_3     = 0x26
    REG_FIFO_ADDR_PTR      = 0x0D
    REG_FIFO_TX_BASE_ADDR  = 0x0E
    REG_IRQ_FLAGS          = 0x12
    REG_PAYLOAD_LENGTH     = 0x22
    REG_SYNC_WORD          = 0x39
    REG_DIO_MAPPING_1      = 0x40

    def __init__(self, bus=1, device=0, pin_rst="PD18", pin_dio0="PD15"):
        self.bus = bus
        self.device = device
        self.pin_rst = pin_rst
        self.pin_dio0 = pin_dio0
        self.spi = None
        self._log = logging.getLogger("SX1278_TX")

    def _write_reg(self, addr, value):
        self.spi.xfer2([(addr | 0x80) & 0xFF, value & 0xFF])

    def _read_reg(self, addr):
        return self.spi.xfer2([addr & 0x7F, 0x00])[1]

    def init(self):
        # 1. Setup GPIO Mode SUNXI
        GPIO.setmode(GPIO.SUNXI)
        GPIO.setwarnings(False)
        GPIO.setup(self.pin_rst, GPIO.OUT)
        GPIO.setup(self.pin_dio0, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

        # 2. Hardware Reset
        GPIO.output(self.pin_rst, GPIO.LOW)
        time.sleep(0.01)
        GPIO.output(self.pin_rst, GPIO.HIGH)
        time.sleep(0.05)

        # 3. Setup SPI
        self.spi = spidev.SpiDev()
        self.spi.open(self.bus, self.device)
        self.spi.max_speed_hz = 1_000_000
        self.spi.mode = 0b00

        # Verifikasi Silikon (Failsafe)
        if self._read_reg(0x42) != 0x12:
            self._log.critical("Gagal mendeteksi silikon SX1278 saat inisialisasi.")
            return False

        # 4. Konfigurasi LoRa (Wajib sama persis dengan Companion Computer)
        self._write_reg(self.REG_OP_MODE, 0x80 | 0x00) # LoRa Mode | SLEEP
        time.sleep(0.01)
        
        # Frekuensi 433 MHz (0x6C, 0x40, 0x00)
        self._write_reg(self.REG_FRF_MSB, 0x6C)
        self._write_reg(self.REG_FRF_MSB + 1, 0x40)
        self._write_reg(self.REG_FRF_MSB + 2, 0x00)

        # Power Output (PA_BOOST, Max Power)
        self._write_reg(self.REG_PA_CONFIG, 0x8F) 

        # Modem Config 1: BW=125kHz (0x70), CR=4/5 (0x02), Implicit Header (0x00)
        self._write_reg(self.REG_MODEM_CONFIG_1, 0x72)
        # Modem Config 2: SF=9 (0x90), CRC=On (0x04)
        self._write_reg(self.REG_MODEM_CONFIG_2, 0x94)
        # Modem Config 3: LNA AGC
        self._write_reg(self.REG_MODEM_CONFIG_3, 0x04)
        
        # Sync Word EWS (0xAB)
        self._write_reg(self.REG_SYNC_WORD, 0xAB)
        
        # Standby Mode
        self._write_reg(self.REG_OP_MODE, 0x80 | 0x01)
        return True

    def transmit(self, payload_bytes: bytes):
        """Mengirimkan data byte ke udara dan menunggu konfirmasi."""
        # 1. Masuk ke mode Standby
        self._write_reg(self.REG_OP_MODE, 0x80 | 0x01)
        
        # 2. Arahkan pointer ke TX Base
        self._write_reg(self.REG_FIFO_ADDR_PTR, 0x00)
        self._write_reg(self.REG_FIFO_TX_BASE_ADDR, 0x00)
        self._write_reg(self.REG_PAYLOAD_LENGTH, len(payload_bytes))
        
        # 3. Suntikkan payload ke FIFO LoRa
        for b in payload_bytes:
            self._write_reg(self.REG_FIFO, b)
            
        # 4. Arahkan DIO0 untuk memicu TxDone
        self._write_reg(self.REG_DIO_MAPPING_1, 0x40)
        
        # 5. Bersihkan bendera interupsi lama
        self._write_reg(self.REG_IRQ_FLAGS, 0xFF)
        
        # 6. PANCARKAN! (Masuk mode TX)
        self._write_reg(self.REG_OP_MODE, 0x80 | 0x03)
        
        # 7. Tunggu paket selesai mengudara (Polling pin DIO0 dengan timeout)
        timeout = time.time() + 2.0  # Timeout maksimal 2 detik
        while not GPIO.input(self.pin_dio0):
            if time.time() > timeout:
                self._log.error("TX Timeout! Antena/Hardware bermasalah.")
                break
            time.sleep(0.01)
            
        # 8. Bersihkan interupsi dan tidurkan chip untuk hemat baterai
        self._write_reg(self.REG_IRQ_FLAGS, 0xFF)
        self._write_reg(self.REG_OP_MODE, 0x80 | 0x00) # Sleep

    def close(self):
        if self.spi:
            self.spi.close()
