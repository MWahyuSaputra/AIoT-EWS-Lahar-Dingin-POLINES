import time
import logging
import multiprocessing
import OPi.GPIO as GPIO

class AlarmFSM:
    """Mesin Status Terhingga (FSM) untuk kontrol sirine non-blocking."""
    
    # Definisi Status (States)
    IDLE = "IDLE"
    TRIGGERED = "TRIGGERED"
    ACTIVE = "ACTIVE"
    COOLDOWN = "COOLDOWN"

    def __init__(self, queue_in: multiprocessing.Queue, pin_siren="PD16"):
        self.queue = queue_in
        self.pin_siren = pin_siren
        
        # Konfigurasi Waktu (Sesuai Manual EWS Legacy)
        self.active_duration = 10.0    # 10 detik sirine menyala
        self.cooldown_duration = 30.0  # 30 detik penguncian (lockout) untuk melindungi relay
        
        # Status Internal
        self.state = self.IDLE
        self.state_entry_time = time.time()
        self.hazard_present = False
        
        self._log = logging.getLogger("ALARM_WORKER")

    def _setup_gpio(self):
        GPIO.setmode(GPIO.SUNXI)
        GPIO.setwarnings(False)
        GPIO.setup(self.pin_siren, GPIO.OUT)
        # Asumsi Relay Active LOW (Ubah ke GPIO.LOW jika relay Anda Active HIGH)
        GPIO.output(self.pin_siren, GPIO.HIGH) 

    def _set_siren(self, is_on: bool):
        """Mengontrol fisik relay."""
        GPIO.output(self.pin_siren, GPIO.LOW if is_on else GPIO.HIGH)

    def transition_to(self, new_state: str):
        """Fungsi transisi FSM yang aman."""
        self._log.warning(f"[FSM TRANSITION] {self.state} -> {new_state}")
        self.state = new_state
        self.state_entry_time = time.time()

    def run(self):
        """Main Loop untuk Background Worker."""
        self._setup_gpio()
        self._log.info("Proses Latar Belakang Alarm Aktif. Menunggu instruksi...")

        while True:
            # 1. DENGARKAN ANTREAN (Non-Blocking / Low Timeout)
            # Timeout 0.1 detik mencegah penggunaan CPU 100% (CPU Hogging)
            try:
                msg = self.queue.get(timeout=0.1)
                if msg == "HAZARD":
                    self.hazard_present = True
                elif msg == "CLEAR":
                    self.hazard_present = False
                elif msg == "TERMINATE":
                    self._set_siren(False)
                    self._log.info("Pekerja Alarm dimatikan dengan aman.")
                    break
            except multiprocessing.queues.Empty:
                pass # Antrean kosong, lanjutkan komputasi FSM

            # 2. EVALUASI MESIN STATUS (FSM)
            now = time.time()
            elapsed = now - self.state_entry_time

            if self.state == self.IDLE:
                if self.hazard_present:
                    self.transition_to(self.TRIGGERED)

            elif self.state == self.TRIGGERED:
                # Software De-bouncing: Jika bahaya masih ada dalam 1 siklus komputasi
                if self.hazard_present:
                    self.transition_to(self.ACTIVE)
                else:
                    self.transition_to(self.IDLE)

            elif self.state == self.ACTIVE:
                self._set_siren(True)
                if elapsed >= self.active_duration:
                    self._set_siren(False) # Matikan sirine tepat 10 detik
                    self.transition_to(self.COOLDOWN)

            elif self.state == self.COOLDOWN:
                # Kunci operasi (Lockout) untuk melindungi mekanis Relay
                if elapsed >= self.cooldown_duration:
                    if self.hazard_present:
                        self.transition_to(self.TRIGGERED)
                    else:
                        self.transition_to(self.IDLE)

def start_alarm_worker(queue_in, pin_siren):
    """Entry point untuk pustaka multiprocessing."""
    fsm = AlarmFSM(queue_in, pin_siren)
    fsm.run()