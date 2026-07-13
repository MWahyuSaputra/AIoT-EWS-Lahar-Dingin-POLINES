import time
import logging
import sys
import json
import multiprocessing
import queue

from core import config
from pipeline.payload_builder import PayloadBuilder
from storage.blackbox import BlackBoxLogger
from hardware.sx1278_tx import SX1278_TX
from hardware.alarm_manager import start_alarm_worker

# Konfigurasi Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [%(levelname)s] - %(message)s')
_log = logging.getLogger("FIELD_NODE_TX")

def main():
    _log.info("Mengaktifkan EWS Field Node - LORA TRANSMITTER MODE...")
    print("\n" + "="*60)
    print("   GEN-2 EWS FIELD NODE (ASYNC ALARM + RF ENABLED)")
    print("="*60 + "\n")
    
    # 1. Inisialisasi Subsistem Logika & Storage
    payload_engine = PayloadBuilder()
    blackbox_drive = BlackBoxLogger()
    
    # 2. Inisialisasi Perangkat Keras RF
    radio = SX1278_TX()
    if not radio.init():
        _log.critical("Gagal menginisialisasi Modul LoRa. Periksa wiring.")
        sys.exit(1)
        
    _log.info("Modul LoRa Siap. Frekuensi: 433MHz | SF: 9 | Sync: 0xAB")
    
    # 3. Inisialisasi Subsistem Pekerja Latar Belakang (Alarm Worker)
    _log.info("Memulai Proses Pekerja Alarm Latar Belakang (FSM)...")
    alarm_queue = multiprocessing.Queue(maxsize=5)
    alarm_process = multiprocessing.Process(
        target=start_alarm_worker, 
        args=(alarm_queue, "PD16") # PD16 = Pin Fisik 12 (Sirine)
    )
    alarm_process.daemon = True # Memastikan proses anak mati saat proses induk dihentikan
    alarm_process.start()
    
    try:
        while True:
            start_time = time.time()
            
            # --- FASE 1: AKUISISI & KOMPRESI ---
            json_payload = payload_engine.build_compressed_json()
            payload_bytes = json_payload.encode('utf-8')
            
            # --- FASE 2: EVALUASI BAHAYA & IPC (NON-BLOCKING) ---
            # Ekstrak data mentah dari JSON untuk evaluasi threshold
            try:
                data_dict = json.loads(json_payload)
                # Simulasi logika threshold: Bahaya jika Water Level > 200 atau Rain > 50
                # is_hazard = (data_dict.get('wl', 0.0) > 200.0) or (data_dict.get('rn', 0.0) > 50.0)
                is_hazard = (data_dict.get(250, 0.0) > 200.0) or (data_dict.get('rn', 0.0) > 50.0)
            except json.JSONDecodeError:
                is_hazard = False

            # Monitor Kesehatan Pekerja Alarm (Self-Healing)
            if not alarm_process.is_alive():
                _log.critical("[FAILSAFE] Alarm Worker mati tak terduga! Melakukan auto-respawn...")
                alarm_process = multiprocessing.Process(target=start_alarm_worker, args=(alarm_queue, "PD16"))
                alarm_process.daemon = True
                alarm_process.start()

            # Injeksi sinyal ke antrean (Zero-Latency)
            try:
                signal = "HAZARD" if is_hazard else "CLEAR"
                alarm_queue.put_nowait(signal)
            except queue.Full:
                pass # Antrean penuh (pekerja sedang sibuk memproses), aman untuk diabaikan

            # --- FASE 3: PENYIMPANAN CADANGAN ---
            blackbox_drive.write_to_disk(payload_engine.packet_id, json_payload)
            
            # --- FASE 4: TRANSMISI RADIO ---
            _log.info(f"[TX SEND] Pkt: {payload_engine.packet_id} | Ukuran: {len(payload_bytes)} Bytes")
            radio.transmit(payload_bytes)
            _log.info(f"   -> RF Mengudara: {json_payload}")
            
            # --- FASE 5: REGULASI INTERVAL DETERMINISTIK ---
            elapsed = time.time() - start_time
            sleep_time = max(0.1, config.POLL_INTERVAL_SEC - elapsed)
            time.sleep(sleep_time)
            
    except KeyboardInterrupt:
        _log.info("Interupsi manual. Mematikan sistem...")
    finally:
        # Failsafe Shutdown
        try:
            alarm_queue.put_nowait("TERMINATE")
            alarm_process.join(timeout=2.0)
        except Exception:
            pass
            
        radio.close()
        _log.info("Sistem RF dan Alarm dimatikan dengan aman.")

if __name__ == "__main__":
    main()