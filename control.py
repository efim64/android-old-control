import os
import time
import struct
import tempfile
import threading
import subprocess
import tkinter as tk
from io import BytesIO
from tkinter import messagebox
from PIL import Image, ImageTk

scale = 0.65
rotation = 0
latest_img = None
lock = threading.Lock()
capture_mode = None
selected_serial = None

STARTUPINFO = None
if os.name == "nt":
    STARTUPINFO = subprocess.STARTUPINFO()
    STARTUPINFO.dwFlags |= subprocess.STARTF_USESHOWWINDOW

def run_cmd(cmd, **kwargs):
    return subprocess.run(cmd, startupinfo=STARTUPINFO, **kwargs)

def adb(*args):
    base = ["adb"]
    if selected_serial:
        base += ["-s", selected_serial]
    run_cmd([*base, *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def get_connected_devices():
    try:
        res = run_cmd(["adb", "devices"], capture_output=True, text=True, timeout=3)
        devices = []
        for line in res.stdout.splitlines()[1:]:
            parts = line.strip().split()
            if len(parts) >= 2 and parts[1] == "device":
                serial = parts[0]
                m = run_cmd(["adb", "-s", serial, "shell", "getprop", "ro.product.model"], capture_output=True, text=True, timeout=2)
                model = m.stdout.strip() or "Android Device"
                devices.append((serial, model))
        return devices
    except Exception:
        return []

def select_device_dialog(root):
    global selected_serial
    devices = get_connected_devices()
    if len(devices) == 1:
        selected_serial = devices[0][0]
        return True

    win = tk.Toplevel(root)
    win.title("Select Device")
    win.geometry("360x260")
    win.resizable(False, False)

    lbl = tk.Label(win, text="Connect a device with USB Debugging enabled:", font=("Arial", 10, "bold"))
    lbl.pack(pady=(12, 6), padx=10)

    listbox = tk.Listbox(win, font=("Arial", 10), height=6)
    listbox.pack(fill=tk.BOTH, expand=True, padx=14, pady=4)

    current_devices = []
    chosen = [False]

    def refresh_list():
        nonlocal current_devices
        devs = get_connected_devices()
        if devs != current_devices:
            current_devices = devs
            listbox.delete(0, tk.END)
            if not devs:
                lbl.config(text="No devices found. Waiting for USB connection...")
                listbox.insert(tk.END, "  (Connect your Android device via USB)")
            else:
                lbl.config(text=f"Found {len(devs)} device(s). Select one to connect:")
                for serial, model in devs:
                    listbox.insert(tk.END, f"  {model}  [{serial}]")
                listbox.selection_set(0)

    def on_connect(event=None):
        if not current_devices:
            return
        sel = listbox.curselection()
        idx = sel[0] if sel else 0
        if idx < len(current_devices):
            global selected_serial
            selected_serial = current_devices[idx][0]
            chosen[0] = True
            win.destroy()

    def auto_poll():
        if not win.winfo_exists():
            return
        refresh_list()
        win.after(1500, auto_poll)

    listbox.bind("<Double-Button-1>", on_connect)

    btn_frame = tk.Frame(win)
    btn_frame.pack(fill=tk.X, padx=14, pady=10)
    tk.Button(btn_frame, text="↻ Refresh", command=refresh_list).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
    tk.Button(btn_frame, text="▶ Connect", bg="#2ea44f", fg="white", command=on_connect).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0))

    refresh_list()
    win.after(1500, auto_poll)
    win.protocol("WM_DELETE_WINDOW", win.destroy)
    root.wait_window(win)
    return chosen[0]

def get_device_name():
    try:
        res = run_cmd(["adb", "-s", selected_serial, "shell", "getprop", "ro.product.model"], capture_output=True, text=True, timeout=2)
        name = res.stdout.strip()
        if name:
            return f"{name} ({selected_serial})"
    except Exception:
        pass
    return selected_serial or "Android Device"

def decode_raw(data):
    if len(data) < 20:
        raise ValueError("short data")
    w, h, fmt = struct.unpack("<III", data[:12])
    if w <= 0 or h <= 0 or w > 4000 or h > 4000:
        raise ValueError("bad header")
    if len(data) >= 16 + w * h * 4:
        payload = data[16:]
        return Image.frombytes("RGBA", (w, h), payload[:w * h * 4])
    payload = data[12:]
    if fmt == 4 or len(payload) == w * h * 2:
        return Image.frombytes("RGB", (w, h), payload, "raw", "BGR;16")
    return Image.frombytes("RGBA", (w, h), payload[:w * h * 4])
def grab_frame():
    global capture_mode
    base = ["adb", "-s", selected_serial] if selected_serial else ["adb"]

    if capture_mode in (None, "png_exec"):
        try:
            res = run_cmd([*base, "exec-out", "screencap", "-p"], capture_output=True, timeout=8)
            idx = res.stdout.find(b"\x89PNG")
            if res.returncode == 0 and idx != -1:
                img = Image.open(BytesIO(res.stdout[idx:]))
                img.load()
                capture_mode = "png_exec"
                return img
        except Exception:
            pass
        if capture_mode == "png_exec":
            capture_mode = None

    if capture_mode in (None, "raw_shell"):
        try:
            res = run_cmd([*base, "shell", "screencap"], capture_output=True, timeout=5)
            raw = res.stdout.replace(b"\r\n", b"\n")
            img = decode_raw(raw)
            capture_mode = "raw_shell"
            return img
        except Exception:
            pass
        if capture_mode == "raw_shell":
            capture_mode = None

    capture_mode = "raw_file"
    tmp_path = os.path.join(tempfile.gettempdir(), f"s_{selected_serial or 'dev'}.raw")
    adb("shell", "screencap", "/sdcard/s.raw")
    adb("pull", "/sdcard/s.raw", tmp_path)
    with open(tmp_path, "rb") as f:
        img = decode_raw(f.read())
        img.load()
        return img

def capture_loop():
    global latest_img
    while True:
        try:
            img = grab_frame()
            with lock:
                latest_img = img
        except Exception as e:
            print("Frame error:", e)
            time.sleep(0.3)

def run_async(*args):
    threading.Thread(target=adb, args=args, daemon=True).start()

root = tk.Tk()
root.withdraw()

if not select_device_dialog(root):
    root.destroy()
    raise SystemExit(0)

adb("shell", "svc", "power", "stayon", "usb")
root.title(get_device_name())

def confirm_reboot():
    if messagebox.askyesno("Reboot", "Reboot the device?", parent=root):
        run_async("reboot")

first = None
while first is None:
    try:
        first = grab_frame()
    except Exception:
        time.sleep(0.3)

latest_img = first
orig_w, orig_h = first.width, first.height

screen_h = root.winfo_screenheight()
if orig_h * scale > screen_h - 150:
    scale = round((screen_h - 150) / orig_h, 2)

def get_canvas_size():
    if rotation in (90, 270):
        return int(orig_h * scale), int(orig_w * scale)
    return int(orig_w * scale), int(orig_h * scale)

w, h = get_canvas_size()
canvas = tk.Canvas(root, width=w, height=h, highlightthickness=0)
canvas.pack()

def update_canvas_size():
    global w, h
    w, h = get_canvas_size()
    canvas.config(width=w, height=h)

def change_scale(delta):
    global scale
    scale = max(0.2, min(1.5, round(scale + delta, 2)))
    update_canvas_size()

def rotate_screen():
    global rotation
    rotation = (rotation + 90) % 360
    update_canvas_size()

def map_coords(cx, cy):
    px = cx / scale
    py = cy / scale
    if rotation == 90:
        return int(orig_w - py), int(px)
    elif rotation == 180:
        return int(orig_w - px), int(orig_h - py)
    elif rotation == 270:
        return int(py), int(orig_h - px)
    return int(px), int(py)

bar1 = tk.Frame(root)
bar1.pack(fill=tk.X)
tk.Button(bar1, text="◀ Back", command=lambda: run_async("shell", "input", "keyevent", "4")).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(bar1, text="● Home", command=lambda: run_async("shell", "input", "keyevent", "3")).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(bar1, text="▢ Recents", command=lambda: run_async("shell", "input", "keyevent", "187")).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(bar1, text="☰ Menu", command=lambda: run_async("shell", "input", "keyevent", "82")).pack(side=tk.LEFT, expand=True, fill=tk.X)

bar2 = tk.Frame(root)
bar2.pack(fill=tk.X)
tk.Button(bar2, text="↻ Rotate", command=rotate_screen).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(bar2, text="🔍 −", command=lambda: change_scale(-0.1)).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(bar2, text="🔍 +", command=lambda: change_scale(0.1)).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(bar2, text="⏻ Screen", command=lambda: run_async("shell", "input", "keyevent", "26")).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(bar2, text="↻ Reboot", command=confirm_reboot).pack(side=tk.LEFT, expand=True, fill=tk.X)

root.deiconify()

start_pos = [0, 0]
press_time = 0.0

def on_press(e):
    global press_time
    press_time = time.time()
    start_pos[0], start_pos[1] = map_coords(e.x, e.y)

def on_release(e):
    x2, y2 = map_coords(e.x, e.y)
    x1, y1 = start_pos
    hold_ms = int((time.time() - press_time) * 1000)

    if abs(x2 - x1) < 10 and abs(y2 - y1) < 10:
        if hold_ms < 250:
            run_async("shell", "input", "tap", str(x2), str(y2))
        else:
            run_async("shell", "input", "swipe", str(x1), str(y1), str(x1), str(y1), str(hold_ms))
    else:
        swipe_ms = max(200, hold_ms)
        run_async("shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(swipe_ms))

def on_key(e):
    if e.keysym == "BackSpace":
        run_async("shell", "input", "keyevent", "67")
    elif e.keysym == "Return":
        run_async("shell", "input", "keyevent", "66")
    elif e.keysym == "Escape":
        run_async("shell", "input", "keyevent", "4")
    elif e.char and e.char.isprintable():
        run_async("shell", "input", "text", e.char.replace(" ", "%s"))

canvas.bind("<ButtonPress-1>", on_press)
canvas.bind("<ButtonRelease-1>", on_release)
canvas.bind("<Button-3>", lambda e: run_async("shell", "input", "keyevent", "4"))
canvas.bind("<Button-2>", lambda e: run_async("shell", "input", "keyevent", "3"))
root.bind("<Key>", on_key)

def update_ui():
    global latest_img
    img_to_draw = None
    with lock:
        if latest_img is not None:
            img_to_draw = latest_img
            latest_img = None
    if img_to_draw is not None:
        if rotation != 0:
            img_to_draw = img_to_draw.rotate(rotation, expand=True)
        frame = img_to_draw.resize((w, h), Image.Resampling.NEAREST)
        tk_img = ImageTk.PhotoImage(frame)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor=tk.NW, image=tk_img)
        canvas.image = tk_img
    root.after(20, update_ui)

update_ui()
threading.Thread(target=capture_loop, daemon=True).start()
root.mainloop()
