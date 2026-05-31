import subprocess
import os
import sys
from PIL import Image
from pystray import Icon, Menu, MenuItem

# Konfigurasi Path
PYTHON_EXE = r"D:\Rover\.venv\Scripts\python.exe"
SCRIPT_TO_RUN = r"D:\Rover\Medieval.py"
ICON_PATH = r"D:\Rover\icon.ico" # Path ke ikon kamu

process = None

def load_icon():
    # Mengambil ikon dari path yang ditentukan
    try:
        return Image.open(ICON_PATH)
    except Exception:
        # Fallback jika file ikon tidak ditemukan (membuat kotak warna)
        return Image.new('RGB', (64, 64), color=(0, 120, 215))

def start_rover():
    global process
    if process is None or process.poll() is not None:
        # Menjalankan Rover.py tanpa jendela CMD
        process = subprocess.Popen([PYTHON_EXE, SCRIPT_TO_RUN], 
                                    creationflags=subprocess.CREATE_NO_WINDOW)

def stop_rover(icon, item):
    global process
    if process:
        process.terminate()
    icon.stop()
    sys.exit()

# Jalankan service
start_rover()

# Setup System Tray dengan ikon kustom kamu
icon = Icon("RoverService", load_icon(), "Rover Service Active", menu=Menu(
    MenuItem("Exit & Stop Service", stop_rover)
))

icon.run()