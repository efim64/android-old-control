import os
import os
import time
import tempfile
import tempfile
import struct
import threading
import subprocess
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk

scale = 0.65
rotation = 0
latest_img = None
lock = threading.Lock()
use_file_fallback = False

def adb(*args):
    subprocess.run(["adb", *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def get_device_name():
    try:
        res = subprocess.run(["adb", "shell", "getprop", "ro.product.model"], capture_output=True, text=True, timeout=2)
        name = res.stdout.strip()
        if name:
            return name
    except Exception:
        pass
    return "Android Device"

adb("shell", "svc", "power", "stayon", "usb")

def decode_raw(data):
    if len(data) < 16:
        raise ValueError("short data")
    w, h, fmt = struct.unpack("<III", data[:12])
    if w <= 0 or h <= 0 or w > 4000 or h > 4000:
        raise ValueError("bad header")
    payload = data[12:]
    if fmt == 4 or len(payload) == w * h * 2:
        return Image.frombytes("RGB", (w, h), payload, "raw", "BGR;16")
    return Image.frombytes("RGBA", (w, h), payload[:w * h * 4])

def grab_frame():
    global use_file_fallback
    if not use_file_fallback:
        try:
            res = subprocess.run(["adb", "shell", "screencap"], capture_output=True)
            raw = res.stdout.replace(b"\r\n", b"\n")
            return decode_raw(raw)
        except Exception:
            use_file_fallback = True

    adb("shell", "screencap", "/sdcard/s.raw")
    adb("pull", "/sdcard/s.raw", os.path.join(tempfile.gettempdir(), "s.raw"))
    with open(os.path.join(tempfile.gettempdir(), "s.raw"), "rb") as f:
        return decode_raw(f.read())

def capture_loop():
    global latest_img
    while True:
        try:
            img = grab_frame()
            with lock:
                latest_img = img
        except Exception:
            time.sleep(0.3)

def run_async(*args):
    threading.Thread(target=adb, args=args, daemon=True).start()

root = tk.Tk()
root.title("Connecting...")

def open_power_menu():
    win = tk.Toplevel(root)
    win.title("Power")
    win.geometry("220x130")
    win.resizable(False, False)

    def do_shutdown():
        if messagebox.askyesno("Shutdown", "Power off the device?", parent=win):
            run_async("shell", "setprop sys.powerctl shutdown; svc power shutdown; reboot -p")
            win.destroy()

    def do_reboot():
        if messagebox.askyesno("Reboot", "Reboot the device?", parent=win):
            run_async("reboot")
            win.destroy()

    tk.Button(win, text="⏻ Power Off", bg="#d9534f", fg="white", command=do_shutdown).pack(fill=tk.X, padx=10, pady=6)
    tk.Button(win, text="↻ Reboot", command=do_reboot).pack(fill=tk.X, padx=10, pady=4)
    tk.Button(win, text="Cancel", command=win.destroy).pack(fill=tk.X, padx=10, pady=4)

first = None
while first is None:
    try:
        first = grab_frame()
    except Exception:
        time.sleep(0.3)

root.title(get_device_name())
orig_w, orig_h = first.width, first.height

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
    scale = max(0.35, min(1.5, round(scale + delta, 2)))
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
tk.Button(bar2, text="⏻ Power", command=open_power_menu).pack(side=tk.LEFT, expand=True, fill=tk.X)

threading.Thread(target=capture_loop, daemon=True).start()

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
        canvas.create_image(0, 0, anchor=tk.NW, image=tk_img)
        canvas.image = tk_img
    root.after(20, update_ui)

update_ui()
root.mainloop()
