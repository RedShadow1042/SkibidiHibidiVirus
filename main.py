import pygame
import sys
import ctypes
import random
from ctypes import wintypes

from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QPixmap, QPainter
from PySide6.QtWidgets import QApplication, QWidget

if getattr(sys, "frozen", False):
    ROOT = Path(sys._MEIPASS)
else:
    ROOT = Path(__file__).parent
    
IMAGE_PATH = ROOT / "assets/images/main_character.png"
SONG_PATH = ROOT / "assets/audio/song.mp3"

FPS = 60
MAX_CLONES = 500

VK_CONTROL = 0x11
VK_ALT = 0x12
VK_Q = 0x51


def key_pressed(key):
    return bool(ctypes.windll.user32.GetAsyncKeyState(key) & 0x8000)

def get_mouse_position():
    point = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
    return point.x, point.y


class Character:

    def __init__(self, width, height, x=None, y=None):
        self.x = x if x is not None else random.randint(100, max(101, width - 100))
        self.y = y if y is not None else random.randint(100, max(101, height - 100))

        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)

        self.angle = random.randint(0, 360)
        self.rotation = random.uniform(-2, 2)

        self.size = random.randint(120, 360)

        # Each character has its own sound channel
        self.sound = None
        self.channel = None

    def update(self, width, height):
        self.x += self.vx
        self.y += self.vy
        self.angle += self.rotation

        if self.x < 0 or self.x > width:
            self.vx *= -1

        if self.y < 0 or self.y > height:
            self.vy *= -1


class MemeOverlay(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.image = QPixmap(str(IMAGE_PATH))

        if self.image.isNull():
            raise FileNotFoundError(IMAGE_PATH)

        if not SONG_PATH.exists():
            raise FileNotFoundError(SONG_PATH)

        geometry = QApplication.primaryScreen().geometry()
        self.width = geometry.width()
        self.height = geometry.height()

        pygame.mixer.init()
        pygame.mixer.set_num_channels(MAX_CLONES)

        # Load the audio once; each channel plays it independently.
        self.song = pygame.mixer.Sound(str(SONG_PATH))

        self.characters = []

        # Initial character
        self.add_character()

        self.exit_pressed = False
        self.mouse_was_pressed = False

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_scene)
        self.timer.start(1000 // FPS)

        self.spawn_timer = QTimer(self)
        self.spawn_timer.timeout.connect(self.multiply)
        self.spawn_timer.start(3000)

        self.showFullScreen()

    def add_character(self, x=None, y=None):
        if len(self.characters) >= MAX_CLONES:
            return

        character = Character(self.width, self.height, x, y)

        channel = pygame.mixer.find_channel()

        if channel is not None:
            character.channel = channel
            character.sound = self.song
            channel.play(self.song)

        self.characters.append(character)

    def multiply(self):
        for _ in range(2):
            if len(self.characters) >= MAX_CLONES:
                break

            self.add_character()

    def update_scene(self):

        pressed = (
            key_pressed(VK_CONTROL) and
            key_pressed(VK_ALT) and
            key_pressed(VK_Q)
        )

        if pressed and not self.exit_pressed:
            self.timer.stop()
            self.spawn_timer.stop()

            pygame.mixer.stop()
            pygame.mixer.quit()

            self.close()
            QApplication.quit()
            return

        self.exit_pressed = pressed

        mouse_pressed = key_pressed(0x01)

        if mouse_pressed and not self.mouse_was_pressed:
            mouse_x, mouse_y = get_mouse_position()

            # Spawn at cursor position, relative to the overlay
            self.add_character(mouse_x, mouse_y)

        self.mouse_was_pressed = mouse_pressed

        for character in self.characters:
            character.update(self.width, self.height)

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        for character in self.characters:

            painter.save()

            painter.translate(QPointF(character.x, character.y))
            painter.rotate(character.angle)

            image = self.image.scaled(
                character.size,
                character.size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

            painter.drawPixmap(
                -image.width() // 2,
                -image.height() // 2,
                image
            )

            painter.restore()

        painter.end()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    overlay = MemeOverlay()
    sys.exit(app.exec())
