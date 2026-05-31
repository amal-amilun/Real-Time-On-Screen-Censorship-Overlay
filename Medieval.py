import os

# Memaksa Windows untuk mencari DLL di folder site-packages onnxruntime
import onnxruntime
ort_link = os.path.dirname(onnxruntime.__file__)
os.add_dll_directory(os.path.join(ort_link, 'capi'))

import os
import sys
import time
import mss
import numpy as np
import cv2
import ctypes
from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QRect
from PyQt6.QtGui import QPainter, QColor, QBrush, QGuiApplication

# --- DPI AWARENESS FIX ---
# Ini memberitahu Windows bahwa aplikasi kita mengerti soal Scaling
# sehingga koordinat tidak akan "diterjemahkan" secara otomatis oleh OS.
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1) # 1 = Process_System_DPI_Aware
except Exception as e:
    print(f"Gagal mengatur DPI Awareness: {e}")

import onnxruntime
ort_link = os.path.dirname(onnxruntime.__file__)
os.add_dll_directory(os.path.join(ort_link, 'capi'))

from nudenet import NudeDetector

WDA_EXCLUDEFROMCAPTURE = 0x00000011

class ScreenWorker(QThread):
    regions_detected = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.running = True
        print("Sedang memuat model NudeNet...")
        self.detector = NudeDetector()
        print("Model NudeNet Siap!")
        self.labels_not_to_censor = ['FACE_FEMALE']

    def run(self):
        with mss.mss() as sct:
            # Mengambil monitor utama
            monitor = sct.monitors[1] 

            while self.running:
                start_time = time.time()
                try:
                    screenshot = sct.grab(monitor)
                    img = np.array(screenshot)
                    img = img[:, :, :3]

                    # Deteksi mengembalikan koordinat fisik (pixel monitor)
                    rects = self.detect_adult_content(img)
                    
                    self.regions_detected.emit(rects)
                except Exception as e:
                    print(f"Error loop: {e}")

                elapsed = time.time() - start_time
                if elapsed < 0.033:
                    time.sleep(0.033 - elapsed)

    def detect_adult_content(self, img):
        detected_regions = []
        target_width = 320
        height, width, _ = img.shape
        scale = target_width / width 
        
        target_height = int(height * scale)
        small_img = cv2.resize(img, (target_width, target_height))
        detections = self.detector.detect(small_img)

        for detection in detections:
            label = detection['class']
            score = detection['score']
            box = detection['box'] 

            # if score > 0.5 and not label in self.labels_not_to_censor:
            if not label in self.labels_not_to_censor:
                sx, sy, sw, sh = box
                
                # Koordinat di sini masih dalam skala fisik (Pixel)
                x = int(sx / scale)
                y = int(sy / scale)
                w = int(sw / scale)
                h = int(sh / scale)
                
                padding = 10
                x = max(0, x - padding)
                y = max(0, y - padding)
                w += padding * 2
                h += padding * 2

                detected_regions.append((x, y, w, h))
        return detected_regions

class OverlayWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Ambil skala DPI saat ini (misal 1.5 untuk 150%)
        # Kita butuh ini untuk mengubah koordinat fisik kembali ke logis saat menggambar
        self.dpi_scale = QGuiApplication.primaryScreen().devicePixelRatio()
        
        # Atur geometri layar sesuai ukuran fisik monitor
        screen_rect = QGuiApplication.primaryScreen().geometry()
        self.setGeometry(screen_rect)
        
        self.rects_to_draw = []
        self.hide_from_capture()

    def hide_from_capture(self):
        try:
            hwnd = int(self.winId())
            ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
        except Exception as e:
            print(f"Gagal mode hantu: {e}")

    def update_regions(self, rects):
        # Karena NudeNet bekerja di pixel fisik (1920x1200), 
        # sedangkan QPainter bekerja di koordinat logis, kita harus membaginya dengan skala DPI
        scaled_rects = []
        for (x, y, w, h) in rects:
            scaled_rects.append((
                int(x / self.dpi_scale),
                int(y / self.dpi_scale),
                int(w / self.dpi_scale),
                int(h / self.dpi_scale)
            ))
        
        self.rects_to_draw = scaled_rects
        self.update() 

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QBrush(QColor(0, 0, 0))) 
        painter.setPen(Qt.PenStyle.NoPen)

        for (x, y, w, h) in self.rects_to_draw:
            painter.drawRect(QRect(x, y, w, h))

if __name__ == "__main__":
    # Baris ini dihapus/dikomen karena di PyQt6 sudah otomatis (Default)
    # QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    
    # Gunakan ini jika ingin memastikan gambar/pixmap tetap tajam di layar 150%
    # QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    
    overlay = OverlayWindow()
    overlay.showFullScreen() 
    
    worker = ScreenWorker()
    worker.regions_detected.connect(overlay.update_regions)
    worker.start()

    print(f"--- Service berjalan pada skala {QGuiApplication.primaryScreen().devicePixelRatio()*100}% ---")
    sys.exit(app.exec())