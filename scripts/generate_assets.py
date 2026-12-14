"""Regenerate the tray icons and three reminder sounds."""
import math
import os
import struct
import wave

from PIL import Image, ImageDraw


ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def generate_icons():
    icon_img = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(icon_img)
    idraw.rounded_rectangle([36, 44, 92, 114], radius=16, fill=(138, 201, 38), outline=(60, 120, 20), width=4)
    idraw.rectangle([48, 26, 80, 44], fill=(180, 185, 190), outline=(90, 95, 100), width=3)
    idraw.rounded_rectangle([44, 16, 84, 28], radius=4, fill=(120, 125, 130), outline=(60, 65, 70), width=3)
    idraw.polygon([(64, 56), (54, 76), (64, 88), (74, 76)], fill=(255, 255, 255, 230))
    idraw.line([46, 54, 46, 104], fill=(200, 240, 140, 200), width=3)

    icon_img.save(os.path.join(ASSETS_DIR, 'icon.png'))
    icon_img.save(os.path.join(ASSETS_DIR, 'icon.ico'), format='ICO', sizes=[(16,16), (32,32), (64,64), (128,128)])
    print("Saved icon.png and icon.ico")

def generate_sound_effects():
    def write_wav(filename, samples, sample_rate=44100):
        filepath = os.path.join(ASSETS_DIR, filename)
        with wave.open(filepath, 'w') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            data = struct.pack('<' + ('h' * len(samples)), *samples)
            wav.writeframes(data)
        print(f"Generated audio: {filename}")

    sample_rate = 44100

    # 1. enter.wav: friendly ascending 2-tone retro chime
    samples_enter = []
    for freq, duration in [(523.25, 0.12), (783.99, 0.20)]:
        n_samples = int(sample_rate * duration)
        for i in range(n_samples):
            t = i / sample_rate
            env = (1.0 - i / n_samples) ** 1.5
            val = math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)
            samples_enter.append(int(val * env * 12000))
    write_wav('enter.wav', samples_enter)

    # 2. drink.wav: happy sparkly victory chime
    samples_drink = []
    for freq, duration in [(523.25, 0.08), (659.25, 0.08), (783.99, 0.09), (1046.50, 0.30)]:
        n_samples = int(sample_rate * duration)
        for i in range(n_samples):
            t = i / sample_rate
            env = (1.0 - i / n_samples) ** 1.3
            val = math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(6 * math.pi * freq * t)
            samples_drink.append(int(val * env * 14000))
    write_wav('drink.wav', samples_drink)

    # 3. snooze.wav: gentle soft descending note
    samples_snooze = []
    for freq, duration in [(392.00, 0.14), (329.63, 0.25)]:
        n_samples = int(sample_rate * duration)
        for i in range(n_samples):
            t = i / sample_rate
            env = (1.0 - i / n_samples) ** 1.8
            val = math.sin(2 * math.pi * freq * t)
            samples_snooze.append(int(val * env * 10000))
    write_wav('snooze.wav', samples_snooze)

if __name__ == '__main__':
    os.makedirs(ASSETS_DIR, exist_ok=True)
    generate_icons()
    generate_sound_effects()
    print("All assets successfully built in assets/!")
