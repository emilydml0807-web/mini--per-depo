"""喝水小狗：一只住在桌面上的博美像素小狗，定时提醒你喝水。

只用 Python 标准库（tkinter），无需安装第三方依赖。
- Windows：双击 water_dog.pyw
- macOS / Linux：python3 water_dog.pyw
- 备用普通窗口模式：python3 water_dog.pyw --window
"""
import json
import math
import random
import sys
import time
import tkinter as tk
from datetime import date
from pathlib import Path

# ---------------- 可以随意修改的设置 ----------------
INTERVAL_MIN = 10       # 默认每隔多少分钟提醒一次
SNOOZE_MIN = 2          # 点「等一下」后多少分钟再提醒
REMIND_SECONDS = 60     # 没人理它时，提醒显示多少秒后收起
DOG_SIZE = 2            # 小狗大小：1 迷你，2 小，3 大
SOUND = True            # 提醒时是否响一声
MESSAGES = [
    "汪！该喝水啦～",
    "主人，喝口水吧！",
    "咕咚咕咚时间到！",
    "起来接杯水，动一动～",
    "你的水杯在想你，汪！",
]
# ----------------------------------------------------

SAVE_FILE = Path.home() / ".water_dog.json"
IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
WINDOWED = "--window" in sys.argv   # 备用：普通窗口模式，不透明但最稳
FONT = "Microsoft YaHei UI" if IS_WIN else "PingFang SC" if IS_MAC else "Noto Sans CJK SC"
TICK_MS = 60

FUR, SHADE, DEEP = "#FFFDF7", "#F3E7D3", "#DDCAB0"   # 白毛的三层颜色
DARK, LINE = "#3A2A26", "#7A6355"
INNER, PINK, TONGUE, TONGUE2 = "#D9B3A8", "#F9C9C4", "#E8637A", "#C9465F"
GLASS, WATER = "#DDF3FF", "#58B7F0"
GRID_W, GRID_H = 58, 50


# ---------------- 画小狗 ----------------
class Sprite:
    """在小网格上画图形，自动描边，再放大成像素画。"""

    def __init__(self):
        self.g = [[None] * GRID_W for _ in range(GRID_H)]

    def dot(self, x, y, color):
        if 0 <= x < GRID_W and 0 <= y < GRID_H:
            self.g[y][x] = color

    def oval(self, cx, cy, rx, ry, color):
        for y in range(GRID_H):
            for x in range(GRID_W):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    self.g[y][x] = color

    def fluff(self, cx, cy, rx, ry, color, spikes=16, amp=0.13, turn=0.0):
        """毛茸茸的圆：边缘带一圈毛尖。"""
        for y in range(GRID_H):
            for x in range(GRID_W):
                dx, dy = (x - cx) / rx, (y - cy) / ry
                wave = (math.atan2(dy, dx) / math.tau * spikes + turn) % 1
                if math.hypot(dx, dy) <= 1 + amp * (1 - 2 * abs(wave - 0.5) * 2):
                    self.g[y][x] = color

    def tri(self, p, q, r, color):
        def side(a, b, x, y):
            return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])
        for y in range(GRID_H):
            for x in range(GRID_W):
                k = [side(p, q, x, y), side(q, r, x, y), side(r, p, x, y)]
                if min(k) >= 0 or max(k) <= 0:
                    self.g[y][x] = color

    def rect(self, x, y, w, h, color):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.dot(i, j, color)

    def outline(self):
        edge = []
        for y in range(GRID_H):
            for x in range(GRID_W):
                if self.g[y][x] is None and any(
                    0 <= x + a < GRID_W and 0 <= y + b < GRID_H and self.g[y + b][x + a]
                    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))
                ):
                    edge.append((x, y))
        for x, y in edge:
            self.g[y][x] = LINE

    def blocks(self, flip=False):
        """把像素合并成尽量少的色块：(x0, y0, x1, y1, 颜色)。"""
        done, open_runs = [], {}
        for y in range(GRID_H + 1):
            runs = {}
            if y < GRID_H:
                row = self.g[y][::-1] if flip else self.g[y]
                x = 0
                while x < GRID_W:
                    start, color = x, row[x]
                    while x < GRID_W and row[x] == color:
                        x += 1
                    if color:
                        key = (start, x, color)
                        runs[key] = open_runs.pop(key, y)
            done += [(a, top, b, y, c) for (a, b, c), top in open_runs.items()]
            open_runs = runs
        return done


def draw_sitting(tail, blink, happy, cup):
    s = Sprite()
    # 翘起来的大尾巴
    tx = 43 + tail * 0.6
    s.fluff(tx, 28, 8.5, 9.5, SHADE, 13, 0.2, tail * 0.1)
    s.fluff(tx - 0.5, 26.5, 6.5, 7.5, FUR, 11, 0.2, tail * 0.1)
    # 身体、前爪
    s.fluff(27, 38, 14, 9, SHADE, 18, 0.12)
    s.oval(21, 46, 3.8, 2.6, FUR)
    s.oval(33, 46, 3.8, 2.6, FUR)
    for fx in (20, 22, 32, 34):
        s.rect(fx, 47, 1, 2, DEEP)
    # 胸前的大毛领
    s.fluff(27, 34, 11.5, 10, FUR, 14, 0.15, 0.3)
    for hx, hy in ((21, 38), (25, 41), (29, 41), (33, 38), (27, 37)):
        s.rect(hx, hy, 1, 3, SHADE)
    # 尖耳朵
    lift = 1 if happy else 0
    for m in (1, -1):
        def p(x, y):
            return 27 - m * x, y - lift
        s.tri(p(10.5, 3), p(14, 14), p(3, 9), FUR)
        s.rect(round(p(10.5, 0)[0]) - 1, 3 - lift, 3, 3, FUR)
        s.tri(p(10, 5), p(11.5, 11), p(6, 9), INNER)
    # 头：先垫一层阴影，和毛领分开
    s.fluff(27, 19.5, 14.5, 11.5, DEEP, 20, 0.1)
    s.fluff(27, 18, 14.5, 11.5, FUR, 20, 0.1)
    s.oval(27, 23, 6, 4, SHADE)
    s.oval(27, 22.3, 5.5, 3.6, "#FFFFFF")
    # 眼睛
    for ex in (19, 32):
        if blink:
            s.rect(ex, 18, 4, 1, DARK)
        else:
            s.rect(ex, 16, 4, 3, DARK)
            s.rect(ex + 1, 15, 2, 5, DARK)
            s.dot(ex + 1, 16, "#FFFFFF")
    s.rect(17, 21, 3, 1, PINK)
    s.rect(35, 21, 3, 1, PINK)
    # 舌头、嘴、鼻子
    s.rect(25, 24, 5, 5 if happy else 3, TONGUE)
    s.rect(26, 29 if happy else 27, 3, 1, TONGUE)
    s.rect(27, 25, 1, 3 if happy else 1, TONGUE2)
    s.rect(23, 23, 9, 1, DARK)
    s.dot(22, 22, DARK)
    s.dot(32, 22, DARK)
    s.rect(25, 19, 5, 2, DARK)
    s.rect(26, 21, 3, 1, DARK)
    s.rect(27, 22, 1, 1, DARK)
    s.dot(26, 19, "#8A7A76")
    # 水杯
    if cup:
        s.rect(1, 37, 9, 11, GLASS)
        s.rect(2, 40, 7, 7, WATER)
        s.rect(3, 41, 1, 4, "#FFFFFF")
    s.outline()
    return s


def draw_walking(step):
    s = Sprite()
    swing = (2, 0, -2, 0)[step]
    bob = step % 2
    # 远侧的腿
    s.rect(16 - swing, 38, 4, 10, DEEP)
    s.rect(33 + swing, 38, 4, 10, DEEP)
    # 身体
    s.fluff(25, 34 - bob, 14.5, 8.5, SHADE, 18, 0.13)
    s.fluff(25, 32.5 - bob, 13.5, 7.5, FUR, 16, 0.12)
    # 近侧的腿
    for lx in (12 + swing, 29 - swing):
        s.rect(lx, 39, 4, 9, FUR)
        s.rect(lx, 46, 5, 2, FUR)
        s.rect(lx + 2, 47, 1, 1, DEEP)
    # 搭在背上的大尾巴
    s.fluff(12, 23 - bob, 8.5, 8.5, DEEP, 13, 0.2, step * 0.12)
    s.fluff(11.5, 22 - bob, 8, 8, FUR, 13, 0.2, step * 0.12)
    s.rect(11, 22 - bob, 1, 4, SHADE)
    s.rect(14, 20 - bob, 1, 4, SHADE)
    # 毛领
    s.fluff(36, 30 - bob, 9.5, 9.5, SHADE, 14, 0.15)
    s.fluff(36.5, 28.5 - bob, 9, 9, FUR, 14, 0.15)
    # 耳朵
    s.tri((44, 5 - bob), (40, 11 - bob), (49, 12 - bob), SHADE)
    s.tri((34, 4 - bob), (31, 14 - bob), (41, 10 - bob), FUR)
    s.tri((35, 6 - bob), (34, 12 - bob), (39, 10 - bob), INNER)
    # 头
    s.fluff(40, 20 - bob, 11, 10, DEEP, 16, 0.1)
    s.fluff(40.5, 18.5 - bob, 11, 10, FUR, 16, 0.1)
    s.rect(47, 24 - bob, 3, 4, TONGUE)
    s.oval(49.5, 21 - bob, 4.8, 3, "#FFFFFF")
    s.rect(45, 23 - bob, 7, 1, DARK)
    s.rect(52, 18 - bob, 3, 3, DARK)
    s.oval(44.5, 17 - bob, 1.8, 2.2, DARK)
    s.dot(44, 16 - bob, "#FFFFFF")
    s.rect(41, 21 - bob, 3, 1, PINK)
    s.outline()
    return s


# ---------------- 小狗的行为 ----------------
class WaterDog:
    def __init__(self):
        if IS_WIN:
            try:
                import ctypes
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass

        self.root = root = tk.Tk()
        root.title("喝水小狗")
        if not IS_MAC:
            root.withdraw()   # macOS 上无边框窗口先藏再显示，可能就回不来了

        # 高分屏放大
        self.u = max(1.0, root.winfo_fpixels("1i") / 96) if IS_WIN else 1.0
        self.px = max(1, round(DOG_SIZE * self.u))
        self.w = max(self.s(250), GRID_W * self.px)
        self.dog_h = GRID_H * self.px
        self.hop_room = self.s(16)
        self.h = self.s(112) + self.hop_room + self.dog_h

        # 无边框、置顶、透明背景
        bg = "#FDF1DC"
        if not WINDOWED:
            root.overrideredirect(True)
        root.attributes("-topmost", True)
        if WINDOWED:
            root.resizable(False, False)
        elif IS_WIN:
            bg = "#010203"
            root.attributes("-transparentcolor", bg)
        elif IS_MAC:
            bg = "systemTransparent"
            root.attributes("-transparent", True)
        root.configure(bg=bg)
        self.cv = tk.Canvas(root, width=self.w, height=self.h, bg=bg,
                            highlightthickness=0, bd=0)
        self.cv.pack()

        self.frames = {}
        self.dog = "dog"
        self.shown, self.hop = None, 0

        # 状态
        self.load()
        self.mode = "sit"            # sit / walk / remind
        self.tick_no = 0
        self.facing = 1
        self.walk_left = 0
        self.happy_until = 0
        self.bubble_until = None
        self.next_at = time.time() + self.interval * 60
        self.roam = tk.BooleanVar(value=self.data.get("roam", True))
        self.interval_var = tk.IntVar(value=self.interval)

        self.sw, self.sh = root.winfo_screenwidth(), root.winfo_screenheight()
        self.x = self.sw - self.w - self.s(40)
        self.y = self.sh - self.h - self.s(56)
        self.place()

        self.build_menu()
        self.cv.bind("<ButtonPress-1>", self.on_press)
        self.cv.bind("<B1-Motion>", self.on_drag)
        self.cv.bind("<ButtonRelease-1>", self.on_release)
        for button in ("<Button-2>", "<Button-3>"):
            self.cv.bind(button, self.on_menu)
        self.drag = None

        root.deiconify()
        root.update_idletasks()
        root.lift()
        if IS_MAC:
            print(f"小狗已启动（Python {sys.version.split()[0]}，"
                  f"Tk {root.tk.call('info', 'patchlevel')}）。按 Control+C 可退出。", flush=True)
            self.mac_keep_visible()
            root.after(1000, self.guard)
        self.say(f"汪！每 {self.interval} 分钟\n我会提醒你喝水～", seconds=5)
        self.tick()

    # ---- macOS：别让窗口自己消失 ----
    def mac_keep_visible(self):
        """切到别的程序、别的桌面或全屏程序时，小狗依然显示。"""
        if WINDOWED:
            return
        try:
            import ctypes
            objc = ctypes.cdll.LoadLibrary("/usr/lib/libobjc.A.dylib")
            objc.objc_getClass.restype = ctypes.c_void_p
            objc.objc_getClass.argtypes = [ctypes.c_char_p]
            objc.sel_registerName.restype = ctypes.c_void_p
            objc.sel_registerName.argtypes = [ctypes.c_char_p]
            address = ctypes.cast(objc.objc_msgSend, ctypes.c_void_p).value

            def send(obj, name, *args, ret=ctypes.c_void_p, types=()):
                fn = ctypes.CFUNCTYPE(ret, ctypes.c_void_p, ctypes.c_void_p, *types)(address)
                return fn(obj, objc.sel_registerName(name), *args)

            app = send(objc.objc_getClass(b"NSApplication"), b"sharedApplication")
            windows = send(app, b"windows")
            for i in range(send(windows, b"count", ret=ctypes.c_ulong)):
                win = send(windows, b"objectAtIndex:", i, types=(ctypes.c_ulong,))
                send(win, b"setHidesOnDeactivate:", False, ret=None, types=(ctypes.c_bool,))
                # 1 = 出现在所有桌面，256 = 可以叠在全屏程序上
                send(win, b"setCollectionBehavior:", 1 | 256, ret=None, types=(ctypes.c_ulong,))
        except Exception as err:
            print("窗口设置没有生效：", err, flush=True)

    def guard(self):
        """每秒看一眼，窗口不见了就叫回来。"""
        if not WINDOWED:
            if not self.root.winfo_viewable():
                self.root.deiconify()
            self.root.attributes("-topmost", True)
        self.root.after(1000, self.guard)

    def s(self, n):
        return round(n * self.u)

    def place(self):
        self.root.geometry(f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}")

    # ---- 存档 ----
    def load(self):
        try:
            self.data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            self.interval = max(1, int(self.data.get("interval", INTERVAL_MIN)))
            self.data["count"] = int(self.data.get("count", 0))
        except Exception:
            self.data, self.interval = {"count": 0}, INTERVAL_MIN

    def save(self):
        self.data["interval"] = self.interval
        self.data["roam"] = self.roam.get()
        try:
            SAVE_FILE.write_text(json.dumps(self.data), encoding="utf-8")
        except OSError:
            pass

    def today_count(self):
        today = date.today().isoformat()
        if self.data.get("date") != today:
            self.data.update(date=today, count=0)
        return self.data["count"]

    # ---- 菜单 ----
    def build_menu(self):
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="")
        self.menu.add_separator()
        self.menu.add_command(label="我刚喝了一杯", command=self.drink)
        self.menu.add_command(label="马上提醒一次（测试）", command=self.remind)
        sub = tk.Menu(self.menu, tearoff=0)
        for m in sorted({5, 10, 15, 20, 30, 45, 60, INTERVAL_MIN}):
            sub.add_radiobutton(label=f"{m} 分钟", value=m, variable=self.interval_var,
                                command=self.change_interval)
        self.menu.add_cascade(label="提醒间隔", menu=sub)
        self.menu.add_checkbutton(label="允许散步", variable=self.roam, command=self.save)
        self.menu.add_separator()
        self.menu.add_command(label="退出", command=self.root.destroy)

    def on_menu(self, e):
        self.menu.entryconfigure(0, label=f"今天喝了 {self.today_count()} 杯水",
                                 state="disabled")
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()

    def change_interval(self):
        self.interval = self.interval_var.get()
        self.next_at = time.time() + self.interval * 60
        self.save()
        self.mode = "sit"
        self.say(f"好的！改成每 {self.interval} 分钟～", seconds=3)

    # ---- 鼠标 ----
    def on_press(self, e):
        if "button" in self.cv.gettags("current"):
            self.drag = None
            return
        self.drag = [e.x_root, e.y_root, self.x, self.y, False]

    def on_drag(self, e):
        if not self.drag:
            return
        dx, dy = e.x_root - self.drag[0], e.y_root - self.drag[1]
        if abs(dx) + abs(dy) > 4:
            self.drag[4] = True
        if self.drag[4]:
            self.x, self.y = self.drag[2] + dx, self.drag[3] + dy
            self.place()

    def on_release(self, e):
        drag, self.drag = self.drag, None
        if drag and not drag[4] and self.mode != "remind":
            left = max(1, round((self.next_at - time.time()) / 60))
            self.mode = "sit"
            self.happy_until = time.time() + 2
            self.say(f"今天喝了 {self.today_count()} 杯\n再过约 {left} 分钟叫你～", seconds=3)

    # ---- 气泡 ----
    def say(self, text, seconds=None, buttons=False):
        self.cv.delete("bubble")
        u, w = self.s, self.w
        x0, x1, y0 = u(8), w - u(8), u(4)
        y1 = u(96) if buttons else u(70)
        shift = 0 if buttons else u(26)
        y0, y1 = y0 + shift, y1 + shift
        r, mid = u(14), w // 2
        pts = []
        for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ix = px + r if px == x0 else px - r
            iy = py + r if py == y0 else py - r
            corner = [(px, iy), (px, iy), (px, py), (ix, py), (ix, py)]
            pts += corner if (px == x0) == (py == y0) else corner[::-1]
        self.cv.create_polygon(pts, smooth=True, fill="#FFFFFF", outline=DARK,
                               width=u(2), tags="bubble")
        self.cv.create_polygon(mid - u(8), y1 - u(1), mid + u(8), y1 - u(1), mid, y1 + u(10),
                               fill="#FFFFFF", outline=DARK, width=u(2), tags="bubble")
        self.cv.create_rectangle(mid - u(6), y1 - u(4), mid + u(6), y1 - u(1) + 1,
                                 fill="#FFFFFF", outline="", tags="bubble")
        ty = y0 + u(27) if buttons else (y0 + y1) // 2
        self.cv.create_text(mid, ty, text=text, fill=DARK, justify="center",
                            font=(FONT, -u(16), "bold"), tags="bubble")
        if buttons:
            self.button(mid - u(54), y1 - u(26), "喝啦！", WATER, "#FFFFFF", self.drink, "yes")
            self.button(mid + u(54), y1 - u(26), "等一下", "#F1E4D3", DARK, self.snooze, "later")
        self.bubble_until = time.time() + seconds if seconds else None

    def button(self, cx, cy, text, fill, fg, command, name):
        u, tags = self.s, ("bubble", "button", name)
        self.cv.create_rectangle(cx - u(46), cy - u(15), cx + u(46), cy + u(15),
                                 fill=fill, outline=DARK, width=u(2), tags=tags)
        self.cv.create_text(cx, cy, text=text, fill=fg,
                            font=(FONT, -u(14), "bold"), tags=tags)
        self.cv.tag_bind(name, "<Button-1>", lambda e: self.root.after_idle(command))
        self.cv.tag_bind(name, "<Enter>", lambda e: self.cv.configure(cursor="hand2"))
        self.cv.tag_bind(name, "<Leave>", lambda e: self.cv.configure(cursor=""))

    # ---- 提醒 ----
    def remind(self):
        self.mode = "remind"
        self.say(random.choice(MESSAGES), seconds=REMIND_SECONDS, buttons=True)
        self.next_at = time.time() + self.interval * 60
        self.root.attributes("-topmost", True)
        self.root.lift()
        if SOUND:
            self.root.bell()

    def drink(self):
        self.data["count"] = self.today_count() + 1
        self.save()
        self.finish(self.interval)
        self.say(f"真棒！今天第 {self.data['count']} 杯～", seconds=3)

    def snooze(self):
        self.finish(SNOOZE_MIN)
        self.say(f"好吧，{SNOOZE_MIN} 分钟后\n我再来叫你！", seconds=3)

    def finish(self, minutes):
        self.mode = "sit"
        self.cv.configure(cursor="")
        self.happy_until = time.time() + 3
        self.next_at = time.time() + minutes * 60

    # ---- 动画 ----
    def frame(self, kind, *args):
        key = (kind, *args)
        if key not in self.frames:
            if kind == "sit":
                self.frames[key] = draw_sitting(*args).blocks()
            else:
                step, facing = args
                self.frames[key] = draw_walking(step).blocks(flip=facing < 0)
        return key

    def show(self, key, hop):
        """直接用色块画小狗（部分 macOS 的透明窗口显示不了图片）。"""
        if key != self.shown:
            self.cv.delete("dog")
            p = self.px
            left = (self.w - GRID_W * p) // 2
            top = self.h - self.dog_h - hop
            for x0, y0, x1, y1, color in self.frames[key]:
                self.cv.create_rectangle(left + x0 * p, top + y0 * p, left + x1 * p,
                                         top + y1 * p, fill=color, outline="", width=0,
                                         tags="dog")
            self.cv.tag_lower("dog")
            self.shown = key
        elif hop != self.hop:
            self.cv.move("dog", 0, self.hop - hop)
        self.hop = hop

    def tick(self):
        self.tick_no += 1
        n, now = self.tick_no, time.time()

        if now >= self.next_at:
            self.remind()
        if self.bubble_until and now >= self.bubble_until:
            self.cv.delete("bubble")
            self.bubble_until = None
            if self.mode == "remind":
                self.mode = "sit"

        hop = 0
        if self.mode == "walk":
            nx = self.x + self.facing * self.s(2)
            self.walk_left -= 1
            if self.walk_left <= 0 or not 0 <= nx <= self.sw - self.w:
                self.mode = "sit"
            elif not self.drag:
                self.x = nx
                self.place()
            img = self.frame("walk", n // 3 % 4, self.facing)
        else:
            remind = self.mode == "remind"
            happy = remind or now < self.happy_until
            tail = (0, 2, 4, 2)[n // (2 if happy else 6) % 4]
            blink = not happy and n % 60 < 3
            if remind:
                hop = (0, 6, 11, 13, 11, 6, 0, 0, 0, 0, 0, 0)[n % 12]
            img = self.frame("sit", tail, blink, happy, remind)
            # 偶尔起来散个步
            if (not happy and not self.drag and not self.bubble_until and self.roam.get()
                    and 0 <= self.x <= self.sw - self.w and random.random() < 0.003):
                self.mode = "walk"
                self.walk_left = random.randint(40, 110)
                room_right = self.sw - self.w - self.x
                self.facing = 1 if random.random() < room_right / max(1, self.sw - self.w) else -1

        self.show(img, self.s(hop))
        self.root.after(TICK_MS, self.tick)


if __name__ == "__main__":
    WaterDog().root.mainloop()
