import os
import time  # <-- Tambahkan baris ini
import logging
from logging.handlers import TimedRotatingFileHandler
from core import config

class BlackBoxLogger:
    """Manajer penyimpanan lokal darurat di Field Node (Sifatnya Append-Only)."""
    def __init__(self):
        # Memastikan direktori logs eksternal tersedia
        os.makedirs(config.LOG_DIR, exist_ok=True)
        
        self.logger = logging.getLogger("BlackBox")
        self.logger.setLevel(logging.INFO)
        
        # Mencegah duplikasi handler jika kelas diinisialisasi ulang
        if not self.logger.handlers:
            # TimedRotatingFileHandler memotong file otomatis pada pukul 00:00 (midnight)
            # backupCount=14 memastikan data di atas 2 minggu akan dihapus otomatis agar disk 21GB Anda tidak penuh
            rotation_handler = TimedRotatingFileHandler(
                config.BLACKBOX_CSV, 
                when="midnight", 
                interval=1, 
                backupCount=14
            )
            # Gunakan format mentah karena data yang masuk sudah berbentuk CSV string terstruktur
            rotation_handler.setFormatter(logging.Formatter('%(message)s'))
            self.logger.addHandler(rotation_handler)

        self._create_header_if_empty()

    def _create_header_if_empty(self):
        """Menulis baris index pertama jika file baru terbentuk di hari tersebut."""
        if not os.path.exists(config.BLACKBOX_CSV) or os.path.getsize(config.BLACKBOX_CSV) == 0:
            header_format = "timestamp_epoch,packet_counter,payload_string_json"
            self.logger.info(header_format)

    def write_to_disk(self, pkt_counter: int, payload_json: str):
        """Menyisipkan baris telemetri baru ke sektor memori non-volatile."""
        try:
            log_row = f"{int(time.time())},{pkt_counter},{payload_json}"
            self.logger.info(log_row)
            return True
        except Exception as e:
            # Sistem logging standar internal OS Linux
            print(f"[ERROR STORAGE] Gagal menulis log kotak hitam: {e}")
            return False
