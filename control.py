import os, time, struct, shutil, tempfile, threading, subprocess, tkinter as tk
from io import BytesIO
from tkinter import messagebox
from PIL import Image, ImageTk

scale, rotation, latest_img, capture_mode, selected_serial = 0.65, 0, None, None, None
lock = threading.Lock()
SI = subprocess.STARTUPINFO() if os.name == "nt" else None
if SI: SI.dwFlags |= subprocess.STARTF_USESHOWWINDOW

def run_cmd(cmd, **kw): return subprocess.run(cmd, startupinfo=SI, **kw)
def popen_cmd(cmd, **kw): return subprocess.Popen(cmd, startupinfo=SI, **kw)
def adb(*a): run_cmd(["adb", *(["-s", selected_serial] if selected_serial else []), *a], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def get_devices():
    try:
        out = run_cmd(["adb", "devices"], capture_output=True, text=True, timeout=3).stdout
        res = list()
        for l in out.splitlines()[1:]:
            p = l.split()
            if len(p) >= 2 and p[1] == "device":
                m = run_cmd(["adb", "-s", p[0], "shell", "getprop", "ro.product.model"], capture_output=True, text=True, timeout=2).stdout.strip()
                res.append((p[0], m or "Android"))
        return res
    except Exception: return list()

def pick_device(root):
    global selected_serial
    devs = get_devices()
    if len(devs) == 1: selected_serial = devs[0][0]; return True
    win = tk.Toplevel(root); win.title("Select Device"); win.geometry("350x240"); win.resizable(False, False)
    lbl = tk.Label(win, text="Waiting for USB device...", font=("Arial", 10, "bold")); lbl.pack(pady=8)
    lb = tk.Listbox(win, font=("Arial", 10), height=6); lb.pack(fill=tk.BOTH, expand=True, padx=12)
    cur, ok = list(), list((False,))
    def refresh():
        nonlocal cur
        d = get_devices()
        if d != cur:
            cur = d; lb.delete(0, tk.END)
            if not d: lbl.config(text="No devices. Connect USB..."); lb.insert(tk.END, " (Waiting for USB Debugging)")
            else:
                lbl.config(text=f"Found {len(d)} device(s):")
                for s, m in d: lb.insert(tk.END, f" {m} [{s}]")
                lb.selection_set(0)
    def conn(e=None):
        if cur:
            sel = lb.curselection(); idx = sel[0] if sel else 0
            if idx < len(cur):
                global selected_serial; selected_serial = cur[idx][0]; ok[0] = True; win.destroy()
    def poll():
        if win.winfo_exists(): refresh(); win.after(1500, poll)
    lb.bind("<Double-Button-1>", conn)
    bf = tk.Frame(win); bf.pack(fill=tk.X, padx=12, pady=8)
    tk.Button(bf, text="↻ Refresh", command=refresh).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
    tk.Button(bf, text="▶ Connect", bg="#2ea44f", fg="white", command=conn).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
    refresh(); win.after(1500, poll); root.wait_window(win)
    return ok[0]
def decode_raw(data):
    if len(data) < 20: raise ValueError("short")
    w, h, fmt = struct.unpack("<III", data[:12])
    if not (0 < w <= 4000 and 0 < h <= 4000): raise ValueError("hdr")
    if len(data) >= 12 + w * h * 4:
        return Image.frombytes("RGBA", (w, h), data[-w * h * 4:])
    p = data[12:]
    return Image.frombytes("RGB", (w, h), p, "raw", "BGR;16") if (fmt == 4 or len(p) == w * h * 2) else Image.frombytes("RGBA", (w, h), p[:w * h * 4])

def grab():
    global capture_mode
    base = ["adb", "-s", selected_serial] if selected_serial else ["adb"]
    if capture_mode in (None, "raw_exec"):
        try:
            r = run_cmd([*base, "exec-out", "screencap"], capture_output=True, timeout=4)
            if r.returncode == 0 and len(r.stdout) > 20:
                im = decode_raw(r.stdout); capture_mode = "raw_exec"; return im
        except Exception: pass
        if capture_mode == "raw_exec": capture_mode = None
    if capture_mode in (None, "png"):
        try:
            r = run_cmd([*base, "exec-out", "screencap", "-p"], capture_output=True, timeout=6)
            i = r.stdout.find(b"\x89PNG")
            if r.returncode == 0 and i != -1:
                im = Image.open(BytesIO(r.stdout[i:])); im.load(); capture_mode = "png"; return im
        except Exception: pass
        if capture_mode == "png": capture_mode = None
    if capture_mode in (None, "raw"):
        try:
            r = run_cmd([*base, "shell", "screencap"], capture_output=True, timeout=5)
            im = decode_raw(r.stdout.replace(b"\r\n", b"\n")); capture_mode = "raw"; return im
        except Exception: pass
        if capture_mode == "raw": capture_mode = None
    capture_mode = "file"
    tp = os.path.join(tempfile.gettempdir(), f"s_{selected_serial or 'd'}.raw")
    adb("shell", "screencap", "/sdcard/s.raw"); adb("pull", "/sdcard/s.raw", tp)
    with open(tp, "rb") as f: im = decode_raw(f.read()); im.load(); return im

def try_h264_stream(ow, oh):
    if not shutil.which("ffmpeg"): return False
    base = ["adb", "-s", selected_serial] if selected_serial else ["adb"]
    try:
        sdk = int(run_cmd([*base, "shell", "getprop", "ro.build.version.sdk"], capture_output=True, text=True, timeout=2).stdout.strip() or "0")
    except Exception: sdk = 0
    if sdk < 21: return False
    sw, sh = (ow // 2) * 2, (oh // 2) * 2
    if sh > 1280:
        sw = int((ow * (1280 / oh)) // 2) * 2
        sh = 1280
    frame_sz = sw * sh * 3
    global latest_img
    while True:
        adb_p, ff_p = None, None
        try:
            adb_p = popen_cmd([*base, "exec-out", "screenrecord", "--bit-rate=2000000", "--size", f"{sw}x{sh}", "--output-format=h264", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            ff_p = popen_cmd(["ffmpeg", "-fflags", "nobuffer", "-flags", "low_delay", "-f", "h264", "-i", "pipe:0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{sw}x{sh}", "pipe:1"], stdin=adb_p.stdout, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            first_raw = ff_p.stdout.read(frame_sz)
            if len(first_raw) != frame_sz: return False
            with lock: latest_img = Image.frombytes("RGB", (sw, sh), first_raw)
            while True:
                buf = ff_p.stdout.read(frame_sz)
                if len(buf) != frame_sz: break
                im = Image.frombytes("RGB", (sw, sh), buf)
                with lock: latest_img = im
        except Exception: return False
        finally:
            for p in (ff_p, adb_p):
                if p:
                    try: p.terminate()
                    except Exception: pass
def loop(ow, oh):
    global latest_img
    pass
    while True:
        try:
            im = grab()
            with lock: latest_img = im
        except Exception: time.sleep(0.3)

def async_adb(*a): threading.Thread(target=adb, args=a, daemon=True).start()

root = tk.Tk(); root.withdraw()
if not pick_device(root): root.destroy(); raise SystemExit(0)
adb("shell", "svc", "power", "stayon", "usb")
title = run_cmd(["adb", "-s", selected_serial, "shell", "getprop", "ro.product.model"], capture_output=True, text=True).stdout.strip()
root.title(f"{title} ({selected_serial})" if title else selected_serial)

first = None
while first is None:
    try: first = grab()
    except Exception: time.sleep(0.3)

latest_img, orig_w, orig_h = first, first.width, first.height
if orig_h * scale > root.winfo_screenheight() - 150: scale = round((root.winfo_screenheight() - 150) / orig_h, 2)
def csize(): return (int(orig_h * scale), int(orig_w * scale)) if rotation in (90, 270) else (int(orig_w * scale), int(orig_h * scale))
w, h = csize()
cv = tk.Canvas(root, width=w, height=h, highlightthickness=0); cv.pack()

def upd_sz(): global w, h; w, h = csize(); cv.config(width=w, height=h)
def ch_sc(d): global scale; scale = max(0.2, min(1.5, round(scale + d, 2))); upd_sz()
def rot(): global rotation; rotation = (rotation + 90) % 360; upd_sz()
def mxy(cx, cy):
    px, py = cx / scale, cy / scale
    return (int(orig_w - py), int(px)) if rotation == 90 else (int(orig_w - px), int(orig_h - py)) if rotation == 180 else (int(py), int(orig_h - px)) if rotation == 270 else (int(px), int(py))

b1 = tk.Frame(root); b1.pack(fill=tk.X)
for t, k in [("◀ Back","4"),("● Home","3"),("▢ Recents","187"),("☰ Menu","82")]:
    tk.Button(b1, text=t, command=lambda c=k: async_adb("shell","input","keyevent",c)).pack(side=tk.LEFT, expand=True, fill=tk.X)

b2 = tk.Frame(root); b2.pack(fill=tk.X)
tk.Button(b2, text="↻ Rotate", command=rot).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(b2, text="🔍 −", command=lambda: ch_sc(-0.1)).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(b2, text="🔍 +", command=lambda: ch_sc(0.1)).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(b2, text="⏻ Screen", command=lambda: async_adb("shell","input","keyevent","26")).pack(side=tk.LEFT, expand=True, fill=tk.X)
tk.Button(b2, text="↻ Reboot", command=lambda: messagebox.askyesno("Reboot","Reboot device?",parent=root) and async_adb("reboot")).pack(side=tk.LEFT, expand=True, fill=tk.X)

root.update_idletasks()
root.minsize(max(w, b2.winfo_reqwidth() + 10), 200)
root.deiconify()
sp, pt = list((0, 0)), list((0.0,))
def on_p(e): pt[0] = time.time(); sp[0], sp[1] = mxy(e.x, e.y)
def on_r(e):
    x2, y2 = mxy(e.x, e.y); x1, y1 = sp; ms = int((time.time() - pt[0]) * 1000)
    if abs(x2 - x1) < 10 and abs(y2 - y1) < 10:
        async_adb("shell","input","tap",str(x2),str(y2)) if ms < 250 else async_adb("shell","input","swipe",str(x1),str(y1),str(x1),str(y1),str(ms))
    else: async_adb("shell","input","swipe",str(x1),str(y1),str(x2),str(y2),str(max(200, ms)))

def on_k(e):
    if e.keysym == "BackSpace": async_adb("shell","input","keyevent","67")
    elif e.keysym == "Return": async_adb("shell","input","keyevent","66")
    elif e.keysym == "Escape": async_adb("shell","input","keyevent","4")
    elif e.char and e.char.isprintable(): async_adb("shell","input","text",e.char.replace(" ","%s"))

cv.bind("<ButtonPress-1>", on_p); cv.bind("<ButtonRelease-1>", on_r)
cv.bind("<Button-3>", lambda e: async_adb("shell","input","keyevent","4"))
cv.bind("<Button-2>", lambda e: async_adb("shell","input","keyevent","3"))
root.bind("<Key>", on_k)

def ui():
    global latest_img
    im = None
    with lock:
        if latest_img is not None: im, latest_img = latest_img, None
    if im is not None:
        if rotation: im = im.rotate(rotation, expand=True)
        tk_im = ImageTk.PhotoImage(im.resize((w, h), Image.Resampling.NEAREST))
        cv.delete("all"); cv.create_image(0, 0, anchor=tk.NW, image=tk_im); cv.image = tk_im
    root.after(15, ui)

ui(); threading.Thread(target=loop, args=(orig_w, orig_h), daemon=True).start(); root.mainloop()
