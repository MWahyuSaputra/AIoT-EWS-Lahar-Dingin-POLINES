import serial
import minimalmodbus
import time
import logging
import os

class RS485Manager:
    """Manajer komunikasi Modbus RTU dengan proteksi Failsafe Memory."""
    
    def __init__(self, port="/dev/ttyUSB0", baudrate=9600):
        self._log = logging.getLogger("RS485")
        self.port = port
        self.wire_memory_path = "/home/orangepi/ews_field_node/wire_memory.txt"
        
        # Inisialisasi instrumen dasar (Nantinya slave address diubah dinamis)
        try:
            self.instrument = minimalmodbus.Instrument(port, 1)
            self.instrument.serial.baudrate = baudrate
            self.instrument.serial.timeout = 0.5
            self.instrument.serial.parity = serial.PARITY_NONE
            self.instrument.serial.bytesize = 8
            self.instrument.serial.stopbits = 1
            self.is_connected = True
        except Exception as e:
            self._log.error(f"Gagal membuka port {port}: {e}")
            self.is_connected = False
            
        # Peta status kesehatan bitmask
        self.BIT_WL = 0; self.BIT_RAIN = 1; self.BIT_PZ = 2
        self.BIT_W1 = 3; self.BIT_W2 = 4; self.BIT_W3 = 5
        self.BIT_W4 = 6; self.BIT_W5 = 7

    def _read_modbus(self, slave_id, register, decimals=1, function_code=3):
        """Fungsi pembacaan aman (Failsafe Read) mengembalikan nilai dan status."""
        if not self.is_connected:
            return 0.0, False
            
        try:
            self.instrument.address = slave_id
            val = self.instrument.read_float(register, functioncode=function_code, number_of_registers=2)
            # Sesuaikan dengan tipe register sensor nyata Anda (read_float vs read_register)
            # Pada contoh ini menggunakan read_float untuk simplifikasi.
            return round(val, decimals), True
        except Exception as e:
            # Silence the timeout error to prevent log flooding
            return 0.0, False

    def load_wire_memory(self):
        """Mengambil data kawat terakhir jika sensor terputus."""
        wires = [80.0] * 5
        if os.path.exists(self.wire_memory_path):
            try:
                with open(self.wire_memory_path, 'r') as f:
                    data = f.read().strip().split(',')
                    if len(data) == 5:
                        wires = [float(x) for x in data]
            except Exception:
                pass
        return wires

    def save_wire_memory(self, wires):
        """Menyimpan data kawat valid terbaru."""
        try:
            with open(self.wire_memory_path, 'w') as f:
                f.write(','.join(map(str, wires)))
        except Exception:
            pass

    def read_all_sensors(self):
        """Akuisisi seluruh sensor dan formasi Bitmask."""
        status_bitmask = 0xFF # Semua Sehat
        
        # 1. Baca Sensor Utama
        wl, wl_ok = self._read_modbus(slave_id=1, register=0)
        rn, rn_ok = self._read_modbus(slave_id=2, register=0)
        pz, pz_ok = self._read_modbus(slave_id=3, register=0)
        
        if not wl_ok: status_bitmask &= ~(1 << self.BIT_WL)
        if not rn_ok: status_bitmask &= ~(1 << self.BIT_RAIN)
        if not pz_ok: status_bitmask &= ~(1 << self.BIT_PZ)

        # 2. Baca Wire Sensor & Terapkan Smart Memory
        mem_wires = self.load_wire_memory()
        current_wires = []
        valid_wire_count = 0
        
        for i, slave_id in enumerate(range(4, 9)):
            w_val, w_ok = self._read_modbus(slave_id=slave_id, register=0)
            if w_ok:
                current_wires.append(w_val)
                valid_wire_count += 1
            else:
                current_wires.append(mem_wires[i]) # Fallback ke Memory
                status_bitmask &= ~(1 << (self.BIT_W1 + i)) # Set bit ke 0 (Error)
                
        # Update memori hanya jika ada data kawat yang valid
        if valid_wire_count > 0:
            self.save_wire_memory(current_wires)

        data = {
            "wl": wl, "rn": rn, "pz": pz,
            "w1": current_wires[0], "w2": current_wires[1],
            "w3": current_wires[2], "w4": current_wires[3],
            "w5": current_wires[4],
            "bat": 3.30 # Hardcode sementara sebelum modul ADC ADS1115 diimplementasi
        }
        return data, status_bitmask