# Android Old Control (ADB Screen & Input for Android 4.x)

A lightweight Python utility to mirror and control legacy Android devices (Android 4.0–4.4 KitKat) over USB via ADB—designed for devices where `scrcpy` (which requires Android 5.0+) cannot run.

## Features
- **Direct USB Screen Mirroring:** Captures frames directly into PC RAM without writing temporary files to device storage.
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
  - Screen toggle and device power menu (`Reboot` / `Power Off`).
  - Automatically displays the connected device model in the window title.

## Requirements
- **OS:** Windows, Linux, or macOS.
- **Python 3.8+** with `Pillow` and `tkinter`.
- **ADB** (`Android SDK Platform Tools`) installed and available in `PATH`.
- **Device:** Android 4.0+ with **USB Debugging** enabled in Developer Options.

---

## Installation & Usage

### Windows
1. Install **Python 3** from [python.org](https://python.org "Download Python") (make sure to check **"Add Python to PATH"** during installation).
2. Download **Android SDK Platform Tools** from [https://android.com](https://android.com "Android SDK Platform Tools"), extract the ZIP, and add the folder to your system `PATH` (or simply copy `adb.exe`, `AdbWinApi.dll`, and `AdbWinUsbApi.dll` directly into the `android-old-control` folder).
3. Install the required USB drivers for your phone (e.g., Google USB Driver, Universal ADB Driver, or Spreadtrum/MTK drivers).
4. Open Command Prompt (`cmd`) or PowerShell, clone the repo, install `Pillow`, and run:
   ```cmd
   git clone https://github.com
   cd android-old-control
   pip install -r requirements.txt
   python control.py
   ```

### Linux (Arch Linux)
1. Install dependencies:
   ```bash
   sudo pacman -S android-tools python-pillow tk
   ```
2. Clone the repository and run:
   ```bash
   git clone https://github.com
   cd android-old-control
   python control.py
   ```

### Linux (Ubuntu / Debian)
1. Install dependencies:
   ```bash
   sudo apt update && sudo apt install adb python3-pil python3-pil.imagetk python3-tk
   ```
2. Clone the repository and run:
   ```bash
   git clone https://github.com
   cd android-old-control
   python3 control.py
   ```

### macOS
1. Install ADB and Python Tk support via [Homebrew](https://brew.sh "Homebrew"):
   ```bash
   brew install android-platform-tools python-tk
   ```
2. Clone the repository and run:
   ```bash
   git clone https://github.com
   cd android-old-control
   pip3 install -r requirements.txt
   python3 control.py
   ```

---

## Troubleshooting (Linux)

### Device shows up as MTP storage, but is missing in `adb devices`
1. Switch the USB mode in the phone's notification shade to **Camera (PTP)** and unmount/close the device in your file manager.
2. Add a `udev` rule for your device's vendor ID (e.g. `1782` for Spreadtrum):
   ```bash
   echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="1782", MODE="0666", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/51-android.rules
   sudo udevadm control --reload-rules && sudo udevadm trigger
   adb kill-server && adb devices
   ```

## Known Android 4.4 Limitations
- **Low Frame Rate (5–10 FPS):** Limited by the built-in `screencap` binary and USB 2.0 bandwidth.
- **No USB Audio Forwarding:** Android 4.4 lacks ADB audio capture (use Bluetooth or an AUX cable instead).
- **Shutdown without Root:** Unrooted Android 4.4 firmware allows `adb reboot`, while full `shutdown` requires root privileges.
