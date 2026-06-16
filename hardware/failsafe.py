import os
import OPi.GPIO as GPIO
import logging
import time

class FailsafeManager:
    """Manajer otonom untuk perlindungan suhu (Kipas) dan alarm lokal (Sirine)."""
    
    def __init__(self, pin_fan="PD21", pin_siren="PD16", temp_threshold=60.0):
        # PERHATIAN: pin_siren diubah ke PD16 (Pin 12 Fisik) agar tidak tabrakan dengan SPI Clock!
        self.pin_fan = pin_fan
        self.pin_siren = pin_siren
        self.temp_threshold = temp_threshold
        self._log = logging.getLogger("FAILSAFE")
        
        # Inisialisasi GPIO Mode SUNXI
        GPIO.setmode(GPIO.SUNXI)
        GPIO.setwarnings(False)
        GPIO.setup(self.pin_fan, GPIO.OUT)
        GPIO.setup(self.pin_siren, GPIO.OUT)
        
        # Asumsi Relay Active LOW (Banyak modul relay Arduino menggunakan Active LOW)
        # Jika relay Anda Active HIGH, ubah inisialisasi ini ke GPIO.LOW
        GPIO.output(self.pin_fan, GPIO.HIGH)
        GPIO.output(self.pin_siren, GPIO.HIGH)
        
        self.fan_is_on = False

    def get_cpu_temp(self) -> float:
        """Membaca suhu silikon internal SoC Allwinner H6."""
        try:
            with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
                return int(f.read()) / 1000.0
        except Exception:
            return 0.0

    def evaluate_thermal(self) -> float:
        """Mengevaluasi suhu dan menyalakan/mematikan kipas dengan Hysteresis 5 derajat."""
        current_temp = self.get_cpu_temp()
        
        # Nyalakan kipas jika suhu di atas threshold (misal > 60C)
        if current_temp > self.temp_threshold and not self.fan_is_on:
            GPIO.output(self.pin_fan, GPIO.LOW) # Active LOW
            self.fan_is_on = True
            self._log.warning(f"[THERMAL] CPU {current_temp:.1f}°C -> KIPAS ON!")
            
        # Matikan kipas jika suhu turun 5 derajat di bawah threshold (< 55C)
        elif current_temp < (self.temp_threshold - 5.0) and self.fan_is_on:
            GPIO.output(self.pin_fan, GPIO.HIGH) # Active LOW (Mati)
            self.fan_is_on = False
            self._log.info(f"[THERMAL] CPU {current_temp:.1f}°C -> Kipas OFF.")
            
        return current_temp
        
    def trigger_siren_local(self, is_danger: bool):
        """Menyalakan sirine peringatan dini secara lokal."""
        if is_danger:
            GPIO.output(self.pin_siren, GPIO.LOW) # Active LOW
        else:
            GPIO.output(self.pin_siren, GPIO.HIGH)