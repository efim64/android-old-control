# Android Old Control (ADB Screen & Input for Android 4.0 – 16+)

A lightweight Python utility to mirror and control Android devices (from legacy Android 4.0–4.4 KitKat up to modern Android 16+) over USB via ADB. Designed both for legacy devices where `scrcpy` cannot run and for modern devices with smooth H.264 streaming.

## Quick Start (Prebuilt Binaries)
You don't need to install Python if you use a prebuilt release:
1. Make sure **ADB** (`Android SDK Platform Tools`) is installed and added to your `PATH`.
2. *(Optional, for smooth 30 FPS video on Android 5.0+)* Install **FFmpeg** and add it to `PATH`. Without FFmpeg, the app automatically falls back to PNG/raw `screencap` mode.
3. Download the latest release for **Windows** (`.exe`), **Linux**, or **macOS** (`.zip`) from the [Releases](https://github.com "Android Old Control Releases") page.
4. Connect your Android device with **USB Debugging** enabled and run the executable.

---

## Features
- **Adaptive Streaming Engine (Android 4.0 – 16+):**
  - **Android 5.0 – 16+ (with FFmpeg):** Streams low-latency H.264 video via `adb exec-out screenrecord` for smooth 25–30 FPS playback.
  - **Android 5.0 – 16+ (without FFmpeg):** Uses direct PNG frames via `adb exec-out screencap -p`.
  - **Legacy Android 4.x:** Uses a fast raw framebuffer stream with CRLF correction directly into RAM.
- **Multi-Device Selector & Waiting Screen:** Automatically connects if one device is attached, lets you pick from a list if multiple devices are connected, or waits for a USB connection.
- **Auto-Fit Window & Dynamic Scaling:** Automatically adjusts initial window size to fit your monitor height, plus live `−` / `+` zoom buttons.
- **Full Mouse & Keyboard Control:**
  - Left Click — Tap (`tap`).
  - Left Click & Hold (≥ 0.25s) — Long press (`long press`).
  - Left Drag — Swipe (`swipe`).
  - Right Click / `Esc` — Back button.
  - Middle Click — Home button.
  - Keyboard typing, `Backspace`, and `Enter`.
- **Navigation & Utility Bar:**
  - `Back`, `Home`, `Recents` (app switcher), and `Menu` buttons.
  - Live screen rotation (`0° / 90° / 180° / 270°`) with automatic touch coordinate remapping.
  - Screen toggle and device reboot button (`Reboot`).
  - Displays the connected device model and serial in the window title.

---

## Running from Source

### Requirements
- **OS:** Windows, Linux, or macOS.
- **Python 3.8+** with `Pillow` and `tkinter`.
- **ADB** (`Android SDK Platform Tools`) in `PATH`.
- **FFmpeg** *(optional, recommended for smooth H.264 streaming on Android 5.0+)*.

### Windows
1. Install **Python 3** from [python.org](https://python.org "Download Python") (check **"Add Python to PATH"**).
2. Download **Android SDK Platform Tools** from [https://android.com](https://android.com "Android SDK Platform Tools") and add the folder to `PATH` (or place `adb.exe`, `AdbWinApi.dll`, and `AdbWinUsbApi.dll` next to `control.py`).
3. *(Optional)* Install **FFmpeg** (`winget install Gyan.FFmpeg`) for 30 FPS H.264 streaming on Android 5.0+.
4. Install USB drivers for your device, then run:
   ```cmd
   git clone https://github.com
   cd android-old-control
   pip install -r requirements.txt
   python control.py
   ```

### Linux (Arch Linux)
```bash
sudo pacman -S android-tools python-pillow tk ffmpeg
git clone https://github.com
cd android-old-control
python control.py
```

### Linux (Ubuntu / Debian)
```bash
sudo apt update && sudo apt install adb python3-pil python3-pil.imagetk python3-tk ffmpeg
git clone https://github.com
cd android-old-control
python3 control.py
```

### macOS
```bash
brew install android-platform-tools python-tk ffmpeg
git clone https://github.com
cd android-old-control
pip3 install -r requirements.txt
python3 control.py
```

---

## Troubleshooting

### Linux: Device shows up as MTP storage, but is missing in `adb devices`
1. Switch the USB mode in the phone's notification shade to **Camera (PTP)** and unmount/close the device in your file manager.
2. Add a `udev` rule for your device's vendor ID (e.g. `1782` for Spreadtrum):
   ```bash
   echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="1782", MODE="0666", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/51-android.rules
   sudo udevadm control --reload-rules && sudo udevadm trigger
   adb kill-server && adb devices
   ```

### realme / OPPO / OnePlus / Xiaomi: Screen is visible, but mouse clicks don't work
Enable **Disable permission monitoring** (or **USB debugging (Security settings)** on Xiaomi) at the bottom of **Developer Options** on your phone.

## Known Limitations
- **Android 4.x Frame Rate (5–10 FPS):** Legacy Android 4.x does not support stdout H.264 piping over ADB and is limited by `screencap` + USB 2.0 bandwidth.
- **No USB Audio Forwarding:** Audio capture over ADB is not supported (use Bluetooth or an AUX cable instead).
- **Shutdown without Root:** Unrooted Android 4.4 firmware allows `adb reboot`, while full `shutdown` requires root privileges.
