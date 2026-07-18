#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
RS485 Hardware Abstraction Layer (HAL)
Industrial Grade Implementation with Dynamic Baudrate & Thread Safety
"""

import time
import logging
import serial
import minimalmodbus
from threading import Lock

class RS485Manager:
    def __init__(self, port="/dev/ttyS1", default_baudrate=9600, timeout=1.0, max_retries=3, retry_delay=0.5):
        self.port = port
        self.default_baudrate = default_baudrate
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        self._bus_lock = Lock()
        self.instrument = None
        self.current_baudrate = default_baudrate
        
        self._init_instrument()

    def _init_instrument(self):
        try:
            # Address '1' adalah dummy awal, akan di-overwrite per transaksi
            self.instrument = minimalmodbus.Instrument(self.port, 1)
            self.instrument.mode = minimalmodbus.MODE_RTU
            self.instrument.serial.baudrate = self.default_baudrate
            self.instrument.serial.bytesize = 8
            self.instrument.serial.parity = serial.PARITY_NONE
            self.instrument.serial.stopbits = 1
            self.instrument.serial.timeout = self.timeout
            
            # Konfigurasi Industrial Multi-Drop
            self.instrument.clear_buffers_before_each_transaction = True
            self.instrument.close_port_after_each_call = False
            
            logging.info(f"[RS485] HAL Initialized on {self.port} (Default: {self.default_baudrate} bps)")
        except Exception as e:
            logging.error(f"[RS485] Init Error on {self.port}: {e}")
            self.instrument = None

    def _configure_transaction(self, slave_id, target_baudrate):
        if not self.instrument:
            return False
            
        # Ganti Target Slave
        self.instrument.address = slave_id
        
        # Ganti Baudrate On-The-Fly jika berbeda
        if target_baudrate and self.current_baudrate != target_baudrate:
            self.instrument.serial.baudrate = target_baudrate
            self.current_baudrate = target_baudrate
            # Stabilisasi Clock UART silikon H6
            time.sleep(0.02) 
            
        return True

    def read_register(self, slave_id, registeraddress, number_of_decimals=0, functioncode=3, signed=False, baudrate=None):
        """Membaca 1 register tunggal."""
        target_baudrate = baudrate if baudrate else self.default_baudrate
        
        with self._bus_lock:
            if not self._configure_transaction(slave_id, target_baudrate):
                return None, False
            
            for attempt in range(1, self.max_retries + 1):
                try:
                    val = self.instrument.read_register(
                        registeraddress=registeraddress,
                        number_of_decimals=number_of_decimals,
                        functioncode=functioncode,
                        signed=signed
                    )
                    return val, True
                except minimalmodbus.NoResponseError:
                    pass # Silent per-attempt timeout, log on final failure
                except Exception as e:
                    logging.error(f"[RS485] Error Slave {slave_id} Reg {registeraddress}: {type(e).__name__} - {e}")
                    
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay)
                    
            logging.warning(f"[RS485] Read FAILED - Slave {slave_id} Reg {registeraddress} offline setelah {self.max_retries} percobaan.")
            return None, False

    def read_registers(self, slave_id, registeraddress, number_of_registers, functioncode=3, baudrate=None):
        """Membaca beberapa register (Quantity > 1) secara berurutan."""
        target_baudrate = baudrate if baudrate else self.default_baudrate
        
        with self._bus_lock:
            if not self._configure_transaction(slave_id, target_baudrate):
                return None, False
            
            for attempt in range(1, self.max_retries + 1):
                try:
                    vals = self.instrument.read_registers(
                        registeraddress=registeraddress,
                        number_of_registers=number_of_registers,
                        functioncode=functioncode
                    )
                    return vals, True
                except minimalmodbus.NoResponseError:
                    pass
                except Exception as e:
                    logging.error(f"[RS485] Multi-Read Error Slave {slave_id}: {type(e).__name__} - {e}")
                    
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay)
                    
            logging.warning(f"[RS485] Read Multi FAILED - Slave {slave_id} Reg {registeraddress} offline setelah {self.max_retries} percobaan.")
            return None, False
