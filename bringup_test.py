import spidev
import OPi.GPIO as GPIO
import time
import traceback  # Untuk menampilkan detail error

# --- Konfigurasi Hardware Orange Pi 3 LTS ---
SPI_BUS = 1
SPI_DEVICE = 0
PIN_RST = "PD18"  # <--- PERBAIKAN: Gunakan String "PD18", bukan integer 114

def hard_reset():
    print("[1] Memulai Hardware Reset Sequence...")
    
    # Mode SUNXI menggunakan string identifier bawaan SoC Allwinner
    GPIO.setmode(GPIO.SUNXI)
    GPIO.setwarnings(False)
    
    GPIO.setup(PIN_RST, GPIO.OUT)
    
    # 1. Tarik LOW untuk mereset silikon
    GPIO.output(PIN_RST, GPIO.LOW)
    time.sleep(0.01)  # Tahan 10 milidetik
    
    # 2. Lepaskan ke HIGH untuk membangunkan cip
    GPIO.output(PIN_RST, GPIO.HIGH)
    time.sleep(0.05)  # Tunggu 50 milidetik
    
    print("    -> Reset Selesai. Osilator Kristal Stabil.")

def read_register(spi, address):
    # MSB 0 untuk operasi READ
    msg = [address & 0x7F, 0x00]
    response = spi.xfer2(msg)
    return response[1]

def main():
    print("="*50)
    print("   SX1278 HARDWARE BRING-UP DIAGNOSTIC")
    print("="*50)
    
    spi = None
    try:
        hard_reset()
        
        print("[2] Membuka Antarmuka /dev/spidev1.0...")
        spi = spidev.SpiDev()
        spi.open(SPI_BUS, SPI_DEVICE)
        
        # Pengaturan SPI Kritis
        spi.max_speed_hz = 1_000_000  # 1 MHz
        spi.mode = 0b00               # Mode 0
        
        print("[3] Mencoba membaca Register Silikon (RegVersion)...")
        reg_ver = read_register(spi, 0x42)
        reg_op  = read_register(spi, 0x01)
        
        print(f"\n---> HASIL BACAAN SPI <---")
        print(f"RegVersion (0x42) : 0x{reg_ver:02X} (Ekspektasi: 0x12)")
        print(f"RegOpMode  (0x01) : 0x{reg_op:02X}")
        
        if reg_ver == 0x12:
            print("\n[VERDICT] SUCCESS: Cip SX1278 HIDUP dan BERKOMUNIKASI DENGAN BAIK!")
        else:
            print("\n[VERDICT] FAILED: Validasi Gagal. Periksa sambungan MISO/MOSI/NSS Anda.")
            
    except Exception as e:
        print(f"\n[EXCEPTION FATAL]: {e}")
        traceback.print_exc()  # Cetak detail baris error
    finally:
        if spi:
            try: spi.close()
            except: pass
        try: GPIO.cleanup()
        except: pass

if __name__ == "__main__":
    main()
