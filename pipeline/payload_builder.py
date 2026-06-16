import json
import time
from core import config
from hardware.dummy_sensors import DummySensorManager

class PayloadBuilder:
    """Memformat data sensor menjadi string JSON terkompresi."""
    def __init__(self):
        self.sensor_manager = DummySensorManager()
        self.packet_id      = 0 # Inisialisasi awal sequence counter

    def build_compressed_json(self) -> str:
        """Merakit data dan memotong spasi biner untuk optimasi airtime transmisi RF."""
        self.packet_id += 1 # Peningkatan ID Paket secara berurutan
        
        # Akuisisi data simulasi sinyal
        telemetry_data, health_status = self.sensor_manager.read_all_sensors()
        
        # Kontrak payload permanen Field Node -> Companion Computer
        payload_structure = {
            "id":  config.NODE_ID,
            "ts":  int(time.time()),   # Unix Timestamp lokal detik
            "pkt": self.packet_id,     # Digunakan receiver untuk hitung packet loss
            **telemetry_data,          # Unpacking seluruh dictionary sensor
            "ss":  health_status       # Penyematan status kesehatan bitmask
        }
        
        # Penggunaan argumen separators secara eksplisit membuang karakter spasi " " pembatas.
        # Contoh normal: {"id": "ews"} -> Terkompresi: {"id":"ews"}. Menghemat hingga 22 byte per paket.
        compressed_json_str = json.dumps(payload_structure, separators=(',', ':'))
        return compressed_json_str
