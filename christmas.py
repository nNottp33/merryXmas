#!/usr/bin/env python3
"""ต้นคริสต์มาส 3 มิติจากตัวอักษรนับหมื่นตัว สำหรับทำการ์ด

    python3 christmas.py          สร้าง index.html (การ์ดสำหรับ GitHub Pages)
    python3 christmas.py --play   ดูต้นไม้หมุนในเทอร์มินัล (Ctrl+C เพื่อหยุด)

ไฟล์นี้คำนวณตำแหน่ง ทิศ และสีของทุกตัวอักษร ส่วน template.html ทำให้ขยับในเบราว์เซอร์
ใช้แค่ไลบรารีมาตรฐาน (Python 3.8+)
"""
import base64
import json
import math
import random
import re
import shutil
import sys
import time
from array import array
from pathlib import Path

# ───────────── แก้ข้อความตรงนี้ ─────────────
FIREWORKS = ["Merry Christmas", "นะงับที่รัก"]  # ตัวหนังสือพลุด้านบน ต่อกันเป็นเส้นโค้ง ส่วนละสี
MESSAGE = [
    "ขอบคุณที่อยู่ข้างกันมาตลอดทั้งปี",
    "มีเธออยู่ด้วย วันธรรมดาก็อบอุ่นเหมือนวันคริสต์มาส",
    "ปีหน้าและทุกๆ ปีหลังจากนี้ มาแต่งต้นไม้ด้วยกันอีกนะ",
    "จากคนที่รักเธอที่สุด",
]
# โค้ดที่พิมพ์โชว์ในการ์ด: (โค้ด, สิ่งที่เกิดกับต้นไม้เมื่อพิมพ์จบบรรทัด)
CODE = [
    ("from christmas import Tree", ""),
    ("tree = Tree(needles=11000)", ""),
    ("tree.grow()", "grow"),
    ('tree.wrap(garland="gold")', "garland"),
    ("tree.light(lamps=150)", "balls"),
    ('tree.bow(color="red")', "bow"),
    ("tree.gifts(hidden=True)", "gifts"),
    ("", ""),
    ('print(love_letter(to="ที่รัก"))', ""),
]
# เพลงจากคลิป YouTube (ตัวเล่นซ่อนไว้ ได้ยินแต่เสียง): รหัสท้ายลิงก์และวินาทีที่เริ่ม
# ถ้าคลิปไม่เล่นภายใน 2.5 วินาทีหลังกดเปิดการ์ด จะเล่นกล่องดนตรี Silent Night แทน
YOUTUBE_ID = "hbBCFdCtXME"
YOUTUBE_START = 0
# หรือใส่ YOUTUBE_ID = "" แล้ววางไฟล์เพลงไว้ข้างๆ index.html แทน
SONG_FILE = "song.mp3"
SONG_START = 18          # เริ่มเล่นที่วินาทีที่เท่าไร (ท่อนฮุค) ถ้าตัดไฟล์มาแล้วให้ใส่ 0

# ───────────── ปรับต้นไม้ตรงนี้ ─────────────
NEEDLES = 11000          # จำนวนใบสน
LAYERS = 13              # จำนวนชั้นกิ่ง
WIDTH = 0.44             # รัศมีที่โคน (ความสูงต้น = 1)
GARLAND_TURNS = 5.3      # สายทองพันกี่รอบ
LAMPS = 150              # จำนวนดวงไฟ
GREENS = ["#1f7a3c", "#2f9a4e", "#3fb863", "#1a6a3a", "#68d489"]
LAMP_COLORS = ["#ffc94d", "#ffe9b8", "#ff5a62", "#6d97ff", "#8ff0a8"]
GOLD = ["#ffc23d", "#ffd96b", "#f7a928"]
GIFTS = [                # (มุมรอบต้น, ระยะจากต้น, กว้าง, สูง, สีกล่อง, สีโบว์)
    (0.2, 0.44, 0.17, 0.13, "#d42a3c", "#ffe2a8"), (1.25, 0.46, 0.13, 0.11, "#4b74e8", "#ffffff"),
    (2.2, 0.44, 0.16, 0.10, "#2f9e5b", "#ff6b78"), (3.3, 0.46, 0.14, 0.14, "#efa83e", "#b3202f"),
    (4.3, 0.44, 0.15, 0.10, "#d0678f", "#fff0d2"), (5.3, 0.47, 0.12, 0.12, "#f3e4c8", "#d42a3c"),
]
# ────────────────────────────────────────────

NEEDLE, GARLAND, LAMP, BOW, SKIRT, GIFT, TRUNK, GROUND, SPARK, HALO = range(10)
GLYPHS = "*+x%#@0o/=~-H&.v"     # 16 ตัว ตรงกับแผ่นตัวอักษรใน template.html
FOOT = 0.1                      # พุ่มใบเริ่มเหนือพื้นเท่านี้
BOW_Y = 1.045
FIELDS = 16                     # จำนวนค่าต่อหนึ่งจุด
SCALE = 8000                    # เก็บทศนิยมเป็นจำนวนเต็ม 16 บิต
GOLDEN_ANGLE = math.pi * (3 - math.sqrt(5))
rng = random.Random(25)         # ล็อกค่าสุ่ม รันกี่ครั้งก็ได้ต้นเดิม
points = []


def rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def add(kind, pos, normal, color, glyph, size, birth=0.0, offset=(0, 0), seed=None):
    """เพิ่มหนึ่งตัวอักษร birth = ลำดับการโผล่ (0 ถึง 1) offset = ระยะเลื่อนบนจอ"""
    length = math.sqrt(sum(v * v for v in normal)) or 1
    points.append((*pos, *(v / length for v in normal), *rgb(color), kind, birth,
                   GLYPHS.index(glyph), size, *offset, rng.random() if seed is None else seed))


def cone(u):
    """รัศมีพุ่มใบที่ความสูง u (0 = โคน, 1 = ยอด)"""
    return WIDTH * (1 - u) ** 0.92 + 0.012


def surface(u, angle, out=1.0):
    r = cone(u) * out
    return math.sin(angle) * r, FOOT + u * (1 - FOOT), math.cos(angle) * r


def outward(angle, up=0.35):
    return math.sin(angle), up, math.cos(angle)


def needles():
    """กิ่งเป็นชั้นๆ แผ่รอบลำต้น ปลายกิ่งลู่ลงเล็กน้อย"""
    for _ in range(NEEDLES):
        while True:                                     # โคนกว้างกว่าจึงมีใบมากกว่า
            u = rng.random()
            if rng.random() < (1 - u) * 0.92 + 0.08:
                break
        layer = round(u * LAYERS)
        level = min(0.995, max(0, layer / LAYERS + rng.gauss(0, 0.021)))
        count = 9 + round(12 * (1 - level))
        angle = rng.randrange(count) / count * math.tau + layer * 0.7 + rng.gauss(0, 0.13)
        along = rng.random() ** 0.42                    # หนาแน่นที่ปลายกิ่ง
        reach = cone(level) * along * rng.uniform(0.92, 1.07)
        y = FOOT + level * (1 - FOOT) + 0.03 - 0.055 * along ** 2 * (1 - level * 0.6)
        add(NEEDLE, (math.sin(angle) * reach, y, math.cos(angle) * reach), outward(angle, 0.45),
            rng.choice(GREENS), rng.choice("*x%&v+"), rng.uniform(0.011, 0.019), level)


def garland():
    count = 3000
    for i in range(count):
        s = i / count
        u = 0.07 + 0.87 * s ** 0.88
        angle = s * GARLAND_TURNS * math.tau + 2.2
        x, y, z = surface(u, angle, 1.05)
        y += 0.008 * math.sin(angle * 5) + rng.gauss(0, 0.003)
        add(GARLAND, (x, y, z), outward(angle, 0.2), rng.choice(GOLD), rng.choice("*o+"),
            rng.uniform(0.010, 0.016), s)


def lamps():
    shapes = [(2, 3), (2, 2), (3, 2), (2, 1), (1, 2)]
    for i in range(LAMPS):
        u = 1 - math.sqrt((i + 0.5) / LAMPS) * 0.985
        angle = i * GOLDEN_ANGLE
        pos, normal = surface(u, angle, 1.03), outward(angle, 0.1)
        color, (wide, tall), seed = rng.choice(LAMP_COLORS), rng.choice(shapes), rng.random()
        birth = rng.random()
        for dx in range(wide):
            for dy in range(tall):
                add(LAMP, pos, normal, color, "0", 0.0155, birth,
                    (dx - (wide - 1) / 2, dy - (tall - 1) / 2), seed)
        add(HALO, pos, normal, color, ".", 0.1, birth, seed=seed)


def bow():
    """โบว์แดงบนยอด หันหาผู้ชมเสมอ"""
    front = (0, 0.2, 1)
    for i in range(520):
        side, a = 1 if i % 2 else -1, rng.random() * math.tau
        ring = rng.uniform(0.72, 1) if rng.random() < 0.72 else rng.random() ** 0.5
        x = side * (0.05 + math.cos(a) * 0.045 * ring)
        y = math.sin(a) * 0.029 * ring * (0.75 + abs(x) * 6) + abs(x) * 0.12
        add(BOW, (x, BOW_Y + y, 0.05), front, "#ff3b4e" if ring > 0.7 else "#a5182c", "#", 0.0125)
    for i in range(240):
        side, t = 1 if i % 2 else -1, rng.random()
        x = side * (0.006 + t * 0.042 + 0.006 * math.sin(t * 7)) + rng.gauss(0, 0.0035)
        add(BOW, (x, BOW_Y - t * 0.105, 0.055), front, "#f03349", "#", 0.0125)
    for _ in range(60):
        add(BOW, (rng.gauss(0, 0.006), BOW_Y + rng.gauss(0, 0.007), 0.06), front, "#ff8b95", "@", 0.0135)


def skirt():
    """ผ้าปูโคนต้นสีครีม ชายผ้าเป็นระลอก"""
    for ring in range(22):
        f = ring / 21
        r = 0.16 + 0.35 * f
        count = int(r * math.tau / 0.0155)
        for i in range(count):
            angle = i / count * math.tau
            wave = math.sin(angle * 13)
            radius = r * (1 + 0.035 * f * wave)
            pos = math.sin(angle) * radius, 0.085 - 0.085 * f ** 1.5, math.cos(angle) * radius
            hem = ring >= 20
            tone = "#ff5a6a" if hem else rng.choice(["#fff3dc", "#f1dfc0", "#ffe9c9"])
            add(SKIRT, pos, (math.sin(angle) * 0.7 + 0.2 * wave, 0.8, math.cos(angle) * 0.7),
                tone, "=" if hem else rng.choice("/~="), 0.0165, f)


def gifts():
    step = 0.0135
    for index, (angle, away, wide, tall, color, ribbon) in enumerate(GIFTS):
        cx, cz = math.sin(angle) * away, math.cos(angle) * away
        turn = angle + 0.35 * (-1) ** index
        n, h = round(wide / step), round(tall / step)

        def corner(x, y, z, normal, tone, glyph):
            c, s = math.cos(turn), math.sin(turn)
            add(GIFT, (cx + x * c + z * s, y, cz - x * s + z * c),
                (normal[0] * c + normal[2] * s, normal[1], -normal[0] * s + normal[2] * c),
                tone, glyph, 0.0172, index / len(GIFTS))

        half = wide / 2
        for i in range(n + 1):
            a = -half + i / n * wide
            band = abs(a) < 0.017
            for j in range(h + 1):
                tone, glyph = (ribbon, "H") if band else (color, "=" if j >= h - 1 else "#")
                y = j / h * tall
                corner(a, y, half, (0, 0, 1), tone, glyph)
                corner(a, y, -half, (0, 0, -1), tone, glyph)
                corner(half, y, a, (1, 0, 0), tone, glyph)
                corner(-half, y, a, (-1, 0, 0), tone, glyph)
            for k in range(n + 1):
                b = -half + k / n * wide
                tone, glyph = (ribbon, "H") if band or abs(b) < 0.017 else (color, "%")
                corner(a, tall, b, (0, 1, 0), tone, glyph)
        for i in range(70):                                # โบว์บนกล่อง
            side, a = 1 if i % 2 else -1, rng.random() * math.tau
            corner(side * (0.024 + math.cos(a) * 0.022), tall + 0.018 + math.sin(a) * 0.014, 0,
                   (0, 0.6, 1), ribbon, "@")


def trunk():
    for _ in range(420):
        angle, y = rng.random() * math.tau, rng.random() * 0.22
        add(TRUNK, (math.sin(angle) * 0.036, y, math.cos(angle) * 0.036), outward(angle, 0),
            rng.choice(["#8a5230", "#6d3f24"]), "H", 0.017)


def ground():
    for ring in range(26):
        r = 0.12 + ring * 0.047
        count = int(r * math.tau / 0.03)
        for i in range(count):
            angle = i / count * math.tau
            add(GROUND, (math.sin(angle) * r, 0, math.cos(angle) * r), (0, 1, 0), "#7288b8", "-", 0.021, r)


def sparks():
    """birth < 0.25 = ประกายแรกที่โคน นอกนั้นฟุ้งรอบต้นตอนกำลังโต"""
    for i in range(800):
        angle, up = rng.random() * math.tau, rng.uniform(-0.5, 1)
        flat = math.sqrt(1 - up * up)
        add(SPARK, (math.sin(angle) * flat, up, math.cos(angle) * flat), (0, 0, 1),
            rng.choice(["#ffe2a0", "#ffd070", "#fff8e6"]), rng.choice("**+"), rng.uniform(0.013, 0.021),
            0.25 * i / 260 if i < 260 else 0.25 + 0.75 * rng.random())


def grow_tree():
    if not points:
        for part in (ground, trunk, needles, garland, lamps, bow, skirt, gifts, sparks):
            part()
        points.sort(key=lambda p: p[9] == HALO)     # แสงเรืองไว้ท้ายสุด วาดแยกรอบ
    return points


def pack():
    """ย่อทุกจุดเป็นจำนวนเต็ม 16 บิต แล้วแปลงเป็นข้อความฝังในหน้าเว็บ"""
    data = array("h")
    for p in grow_tree():
        # x y z | nx ny nz | r g b | kind birth glyph size | ox oy seed
        for i, v in enumerate(p):
            data.append(round(v * SCALE) if i < 6 or i in (10, 12, 15) else round(v * 2) if i in (13, 14) else int(v))
    if sys.byteorder == "big":
        data.byteswap()
    return base64.b64encode(data.tobytes()).decode()


def highlight(line):
    """แบ่งโค้ดเป็นชิ้นพร้อมชนิดสี: [(ชนิด, ข้อความ), ...]"""
    rules = [("str", r'"[^"]*"'), ("kw", r"\b(?:from|import|True)\b"), ("num", r"\b\d+\b"),
             ("fn", r"\w+(?=\()"), ("", r"\w+|\s+|.")]
    pattern = "|".join(f"({p})" for _, p in rules)
    return [(rules[m.lastindex - 1][0], m.group()) for m in re.finditer(pattern, line)]


def silent_night():
    """ทำนอง Silent Night: (โน้ต MIDI, จำนวนจังหวะ)"""
    a = [(67, 1.5), (69, 0.5), (67, 1), (64, 3)]
    b = [(69, 2), (69, 1), (72, 1.5), (71, 0.5), (69, 1)]
    return (a + a
            + [(74, 2), (74, 1), (71, 3), (72, 2), (72, 1), (67, 3)]
            + b + a + b + a
            + [(74, 2), (74, 1), (77, 1.5), (74, 0.5), (71, 1), (72, 3), (76, 3)]
            + [(72, 1), (67, 1), (64, 1), (67, 1.5), (65, 0.5), (62, 1), (60, 6)])


def build():
    data = {
        "fireworks": FIREWORKS,
        "message": MESSAGE,
        "code": [{"parts": highlight(line), "action": action} for line, action in CODE],
        "youtube": YOUTUBE_ID, "youtubeStart": YOUTUBE_START, "songFile": SONG_FILE, "songStart": SONG_START, "song": silent_night(),
        "glyphs": GLYPHS, "fields": FIELDS, "scale": SCALE,
        "points": pack(), "halos": sum(p[9] == HALO for p in points),
    }
    here = Path(__file__).resolve().parent
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = (here / "template.html").read_text(encoding="utf-8").replace("__DATA__", text)
    out = here / "index.html"
    out.write_text(page, encoding="utf-8")
    print(f"created {out} ({out.stat().st_size // 1024} KB, {len(points):,} characters)")


def play():
    """วาดต้นที่เสร็จแล้วลงเทอร์มินัล หมุนไปเรื่อยๆ"""
    solid = [p for p in grow_tree() if p[9] not in (GROUND, SPARK, HALO)]
    print("\033[2J\033[?25l", end="")
    spin = 0.0
    try:
        while True:
            size = shutil.get_terminal_size()
            high = min(size.lines - 2, int(size.columns / 2.2))
            wide = int(high * 2.2)
            depth, cells = {}, {}
            c, s = math.cos(spin), math.sin(spin)
            for p in solid:
                x, y, z, nx, ny, nz = p[:6]
                if p[9] != BOW:
                    x, z, nx, nz = x * c + z * s, z * c - x * s, nx * c + nz * s, nz * c - nx * s
                row = round((1.12 - y + z * 0.16) / 1.25 * high)
                col = round(wide / 2 + x / 1.25 * high * 2)
                if z > depth.get((row, col), -9):
                    light = min(1, 0.25 + 0.95 * max(0, -0.5 * nx + 0.45 * ny + 0.72 * nz))
                    depth[row, col] = z
                    cells[row, col] = "\033[38;2;%d;%d;%dm%s" % (*(int(v * light) for v in p[6:9]), GLYPHS[p[11]])
            print("\033[H" + "\033[K\n".join("".join(cells.get((r, k), " ") for k in range(wide))
                                             for r in range(high)), end="\033[0m", flush=True)
            spin += 0.06
            time.sleep(0.03)
    except KeyboardInterrupt:
        pass
    finally:
        print("\033[0m\033[?25h")


if __name__ == "__main__":
    play() if "--play" in sys.argv else build()
