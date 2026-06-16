import time
import math
import random
from typing import Dict, Tuple

class DummySensorManager:
    """Menyediakan simulasi pembacaan data sensor multi-parameter EWS."""
    def __init__(self):
        # Inisialisasi status dasar lingkungan (Baseline)
        self.weather_state = 0   # 0: Cerah, 1: Gerimis, 2: Hujan Badai/Ekstrem
        self.current_wl    = 45.2  # Ketinggian air awal sungai (cm)
        self.wire_lengths  = [80.0, 80.0, 80.0, 80.0, 80.0] # Panjang awal kawat ekstensometer (cm)

    def read_all_sensors(self) -> Tuple[Dict[str, float], int]:
        """
        Mensimulasikan polling Modbus RS485 secara sychronous.
        Mengembalikan: (Dictionary Telemetri, Integer Bitmask Status Kesehatan)
        """
        # Nilai awal desimal 255 (Biner: 11111111) -> Semua sensor dianggap sehat/OK
        status_bitmask = 0xFF 

        # 1. Simulasi Perubahan Cuaca Probabilistik
        if random.random() < 0.03: # 3% peluang cuaca bergeser tiap siklus
            self.weather_state = random.choice([0, 1, 2])

        # 2. Pemodelan Sensor Curah Hujan (Rain Gauge)
        if self.weather_state == 0:   rain_val = 0.0
        elif self.weather_state == 1: rain_val = random.uniform(2.0, 12.0)
        else:                         rain_val = random.uniform(25.0, 65.0) # Intensitas tinggi pemicu lahar

        # 3. Pemodelan Sensor Tinggi Muka Air (Water Level)
        if self.weather_state == 2:
            # Jika hujan badai, permukaan air sungai merangkak naik secara akumulatif
            self.current_wl = min(350.0, self.current_wl + random.uniform(1.5, 6.0))
        else:
            # Jika cerah, air berangsur surut menuju ambang batas normal 40 cm
            self.current_wl = max(40.0, self.current_wl - random.uniform(0.1, 0.8))
        
        # Injeksi sinyal sinus untuk meniru riak gelombang air dan noise pembacaan ultrasonik
        wl_final = self.current_wl + (math.sin(time.time() / 8.0) * 1.5) + random.uniform(-0.2, 0.2)

        # 4. Pemodelan Sensor Getaran Tanah (Piezoelectric)
        # Noise mekanis tanah konstan berada di batas sangat rendah (g-force)
        piezo_val = random.uniform(0.005, 0.02) 
        if self.weather_state == 2 and random.random() < 0.15:
            # Ada peluang 15% getaran melonjak tajam saat banjir bandang (efek batuan vulkanik)
            piezo_val = random.uniform(1.8, 4.2)

        # 5. Pemodelan Sensor Kawat Tergeser / Putus (Wire Extensometer)
        for i in range(5):
            if random.random() < 0.008: # 0.8% peluang longsor merusak sirkuit sensor kawat
                # Meniru kegagalan hardware legacy: kawat putus terbaca 0 atau nilai jenuh 999
                self.wire_lengths[i] = random.choice([0.0, 999.0])
                # Eksekusi Operasi Bitwise AND Not (~): Ubah bit sensor ke-i menjadi 0 (Error flag)
                status_bitmask &= ~(1 << (i + 3))
            elif self.weather_state == 2 and random.random() < 0.05:
                # Pergeseran tanah bertahap karena erosi air hujan (gradual movement)
                self.wire_lengths[i] = min(250.0, self.wire_lengths[i] + random.uniform(0.5, 3.0))

        # Pengumpulan dataset terstruktur kompak
        telemetry = {
            "wl":  round(wl_final, 1),
            "rn":  round(rain_val, 1),
            "pz":  round(piezo_val, 4),
            "w1":  round(self.wire_lengths[0], 1),
            "w2":  round(self.wire_lengths[1], 1),
            "w3":  round(self.wire_lengths[2], 1),
            "w4":  round(self.wire_lengths[3], 1),
            "w5":  round(self.wire_lengths[4], 1),
            "bat": round(random.uniform(3.15, 3.30), 2), # Tegangan internal modul daya LiFePO4
            "c_t": round(random.uniform(42.0, 52.0), 1)  # Diagnostik temperatur internal SoC Orange Pi
        }
        
        return telemetry, status_bitmask
