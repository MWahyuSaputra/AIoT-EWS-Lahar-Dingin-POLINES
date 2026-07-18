#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Drop-in Replacement untuk RS485Manager di Mode DUMMY.
Menghasilkan data tersimulasi yang akurat secara semantik sesuai kontrak Modbus riil.
"""

import time
import random
import logging

class DummyRS485Manager:
    def __init__(self, port="DUMMY_PORT", default_baudrate=9600, timeout=1.0):
        self.port = port
        self.default_baudrate = default_baudrate
        logging.info("[DUMMY] DummyRS485Manager Initialized. Hardware bypassed.")

    def read_register(self, slave_id, registeraddress, number_of_decimals=0, functioncode=3, signed=False, baudrate=None):
        # Fallback ke read_registers tunggal
        vals, status = self.read_registers(slave_id, registeraddress, 1, functioncode, baudrate)
        if status and vals:
            return vals[0], True
        return None, False

    def read_registers(self, slave_id, registeraddress, number_of_registers, functioncode=3, baudrate=None):
        # Simulasi latensi RS485 fisik (berkisar 30ms - 80ms)
        time.sleep(random.uniform(0.03, 0.08))
        
        # SLAVE 2: Water Level & Tegangan
        if slave_id == 2:
            # Nilai riil di lapangan berkisar ~2740 hingga 2780. 
            # Rumus WL: 2752 - raw[0]
            raw_wl = random.randint(2700, 2760) 
            raw_teg = 6222 # Register 2 konstan berdasarkan audit
            return [raw_wl, raw_teg][:number_of_registers], True
            
        # SLAVE 11: Rain Gauge
        elif slave_id == 11:
            # Simulasi hujan raw 0 - 50 (Nantinya dibagi 10.0 = 0.0 - 5.0 mm)
            raw_rain = random.randint(0, 50) if random.random() > 0.7 else 0
            return [raw_rain, 0][:number_of_registers], True
            
        # SLAVE 10: Vibration (Piezo)
        elif slave_id == 10:
            # Simulasi 6 register getaran (mayoritas tenang/0, kadang ada getaran kecil)
            vibs = [
                random.randint(0, 5) if random.random() > 0.8 else 0,
                0, 0,
                random.randint(0, 3) if random.random() > 0.8 else 0,
                0, 0
            ]
            return vibs[:number_of_registers], True
            
        # SLAVE 20-24: Wire Sensors
        elif slave_id in [20, 21, 22, 23, 24]:
            # Simulasi wire tidak ada pergerakan (0)
            return [0, 0][:number_of_registers], True
            
        logging.warning(f"[DUMMY] Read FAILED - Slave {slave_id} tidak dikenali dalam kontrak.")
        return None, False
