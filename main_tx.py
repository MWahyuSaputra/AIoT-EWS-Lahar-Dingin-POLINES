import time
import logging
import sys
from core import config
from pipeline.payload_builder import PayloadBuilder
from storage.blackbox import BlackBoxLogger
from hardware.sx1278_tx import SX1278_TX

logging.basicConfig(level=logging.INFO, format='%(asctime)s - [%(levelname)s] - %(message)s')
_log = logging.getLogger("FIELD_NODE_TX")

def main():
    _log.info("Mengaktifkan EWS Field Node - LORA TRANSMITTER MODE...")
    print("\n" + "="*60)
    print("   GEN-2 EWS FIELD NODE TRANSMITTER (RF ENABLED)")
    print("="*60 + "\n")
    
    # Inisialisasi Subsistem Logika
    payload_engine = PayloadBuilder()
    blackbox_drive = BlackBoxLogger()
    
    # Inisialisasi Perangkat Keras RF
    radio = SX1278_TX()
    if not radio.init():
        _log.critical("Gagal menginisialisasi Modul LoRa. Periksa wiring.")
        sys.exit(1)
        
    _log.info("Modul LoRa Siap. Frekuensi: 433MHz | SF: 9 | Sync: 0xAB")
    
    try:
        while True:
            start_time = time.time()
            
            # 1. Rakit JSON
            json_payload = payload_engine.build_compressed_json()
            
            # 2. Simpan Backup CSV
            blackbox_drive.write_to_disk(payload_engine.packet_id, json_payload)
            
            # 3. Transmisikan ke Udara
            payload_bytes = json_payload.encode('utf-8')
            _log.info(f"[TX SEND] Pkt: {payload_engine.packet_id} | Ukuran: {len(payload_bytes)} Bytes")
            
            radio.transmit(payload_bytes)
            _log.info(f"   -> RF Mengudara: {json_payload}")
            
            # 4. Regulasi Interval
            elapsed = time.time() - start_time
            time.sleep(max(0.1, config.POLL_INTERVAL_SEC - elapsed))
            
    except KeyboardInterrupt:
        _log.info("Interupsi manual. Mematikan antena...")
    finally:
        radio.close()
        _log.info("Sistem RF dimatikan dengan aman.")

if __name__ == "__main__":
    main()
