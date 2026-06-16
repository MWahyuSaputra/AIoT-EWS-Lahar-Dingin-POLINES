import time
import logging
from core import config
from pipeline.payload_builder import PayloadBuilder
from storage.blackbox import BlackBoxLogger

# Setup format log sistem untuk ditangkap secara rapi oleh systemd / journalctl
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - [%(levelname)s] - %(message)s'
)
_log = logging.getLogger("EWS_FIELD_NODE")

def main():
    _log.info("Mengaktifkan Skrip Eksekusi Utama Orange Pi Field Node (Fase 3.2)...")
    print("\n" + "="*60)
    print("   GEN-2 EWS FIELD NODE TRANSMITTER - SIMULATION DAEMON")
    print("="*60 + "\n")
    
    # Inisialisasi arsitektur perangkat lunak baru
    payload_engine = PayloadBuilder()
    blackbox_drive = BlackBoxLogger()
    
    _log.info("Inisialisasi subsistem sukses. Memasuki putaran waktu deterministik.")
    
    try:
        while True:
            start_loop_time = time.time()
            
            # 1. Jalankan Siklus Formasi Data Kontrak
            json_payload = payload_engine.build_compressed_json()
            current_packet_id = payload_engine.packet_id
            
            # 2. Amankan Data ke Kotak Hitam Lokal (Failsafe Backup)
            blackbox_drive.write_to_disk(current_packet_id, json_payload)
            
            # 3. Representasi Pancaran Radio (Mocking LoRa TX)
            # Di Fase 3.3, baris print ini akan digantikan murni oleh fungsi SPI radio.send()
            _log.info(f"[LORA MOCK TRANSMIT] Sukses Mengirim Paket #{current_packet_id}")
            print(f" -> Ukuran Data : {len(json_payload)} Bytes")
            print(f" -> Payload JSON: {json_payload}")
            print("-" * 60)
            
            # 4. Manajemen Pewaktuan Akurat (Deteksi Latensi Eksekusi Internal)
            elapsed_time = time.time() - start_loop_time
            sleep_duration = max(0.1, config.POLL_INTERVAL_SEC - elapsed_time)
            
            # Jeda waktu deterministik 10 detik dikurangi waktu proses komputasi skrip
            time.sleep(sleep_duration)
            
    except KeyboardInterrupt:
        print("\n")
        _log.info("Menerima interupsi manual (Ctrl+C). Menghentikan seluruh sistem lapangan...")
    finally:
        _log.info("Sistem Field Node dihentikan. Status Perangkat: STANDBY.")

if __name__ == "__main__":
    main()

