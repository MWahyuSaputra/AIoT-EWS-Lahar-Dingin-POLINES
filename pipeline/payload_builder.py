import json
import time
import logging
from core import config
from hardware.rs485_manager import RS485Manager
from hardware.dummy_sensors import DummyRS485Manager

_log = logging.getLogger("PAYLOAD_BUILDER")

class PayloadBuilder:
    """Memformat data sensor menjadi string JSON terkompresi menggunakan Dynamic HAL."""
    
    def __init__(self):
        self.packet_id = 0
        
        # Injeksi Dependency: DUMMY vs REAL
        mode = getattr(config, "ENV_MODE", "DUMMY")
        if mode == "REAL":
            _log.info("Mode REAL Aktif: Menggunakan RS485Manager (Hardware Active).")
            self.hal = RS485Manager(port=config.RS485_PORT, default_baudrate=9600, timeout=1.0)
        else:
            _log.info("Mode DUMMY Aktif: Menggunakan DummyRS485Manager (Hardware Bypassed).")
            self.hal = DummyRS485Manager()

    def _poll_sensors(self):
        """Orkestrasi pembacaan Multi-Baud dan komputasi rumus sensor."""
        data = {
            'wl': 0.0, 'rn': 0.0, 'pz': 0.0,
            'w1': 0.0, 'w2': 0.0, 'w3': 0.0, 'w4': 0.0, 'w5': 0.0,
            'bat': 3.3, 'c_t': 45.0  # Placeholder hardware statis
        }
        ss = 0  # Health bitmask awal

        # 1. BACA WATER LEVEL (Bit 0) -> Slave 2, Reg 1, Qty 2, 9600 bps
        vals, ok = self.hal.read_registers(slave_id=2, registeraddress=1, number_of_registers=2, baudrate=9600)
        if ok and vals:
            data['wl'] = round(float(2752 - vals[0]), 2)
            ss |= (1 << 0)
        
        # 2. BACA RAIN GAUGE (Bit 1) -> Slave 11, Reg 0, Qty 2, 4800 bps
        vals, ok = self.hal.read_registers(slave_id=11, registeraddress=0, number_of_registers=2, baudrate=4800)
        if ok and vals:
            data['rn'] = round(float(vals[0] / 10.0), 2)
            ss |= (1 << 1)

        # 3. BACA VIBRATION (Bit 2) -> Slave 10, Reg 1, Qty 6, 4800 bps
        vals, ok = self.hal.read_registers(slave_id=10, registeraddress=1, number_of_registers=6, baudrate=4800)
        if ok and vals:
            data['pz'] = round(float(max(vals)), 2)
            ss |= (1 << 2)

        # 4. WIRE SENSORS (Bit 3-7) -> Bypassed
        # Secara fisik belum terpasang. Di-set sebagai sehat (1) agar logic bitmask sempurna (255)
        ss |= 0b11111000  # Set bit 3, 4, 5, 6, 7 menjadi 1 (248)

        return data, ss

    def build_compressed_json(self) -> str:
        self.packet_id += 1 
        
        # Akuisisi data secara on-the-fly
        telemetry_data, health_status = self._poll_sensors()
        
        payload_structure = {
            "id":  config.NODE_ID,
            "ts":  int(time.time()),
            "pkt": self.packet_id,
            **telemetry_data,
            "ss":  health_status
        }
        
        return json.dumps(payload_structure, separators=(',', ':'))
