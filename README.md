# Android Old Control (ADB Screen & Input for Android 4.0 – 16+)

A lightweight Python utility to mirror and control Android devices (from legacy Android 4.0–4.4 KitKat up to modern Android 16+) over USB via ADB. Especially useful for legacy devices where `scrcpy` (which requires Android 5.0+) cannot run.

## Quick Start (Prebuilt Binaries)
You don't need to install Python if you use a prebuilt release:
1. Make sure **ADB** (`Android SDK Platform Tools`) is installed and added to your `PATH`.
2. Download the latest release for **Windows** (`.exe`), **Linux**, or **macOS** (`.zip`) from the [Releases](https://github.com "Android Old Control Releases") page.
3. Connect your Android device with **USB Debugging** enabled and run the executable.

---

## Features
- **Universal Android Support (4.0 – 16+):** Uses a direct PNG stream via `adb exec-out screencap -p` on modern Android (5.0 – 16+) for full compatibility with 10-bit/HDR displays, and falls back to a fast raw framebuffer stream with CRLF correction on legacy Android 4.x.
- **Direct USB Screen Mirroring:** Captures frames directly into PC RAM without writing temporary files to device storage.
- **Multi-Device Selector & Waiting Screen:** Automatically connects if one device is attached, lets you pick from a list if multiple devices are connected, or waits for a USB connection.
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
  - Dynamic window scaling (`−` / `+`).
  - Screen toggle and device reboot button (`Reboot`).
  - Automatically displays the connected device model and serial in the window title.

---

## Running from Source

### Requirements
- **OS:** Windows, Linux, or macOS.
- **Python 3.8+** with `Pillow` and `tkinter`.
- **ADB** (`Android SDK Platform Tools`) installed and available in `PATH`.

### Windows
1. Install **Python 3** from [python.org](https://python.org "Download Python") (check **"Add Python to PATH"**).
2. Download **Android SDK Platform Tools** from [https://android.com](https://android.com "Android SDK Platform Tools") and add the folder to `PATH` (or place `adb.exe`, `AdbWinApi.dll`, and `AdbWinUsbApi.dll` next to `control.py`).
3. Install USB drivers for your device, then run:
   ```cmd
   git clone https://github.com
   cd android-old-control
   pip install -r requirements.txt
   python control.py
   ```

### Linux (Arch Linux)
```bash
sudo pacman -S android-tools python-pillow tk
git clone https://github.com
cd android-old-control
python control.py
```

### Linux (Ubuntu / Debian)
```bash
sudo apt update && sudo apt install adb python3-pil python3-pil.imagetk python3-tk
git clone https://github.com
cd android-old-control
python3 control.py
```

### macOS
```bash
brew install android-platform-tools python-tk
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
- **Low Frame Rate (5–10 FPS):** Limited by the built-in `screencap` binary and USB bandwidth (for Android 5.0+, `scrcpy` is recommended if you need 60+ FPS).
- **No USB Audio Forwarding:** `screencap`-based mirroring does not capture audio (use Bluetooth or an AUX cable instead).
- **Shutdown without Root:** Unrooted Android 4.4 firmware allows `adb reboot`, while full `shutdown` requires root privileges.
