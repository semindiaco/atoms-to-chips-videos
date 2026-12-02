import cairo, math, json, random, re, subprocess, sys, os

W, H, FPS = 1080, 1920, 30
PAD = 0.45          # silence after each line
LEAD = 0.15         # silence before each line
SCRIPT = json.load(open("script.json"))
DURS = json.load(open("durs.json"))
ORDER = [s["id"] for s in SCRIPT]
TEXT = {s["id"]: s["text"] for s in SCRIPT}
SCENE_LEN = {k: LEAD + DURS[k] + PAD for k in ORDER}
SCENE_START = {}
acc = 0
for k in ORDER:
    SCENE_START[k] = acc
    acc += SCENE_LEN[k]

FONT = "Poppins"
YEL = (1.0, 0.85, 0.2)
WHITE = (1, 1, 1)
PINK = (1.0, 0.45, 0.6)
TEAL = (0.2, 0.85, 0.8)
ORANGE = (1.0, 0.5, 0.35)
GREEN = (0.35, 0.87, 0.5)
BLUE = (0.38, 0.65, 0.98)
PURPLE = (0.66, 0.45, 0.98)

# ---------- word timing (estimated, proportional) ----------
def word_times(sid):
    words = TEXT[sid].split()
    weights = []
    for w in words:
        c = len(re.sub(r"[^A-Za-z0-9]", "", w)) + 2.0
        p = 0
        if w.endswith("..."): p = 7
        elif w[-1] in ".?!": p = 5
        elif w[-1] in ",": p = 2.5
        weights.append((c, p))
    tot = sum(c + p for c, p in weights)
    dur = DURS[sid] - 0.25
    t = LEAD + 0.1
    out = []
    for w, (c, p) in zip(words, weights):
        d = dur * c / tot
        out.append((w, t, t + d))
        t += d + dur * p / tot
    return out

WT = {k: word_times(k) for k in ORDER}

def kw(sid, word, nth=0):
    n = 0
    for w, a, b in WT[sid]:
        if re.sub(r"[^a-z]", "", w.lower()).startswith(word.lower()):
            if n == nth:
                return a
            n += 1
    raise KeyError(word)

# ---------- helpers ----------
def clamp(x, a=0, b=1): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def eo(t): t = clamp(t); return 1 - (1 - t) ** 3
def eio(t): t = clamp(t); return 3 * t * t - 2 * t * t * t
def eback(t):
    t = clamp(t); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def prog(t, a, d): return clamp((t - a) / d)

def font(ctx, size, bold=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def text(ctx, s, x, y, size, color=WHITE, alpha=1, scale=1, rot=0, stroke=10, bold=True, maxw=980):
    if alpha <= 0 or scale <= 0: return
    font(ctx, size, bold)
    ext = ctx.text_extents(s)
    k = min(1, maxw / max(1, ext.x_advance))
    ctx.save()
    ctx.translate(x, y); ctx.rotate(rot); ctx.scale(scale * k, scale * k)
    ctx.move_to(-ext.x_advance / 2, size * 0.35)
    ctx.text_path(s)
    if stroke:
        ctx.set_source_rgba(0.04, 0.03, 0.12, alpha)
        ctx.set_line_width(stroke); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*color, alpha); ctx.fill()
    ctx.restore()

def pop_text(ctx, s, x, y, size, t, start, color=WHITE, end=None, rot=0, **kw_):
    if t < start: return
    a = 1
    if end is not None and t > end:
        a = 1 - prog(t, end, 0.25)
    text(ctx, s, x, y, size, color, alpha=a, scale=eback(prog(t, start, 0.35)), rot=rot, **kw_)

def circle(ctx, x, y, r, color, alpha=1):
    ctx.arc(x, y, max(0.1, r), 0, 2 * math.pi)
    ctx.set_source_rgba(*color, alpha); ctx.fill()

def blob_path(ctx, x, y, r, t, seed=0, amp=0.04, sx=1, sy=1):
    n = 64
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        rr = r * (1 + amp * math.sin(3 * a + t * 2.1 + seed) + amp * 0.6 * math.sin(5 * a - t * 1.7 + seed * 2))
        px, py = x + rr * math.cos(a) * sx, y + rr * math.sin(a) * sy
        (ctx.move_to if i == 0 else ctx.line_to)(px, py)
    ctx.close_path()

def face(ctx, x, y, s, t, mood="happy", look=(0, 0), blink_seed=0, shades=False):
    # eyes
    ex = 0.32 * s; ey = -0.08 * s; er = 0.17 * s
    blink = 1.0
    ph = (t + blink_seed) % 3.3
    if ph < 0.12: blink = 0.15
    for sgn in (-1, 1):
        cx, cy = x + sgn * ex, y + ey
        ctx.save(); ctx.translate(cx, cy); ctx.scale(1, blink)
        circle(ctx, 0, 0, er, WHITE)
        circle(ctx, look[0] * er * 0.35, look[1] * er * 0.35, er * 0.55, (0.08, 0.06, 0.15))
        circle(ctx, look[0] * er * 0.35 + er * 0.2, look[1] * er * 0.35 - er * 0.2, er * 0.18, WHITE)
        ctx.restore()
        if mood == "sad":
            ctx.set_source_rgb(0.08, 0.06, 0.15); ctx.set_line_width(0.05 * s)
            ctx.move_to(cx - sgn * er * 1.1, cy - er * 1.5); ctx.line_to(cx + sgn * er * 0.6, cy - er * 1.1); ctx.stroke()
    if shades:
        ctx.set_source_rgb(0.05, 0.05, 0.08)
        for sgn in (-1, 1):
            cx = x + sgn * ex
            ctx.rectangle(cx - er * 1.3, y + ey - er * 0.9, er * 2.6, er * 1.6); ctx.fill()
        ctx.set_line_width(0.05 * s); ctx.move_to(x - ex, y + ey - er * 0.4); ctx.line_to(x + ex, y + ey - er * 0.4); ctx.stroke()
    # mouth
    ctx.set_source_rgb(0.08, 0.06, 0.15)
    ctx.set_line_width(0.07 * s); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    my = y + 0.25 * s
    if mood == "happy":
        ctx.arc(x, my - 0.08 * s, 0.18 * s, 0.15 * math.pi, 0.85 * math.pi); ctx.stroke()
    elif mood == "wow":
        ctx.save(); ctx.translate(x, my); ctx.scale(1, 1.3); ctx.arc(0, 0, 0.09 * s, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    elif mood == "sad":
        ctx.arc(x, my + 0.14 * s, 0.15 * s, 1.2 * math.pi, 1.8 * math.pi); ctx.stroke()
    # blush
    for sgn in (-1, 1):
        circle(ctx, x + sgn * 0.5 * s, y + 0.15 * s, 0.09 * s, (1, 0.5, 0.6), 0.45)

def mito(ctx, x, y, s, t, rot=0, mood="happy", look=(0, 0), alpha=1, faced=True):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    ctx.push_group()
    ctx.save(); ctx.scale(1, 0.55)
    ctx.arc(0, 0, s, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(*ORANGE); ctx.fill()
    ctx.save(); ctx.scale(1, 0.55); ctx.arc(0, 0, s * 0.86, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(1, 0.72, 0.6); ctx.fill()
    # cristae
    ctx.set_source_rgb(*ORANGE); ctx.set_line_width(s * 0.07); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    n = 6
    ctx.move_to(-s * 0.75, 0)
    for i in range(n):
        xx = -s * 0.75 + (i + 0.5) * s * 1.5 / n
        yy = (s * 0.36) * (1 if i % 2 == 0 else -1)
        ctx.line_to(xx, yy); ctx.line_to(xx + s * 0.75 / n, 0) if False else None
    ctx.line_to(s * 0.75, 0)
    ctx.stroke()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    ctx.restore()
    if faced and alpha > 0.5:
        face(ctx, x, y + s * 0.02, s * 0.62, t, mood, look)

def bacterium(ctx, x, y, s, t, mood="happy", shades=False, flip=False, color=GREEN, tail=True):
    L, R = s * 1.1, s * 0.5
    ctx.save(); ctx.translate(x, y)
    if flip: ctx.scale(-1, 1)
    if tail:
        ctx.set_source_rgba(*color, 0.9); ctx.set_line_width(s * 0.08); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for k in (-1, 1):
            ctx.move_to(-L, k * R * 0.3)
            for i in range(1, 30):
                xx = -L - i * s * 0.05
                yy = k * R * 0.3 + math.sin(i * 0.5 - t * 14 + k) * s * 0.12 * (i / 30 + 0.3)
                ctx.line_to(xx, yy)
            ctx.stroke()
    ctx.new_path()
    ctx.arc(-L + R, 0, R, math.pi / 2, 3 * math.pi / 2)
    ctx.arc(L - R, 0, R, -math.pi / 2, math.pi / 2)
    ctx.close_path()
    ctx.set_source_rgb(*color); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(s * 0.06); ctx.stroke()
    ctx.restore()
    face(ctx, x + (s * 0.15 if not flip else -s * 0.15), y, s * 0.55, t, mood, (1 if not flip else -1, 0), shades=shades)

def big_cell(ctx, x, y, r, t, color=BLUE, mood="happy", faced=True, nucleus=True, look=(0, 0), seed=0, alpha=1, sx=1, sy=1):
    blob_path(ctx, x, y, r, t, seed, sx=sx, sy=sy)
    ctx.set_source_rgba(*color, 0.25 * alpha); ctx.fill_preserve()
    ctx.set_source_rgba(*color, alpha); ctx.set_line_width(12); ctx.stroke()
    if nucleus:
        nx, ny = x - r * 0.35, y - r * 0.3
        blob_path(ctx, nx, ny, r * 0.26, t * 1.3, seed + 3)
        ctx.set_source_rgba(*PURPLE, 0.85 * alpha); ctx.fill()
        circle(ctx, nx + r * 0.05, ny - r * 0.04, r * 0.08, (0.85, 0.7, 1), 0.8 * alpha)
    if faced:
        face(ctx, x + r * 0.05, y - r * 0.62, r * 0.42, t, mood, look)

def bolt(ctx, x, y, s, rot=0, alpha=1, color=YEL):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s / 100, s / 100)
    pts = [(10, -60), (-30, 8), (0, 8), (-12, 60), (34, -14), (4, -14), (22, -60)]
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.close_path()
    ctx.set_source_rgba(0.04, 0.03, 0.12, alpha); ctx.set_line_width(10); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgba(*color, alpha); ctx.fill()
    ctx.restore()

def house(ctx, x, y, s, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.move_to(-50, -5); ctx.line_to(0, -50); ctx.line_to(50, -5); ctx.close_path()
    ctx.set_source_rgba(1, 0.4, 0.4, alpha); ctx.fill()
    ctx.rectangle(-36, -8, 72, 56); ctx.set_source_rgba(1, 0.92, 0.75, alpha); ctx.fill()
    ctx.rectangle(-10, 14, 20, 34); ctx.set_source_rgba(0.55, 0.35, 0.2, alpha); ctx.fill()
    ctx.restore()

def apple(ctx, x, y, s, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    circle(ctx, -14, 6, 34, (0.95, 0.25, 0.3), alpha); circle(ctx, 14, 6, 34, (0.95, 0.25, 0.3), alpha)
    ctx.set_source_rgba(0.45, 0.3, 0.15, alpha); ctx.set_line_width(7); ctx.move_to(0, -24); ctx.line_to(4, -44); ctx.stroke()
    ctx.save(); ctx.translate(18, -38); ctx.rotate(-0.5); ctx.scale(1, 0.5); circle(ctx, 0, 0, 16, GREEN, alpha); ctx.restore()
    ctx.restore()

def dna(ctx, x, y, s, t, alpha=1, rot=0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    ctx.set_line_width(s * 0.12); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for ph, col in ((0, (0.4, 0.8, 1)), (math.pi, (1, 0.5, 0.8))):
        ctx.set_source_rgba(*col, alpha)
        for i in range(21):
            yy = -s + 2 * s * i / 20
            xx = math.sin(i / 20 * 2 * math.pi * 1.2 + ph + t * 3) * s * 0.35
            (ctx.move_to if i == 0 else ctx.line_to)(xx, yy)
        ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.6 * alpha); ctx.set_line_width(s * 0.06)
    for i in range(2, 20, 3):
        yy = -s + 2 * s * i / 20
        xx = math.sin(i / 20 * 2 * math.pi * 1.2 + t * 3) * s * 0.35
        ctx.move_to(xx, yy); ctx.line_to(-xx, yy); ctx.stroke()
    ctx.restore()

def heart(ctx, x, y, s, color=PINK, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.move_to(0, 35)
    ctx.curve_to(-60, -5, -45, -60, 0, -30)
    ctx.curve_to(45, -60, 60, -5, 0, 35)
    ctx.close_path()
    ctx.set_source_rgba(*color, alpha); ctx.fill()
    ctx.restore()

def tree(ctx, x, y, s, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.rectangle(-9, 0, 18, 50); ctx.set_source_rgba(0.55, 0.35, 0.2, alpha); ctx.fill()
    for dx, dy, r in ((0, -30, 34), (-26, -5, 26), (26, -5, 26)):
        circle(ctx, dx, dy, r, (0.2, 0.75, 0.4), alpha)
    ctx.restore()

def fish(ctx, x, y, s, t, alpha=1):
    ctx.save(); ctx.translate(x, y + math.sin(t * 4) * 6); ctx.scale(s / 100, s / 100)
    ctx.save(); ctx.scale(1, 0.6); ctx.arc(0, 0, 45, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(0.3, 0.7, 1, alpha); ctx.fill()
    ctx.move_to(-38, 0); ctx.line_to(-70, -26); ctx.line_to(-70, 26); ctx.close_path(); ctx.fill()
    circle(ctx, 20, -6, 7, WHITE, alpha); circle(ctx, 22, -6, 3.5, (0, 0, 0), alpha)
    ctx.restore()

def human(ctx, x, y, s, alpha=1, color=YEL):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    circle(ctx, 0, -45, 20, color, alpha)
    ctx.set_source_rgba(*color, alpha); ctx.set_line_width(14); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, -22); ctx.line_to(0, 22); ctx.stroke()
    ctx.move_to(-28, -12); ctx.line_to(0, -6); ctx.line_to(28, -12); ctx.stroke()
    ctx.move_to(-18, 55); ctx.line_to(0, 22); ctx.line_to(18, 55); ctx.stroke()
    ctx.restore()

def pill(ctx, x, y, w, h, color, alpha=1):
    r = h / 2
    ctx.new_path()
    ctx.arc(x - w / 2 + r, y, r, math.pi / 2, 3 * math.pi / 2)
    ctx.arc(x + w / 2 - r, y, r, -math.pi / 2, math.pi / 2)
    ctx.close_path(); ctx.set_source_rgba(*color, alpha); ctx.fill()

# ---------- background ----------
random.seed(7)
PARTS = [(random.random() * W, random.random() * H, random.uniform(6, 26), random.uniform(0.2, 0.7), random.random() * 6) for _ in range(40)]

def background(ctx, T):
    g = cairo.LinearGradient(0, 0, W, H)
    g.add_color_stop_rgb(0, 0.06, 0.05, 0.17)
    g.add_color_stop_rgb(0.55, 0.11, 0.07, 0.27)
    g.add_color_stop_rgb(1, 0.04, 0.12, 0.22)
    ctx.set_source(g); ctx.paint()
    # soft glows
    for (gx, gy, gr, col) in ((W * 0.2, H * 0.25, 600, PURPLE), (W * 0.85, H * 0.7, 700, TEAL)):
        rg = cairo.RadialGradient(gx + math.sin(T * 0.3) * 60, gy, 0, gx, gy, gr)
        rg.add_color_stop_rgba(0, *col, 0.18); rg.add_color_stop_rgba(1, *col, 0)
        ctx.set_source(rg); ctx.paint()
    for (px, py, r, sp, ph) in PARTS:
        yy = (py - T * sp * 40) % (H + 60) - 30
        xx = px + math.sin(T * 0.8 + ph) * 20
        circle(ctx, xx, yy, r * 0.5, (0.8, 0.85, 1), 0.08)

# ---------- captions ----------
def chunks(sid):
    out, cur = [], []
    for w in WT[sid]:
        cur.append(w)
        if len(cur) >= 4 or w[0][-1] in ".,?!" :
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out

CH = {k: chunks(k) for k in ORDER}

def captions(ctx, sid, t):
    for ch in CH[sid]:
        a, b = ch[0][1], ch[-1][2]
        if a - 0.05 <= t < b + 0.35:
            # layout words
            font(ctx, 66)
            words = [w[0] for w in ch]
            sp = ctx.text_extents("a a").x_advance - ctx.text_extents("aa").x_advance
            widths = [ctx.text_extents(w).x_advance for w in words]
            total = sum(widths) + sp * (len(words) - 1)
            k = min(1, 980 / total)
            sc = eback(prog(t, a - 0.05, 0.22)) * k
            x = W / 2 - total * sc / 2
            y = 1630
            for (w, wa, wb), wd in zip(ch, widths):
                active = wa <= t < max(wb, wa + 0.12) + 0.08
                col = YEL if active else WHITE
                ctx.save(); ctx.translate(x + wd * sc / 2, y)
                s2 = sc
                ctx.scale(s2, s2)
                ctx.move_to(-wd / 2, 22); ctx.text_path(w)
                ctx.set_source_rgb(0.04, 0.03, 0.12); ctx.set_line_width(12); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
                ctx.set_source_rgb(*col); ctx.fill()
                ctx.restore()
                x += (wd + sp) * sc
            return

# ---------- scenes ----------
CX, CY = W / 2, 980
CREAM = (0.97, 0.93, 0.85)
DARK = (0.04, 0.03, 0.12)

def rrect(ctx, x, y, w, h, r):
    ctx.new_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()

def blobby(ctx, x, y, r, t, color, mood="happy", look=(0, 0), seed=0, alpha=1, glow=0, sleepy=False):
    if glow > 0:
        rg = cairo.RadialGradient(x, y, r * 0.5, x, y, r * 2)
        rg.add_color_stop_rgba(0, *YEL, 0.35 * glow); rg.add_color_stop_rgba(1, *YEL, 0)
        ctx.set_source(rg); ctx.arc(x, y, r * 2, 0, 2 * math.pi); ctx.fill()
    blob_path(ctx, x, y, r, t, seed, amp=0.05)
    ctx.set_source_rgba(*color, 0.92 * alpha); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.35 * alpha); ctx.set_line_width(8); ctx.stroke()
    if sleepy:
        s = r * 0.75
        ctx.set_source_rgb(*DARK); ctx.set_line_width(0.06 * s); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for sg in (-1, 1):
            ctx.arc(x + sg * 0.32 * s, y - 0.08 * s, 0.13 * s, 0.1 * math.pi, 0.9 * math.pi); ctx.stroke()
        ctx.arc(x, y + 0.2 * s, 0.1 * s, 0, 2 * math.pi); ctx.stroke()
    else:
        face(ctx, x, y, r * 0.75, t, mood, look, blink_seed=seed)

def badge(ctx, t, num, title, sub=None, start=0.1, color=YEL):
    # number coin + title
    sc = eback(prog(t, start, 0.35))
    if sc > 0:
        ctx.save(); ctx.translate(CX, 300); ctx.scale(sc, sc)
        circle(ctx, 0, 0, 62, color); circle(ctx, 0, 0, 50, DARK, 0.25)
        ctx.restore()
        text(ctx, str(num), CX, 300, 70, DARK, scale=sc, stroke=0)
    pop_text(ctx, title, CX, 430, 92, t, start + 0.25, WHITE)
    if sub:
        pop_text(ctx, sub, CX, 525, 52, t, start + 0.6, color, stroke=8)

def cookie(ctx, x, y, r, col=(0.85, 0.6, 0.32), bite=True, alpha=1):
    ctx.push_group()
    circle(ctx, x, y, r, col)
    circle(ctx, x, y, r * 0.86, (0.92, 0.7, 0.4))
    random.seed(int(x) + int(y))
    for i in range(6):
        a = random.uniform(0, 2 * math.pi); d = random.uniform(0, r * 0.6)
        circle(ctx, x + math.cos(a) * d, y + math.sin(a) * d, r * 0.1, (0.35, 0.2, 0.12))
    if bite:
        ctx.set_operator(cairo.OPERATOR_CLEAR)
        for dx, dy in ((0.8, -0.55), (0.98, -0.1), (0.55, -0.85)):
            circle(ctx, x + dx * r, y + dy * r, r * 0.28, (0, 0, 0))
        ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)


def tag(ctx, x, y, label, p, rot=0, color=YEL, size=50):
    if p <= 0: return
    font(ctx, size); w = ctx.text_extents(label).x_advance + 60
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(eback(p), eback(p))
    rrect(ctx, -w / 2, -size * 0.9, w, size * 1.8, 14); ctx.set_source_rgb(*color); ctx.fill()
    ctx.restore()
    text(ctx, label, x, y, size, DARK, scale=eback(p), rot=rot, stroke=0)

def cross(ctx, x, y, w, p, color=(1, 0.35, 0.4)):
    if p <= 0: return
    ctx.set_source_rgba(*color, 1); ctx.set_line_width(16); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x - w / 2, y); ctx.line_to(x - w / 2 + w * p, y); ctx.stroke()

def check(ctx, x, y, s, p, color=GREEN):
    if p <= 0: return
    ctx.set_source_rgb(*color); ctx.set_line_width(s * 0.22); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ax, ay, bx, by, cx2, cy2 = x - s * 0.5, y, x - s * 0.1, y + s * 0.4, x + s * 0.6, y - s * 0.5
    if p < 0.4:
        q = p / 0.4; ctx.move_to(ax, ay); ctx.line_to(lerp(ax, bx, q), lerp(ay, by, q))
    else:
        q = (p - 0.4) / 0.6; ctx.move_to(ax, ay); ctx.line_to(bx, by); ctx.line_to(lerp(bx, cx2, q), lerp(by, cy2, q))
    ctx.stroke()

def sparkle(ctx, x, y, s, color=YEL, alpha=1):
    if s <= 0.5: return
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.move_to(0, -50); ctx.curve_to(6, -6, 6, -6, 50, 0); ctx.curve_to(6, 6, 6, 6, 0, 50)
    ctx.curve_to(-6, 6, -6, 6, -50, 0); ctx.curve_to(-6, -6, -6, -6, 0, -50); ctx.close_path()
    ctx.set_source_rgba(*color, alpha); ctx.fill(); ctx.restore()

# ---- shared bits for "What's your sun?" ----
SUN = (1.0, 0.78, 0.25)
SUN2 = (1.0, 0.55, 0.25)
PEACH = (1.0, 0.72, 0.55)
FEATHER = (0.98, 0.96, 0.9)
SKYBLUE = (0.55, 0.8, 1.0)
LILAC = (0.8, 0.6, 1.0)

def sun(ctx, x, y, r, t, alpha=1, faced=True, mood="happy", glow=1.0):
    if r <= 1 or alpha <= 0: return
    rg = cairo.RadialGradient(x, y, r * 0.6, x, y, r * 2.6)
    rg.add_color_stop_rgba(0, *SUN, 0.45 * alpha * glow); rg.add_color_stop_rgba(1, *SUN, 0)
    ctx.set_source(rg); ctx.arc(x, y, r * 2.6, 0, 2 * math.pi); ctx.fill()
    ctx.save(); ctx.translate(x, y); ctx.rotate(t * 0.6)
    for i in range(12):
        ctx.save(); ctx.rotate(i * math.pi / 6)
        L = r * (1.35 + 0.12 * math.sin(t * 4 + i))
        ctx.move_to(r * 1.08, -r * 0.12); ctx.line_to(L, 0); ctx.line_to(r * 1.08, r * 0.12); ctx.close_path()
        ctx.set_source_rgba(*SUN, alpha); ctx.fill(); ctx.restore()
    ctx.restore()
    g = cairo.RadialGradient(x - r * 0.3, y - r * 0.3, r * 0.1, x, y, r)
    g.add_color_stop_rgba(0, 1, 0.92, 0.5, alpha); g.add_color_stop_rgba(1, *SUN2, alpha)
    ctx.set_source(g); blob_path(ctx, x, y, r, t, 3, amp=0.025); ctx.fill()
    if faced:
        ctx.push_group(); face(ctx, x, y, r * 0.7, t, mood, (0, 0.2), blink_seed=1.3); ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

def wing(ctx, x, y, s, side, flap, alpha=1, melt=0):
    ctx.save(); ctx.translate(x, y); ctx.scale(side, 1); ctx.rotate(-0.35 - 0.45 * flap)
    for i in range(5):
        L = s * (1.25 - i * 0.15) * (1 - 0.5 * melt * (i % 2))
        ctx.save(); ctx.rotate(i * 0.2)
        ctx.save(); ctx.translate(L / 2, 0); ctx.scale(L / 2, s * 0.16); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
        col = FEATHER if i % 2 == 0 else (1.0, 0.88, 0.6)
        ctx.set_source_rgba(*col, alpha); ctx.fill_preserve()
        ctx.set_source_rgba(0.04, 0.03, 0.12, 0.25 * alpha); ctx.set_line_width(3); ctx.stroke()
        ctx.restore()
    ctx.restore()

def icarus(ctx, x, y, s, t, mood="happy", look=(0, 0), flapspeed=8, alpha=1, melt=0, rot=0):
    if s <= 1 or alpha <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    flap = 0.5 + 0.5 * math.sin(t * flapspeed)
    for side in (-1, 1):
        wing(ctx, side * s * 0.55, -s * 0.1, s * 1.1, side, flap, alpha, melt)
    blobby(ctx, 0, 0, s, t, PEACH, mood, look, seed=2, alpha=alpha)
    # little curl of hair
    ctx.set_source_rgba(0.45, 0.28, 0.2, alpha)
    for i in range(3):
        ctx.arc(-s * 0.3 + i * s * 0.3, -s * 0.9, s * 0.2, 0, 2 * math.pi); ctx.fill()
    ctx.restore()

def feather(ctx, x, y, s, rot, alpha=1):
    if s <= 1 or alpha <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    ctx.save(); ctx.scale(s / 2, s * 0.17); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(*FEATHER, alpha); ctx.fill()
    ctx.set_source_rgba(0.75, 0.65, 0.5, alpha); ctx.set_line_width(3); ctx.move_to(-s * 0.55, 0); ctx.line_to(s * 0.45, 0); ctx.stroke()
    ctx.restore()

def cloud(ctx, x, y, s, alpha=1):
    if s <= 1 or alpha <= 0: return
    ctx.push_group()
    for dx, dy, r in ((-0.45, 0.1, 0.35), (0, -0.1, 0.48), (0.45, 0.1, 0.36), (0.2, 0.18, 0.3), (-0.2, 0.2, 0.3)):
        circle(ctx, x + dx * s, y + dy * s, r * s, (0.92, 0.94, 1.0))
    ctx.pop_group_to_source(); ctx.paint_with_alpha(0.85 * alpha)

def speech(ctx, x, y, label, p, size=46, color=WHITE, tail=(-1, 1)):
    if p <= 0: return
    font(ctx, size); w = ctx.text_extents(label).x_advance + 70; h = size * 2
    sc = eback(p)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    rrect(ctx, -w / 2, -h / 2, w, h, 30); ctx.set_source_rgb(*color); ctx.fill()
    ctx.move_to(tail[0] * w * 0.2 - 20, h / 2 - 2); ctx.line_to(tail[0] * w * 0.3, h / 2 + 45); ctx.line_to(tail[0] * w * 0.2 + 20, h / 2 - 2); ctx.close_path(); ctx.fill()
    ctx.restore()
    text(ctx, label, x, y, size, DARK, scale=sc, stroke=0)

def sea(ctx, y, t, alpha=1):
    if alpha <= 0: return
    ctx.new_path(); ctx.move_to(-20, H)
    for i in range(41):
        xx = -20 + (W + 40) * i / 40
        ctx.line_to(xx, y + 14 * math.sin(xx * 0.02 - t * 2.5))
    ctx.line_to(W + 20, H); ctx.close_path()
    g = cairo.LinearGradient(0, y, 0, y + 400)
    g.add_color_stop_rgba(0, 0.3, 0.6, 0.95, alpha); g.add_color_stop_rgba(1, 0.12, 0.3, 0.65, alpha)
    ctx.set_source(g); ctx.fill()

def sand(ctx, x0, x1, y, alpha=1):
    if alpha <= 0: return
    ctx.new_path(); ctx.move_to(x0, H); ctx.line_to(x0, y + 20); ctx.curve_to(x0 + (x1 - x0) * 0.3, y - 30, x0 + (x1 - x0) * 0.7, y - 30, x1, y + 40); ctx.line_to(x1, H); ctx.close_path()
    ctx.set_source_rgba(0.95, 0.8, 0.55, alpha); ctx.fill()

def bakery(ctx, x, y, s, p, t):
    if p <= 0: return
    ctx.save(); ctx.translate(x, y + (1 - eback(p)) * 120); ctx.scale(s / 100, s / 100)
    rrect(ctx, -150, -150, 300, 230, 16); ctx.set_source_rgb(0.98, 0.88, 0.75); ctx.fill()
    for i in range(6):  # striped awning
        ctx.move_to(-170 + i * 57, -150); ctx.line_to(-170 + (i + 1) * 57, -150); ctx.line_to(-170 + (i + 1) * 57, -105)
        ctx.arc(-170 + (i + 0.5) * 57, -105, 28.5, 0, math.pi); ctx.close_path()
        ctx.set_source_rgb(*(PINK if i % 2 == 0 else WHITE)); ctx.fill()
    rrect(ctx, -170, -200, 340, 55, 14); ctx.set_source_rgb(*PINK); ctx.fill()
    rrect(ctx, -40, -20, 80, 100, 10); ctx.set_source_rgb(0.55, 0.35, 0.25); ctx.fill()
    rrect(ctx, -130, -60, 70, 60, 8); ctx.set_source_rgb(*SKYBLUE); ctx.fill()
    rrect(ctx, 60, -60, 70, 60, 8); ctx.set_source_rgb(*SKYBLUE); ctx.fill()
    ctx.restore()
    text(ctx, "BAKERY", x, y - 1.72 * s, 0.36 * s, WHITE, scale=eback(p), stroke=0)

def bread(ctx, x, y, s, t, mood="happy", alpha=1):
    if s <= 1: return
    ctx.save(); ctx.translate(x, y + math.sin(t * 5) * 6)
    ctx.save(); ctx.scale(1, 0.72); ctx.arc(0, 0, s, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(0.88, 0.6, 0.3, alpha); ctx.fill()
    ctx.set_source_rgba(1, 0.85, 0.6, alpha); ctx.set_line_width(s * 0.08); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in (-1, 0, 1):
        ctx.move_to(i * s * 0.4 - s * 0.12, -s * 0.55); ctx.line_to(i * s * 0.4 + s * 0.12, -s * 0.35); ctx.stroke()
    face(ctx, 0, s * 0.05, s * 0.55, t, mood, (0, 0.2), blink_seed=x * 0.01)
    ctx.restore()

def briefcase(ctx, x, y, s, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    rrect(ctx, -25, -70, 50, 30, 10); ctx.set_source_rgba(0.35, 0.3, 0.4, alpha); ctx.set_line_width(10); ctx.stroke()
    rrect(ctx, -70, -50, 140, 100, 14); ctx.set_source_rgba(0.55, 0.5, 0.62, alpha); ctx.fill()
    ctx.rectangle(-70, -10, 140, 8); ctx.set_source_rgba(0.35, 0.3, 0.4, alpha); ctx.fill()
    ctx.restore()

def arrow_up(ctx, x, y, h, p, color=YEL):
    if p <= 0: return
    ctx.save(); ctx.translate(x, y)
    ctx.set_source_rgb(*color); ctx.set_line_width(18); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, 0); ctx.line_to(0, -h * p); ctx.stroke()
    ctx.move_to(-40, -h * p + 40); ctx.line_to(0, -h * p - 6); ctx.line_to(40, -h * p + 40); ctx.stroke()
    ctx.restore()

# ---- hook ----
def s_hook(ctx, t, D):
    sid = "hook"
    fo, lo = kw(sid, "fool"), kw(sid, "love")
    pop_text(ctx, "ICARUS", CX, 320, 130, t, 0.05, SUN)
    sun(ctx, 840, 640, 110 * eback(prog(t, 0.2, 0.5)), t)
    for i in range(3):
        cloud(ctx, 160 + i * 380 + math.sin(t + i) * 20, 1350 + (i % 2) * 70, 150 * eback(prog(t, 0.1 + i * 0.1, 0.4)))
    s = 120 * eback(prog(t, 0.15, 0.4))
    icarus(ctx, CX, 1000 + 25 * math.sin(t * 3), s, t, "wow" if t > lo else "happy", look=(0.6, -0.6))
    tag(ctx, 250, 1160, "FOOL?", prog(t, fo - 0.1, 0.3), -0.15, ORANGE, 62)
    tag(ctx, 820, 1160, "IN LOVE?", prog(t, lo - 0.15, 0.3), 0.12, PINK, 62)
    if t > lo:
        for i in range(4):
            q = prog(t, lo + i * 0.15, 0.9)
            heart(ctx, CX + (i - 1.5) * 120, 860 - q * 220, 70 * eback(prog(t, lo + i * 0.15, 0.3)), PINK, 1 - q * 0.6)

# ---- myth ----
def s_myth(ctx, t, D):
    sid = "myth"
    wi, wa, wr, su, hi = kw(sid, "wings"), kw(sid, "wax"), kw(sid, "warned"), kw(sid, "sun"), kw(sid, "higher")
    pop_text(ctx, "WINGS OF WAX", CX, 320, 100, t, wi - 0.2, WHITE)
    sun(ctx, 820, 560, 100 * eback(prog(t, su - 0.2, 0.4)), t, mood="happy")
    # dad on a cliff
    dx = 240
    ctx.new_path(); ctx.move_to(-20, H); ctx.line_to(-20, 1230); ctx.line_to(420, 1230); ctx.curve_to(460, 1300, 440, 1400, 470, H); ctx.close_path()
    ctx.set_source_rgba(0.45, 0.4, 0.6, prog(t, 0.05, 0.3)); ctx.fill()
    blobby(ctx, dx, 1130, 95 * eback(prog(t, 0.1, 0.4)), t, LILAC, "sad" if t > wr else "happy", look=(0.7, -0.6), seed=5)
    # dad's beard
    if t > 0.2:
        ctx.save(); ctx.translate(dx, 1205); ctx.scale(1, 0.6); ctx.arc(0, 0, 55, 0, math.pi); ctx.restore()
        ctx.set_source_rgba(0.9, 0.9, 0.95, prog(t, 0.2, 0.3)); ctx.fill()
    speech(ctx, 330, 940, "NOT TOO HIGH!", prog(t, wr - 0.1, 0.3), 44, WHITE, tail=(-1, 1))
    # icarus rises
    rise = eio(prog(t, hi - 0.4, 1.0))
    ix, iy = lerp(700, 760, rise), lerp(1180, 820, rise)
    icarus(ctx, ix, iy + 15 * math.sin(t * 3), 100 * eback(prog(t, wi - 0.1, 0.4)), t, "happy", look=(0.5, -0.8), flapspeed=8 + 6 * rise)
    if t > wa - 0.1:
        tag(ctx, ix - 210, iy + 140, "WAX", prog(t, wa - 0.1, 0.3), 0.15, SUN, 46)
    arrow_up(ctx, 950, 1250, 300, eo(prog(t, hi - 0.2, 0.5)), PINK)
    pop_text(ctx, "HIGHER!", 870, 1350, 70, t, hi - 0.1, PINK)

# ---- shore ----
def s_shore(ctx, t, D):
    sid = "shore"
    sh, wa, li, lo = kw(sid, "shore"), kw(sid, "warning"), kw(sid, "limits"), kw(sid, "low")
    sun(ctx, 760, 330, 80, t, faced=False)
    icarus(ctx, 640, 420, 38, t, "happy", look=(0.5, -0.5), flapspeed=10)
    sea(ctx, 1220, t, prog(t, 0.05, 0.3))
    sand(ctx, -20, 700, 1180, prog(t, 0.05, 0.3))
    cols = [TEAL, ORANGE, BLUE, PINK]
    for i in range(4):
        x = 110 + i * 140
        blobby(ctx, x, 1150 - abs(math.sin(t * 4 + i)) * 12, 55 * eback(prog(t, sh - 0.2 + i * 0.1, 0.35)), t, cols[i], "wow", look=(0.5, -1), seed=i)
    pop_text(ctx, "FROM THE SHORE...", CX, 600, 76, t, sh - 0.2, SKYBLUE)
    tag(ctx, CX, 760, "WARNING!", prog(t, wa - 0.1, 0.3), -0.05, (1, 0.35, 0.4), 64)
    tag(ctx, 330, 900, "KNOW YOUR LIMITS", prog(t, li - 0.25, 0.3), 0.06, YEL, 46)
    tag(ctx, 800, 1010, "STAY LOW", prog(t, lo - 0.2, 0.3), -0.08, TEAL, 52)

# ---- inside ----
def s_inside(ctx, t, D):
    sid = "inside"
    up, cl, fa, me = kw(sid, "there"), kw(sid, "close"), kw(sid, "fall"), kw(sid, "meant")
    sun(ctx, CX, 700, 150 + 60 * eo(prog(t, cl - 0.3, 0.6)), t, mood="happy", glow=1.3)
    for i in range(6):
        a = i * math.pi / 3 + t * 0.5
        sparkle(ctx, CX + math.cos(a) * 360, 700 + math.sin(a) * 330, 60 * eback(prog(t, cl - 0.2 + i * 0.08, 0.3)), WHITE, 0.9)
    pop_text(ctx, "UP CLOSE", CX, 310, 110, t, up - 0.1, SUN)
    fall = eio(prog(t, fa - 0.1, 1.0))
    ix, iy = CX + 200 * fall, lerp(1080, 1250, fall)
    icarus(ctx, ix, iy + 12 * math.sin(t * 3), 105 * eback(prog(t, 0.1, 0.4)), t, "wow" if t < me else "happy",
           look=(0, -1), flapspeed=8 * (1 - fall) + 2, melt=fall, rot=0.4 * fall)
    for i in range(6):
        q = prog(t, fa + i * 0.12, 1.6)
        if q > 0:
            feather(ctx, ix - 250 + i * 100 + 40 * math.sin(t * 3 + i), iy - 100 + q * 420, 70, math.sin(t * 4 + i) * 0.8, 1 - q * 0.7)
    if t > me - 0.2:
        pill(ctx, CX, 1475, 700, 130, DARK, 0.8 * prog(t, me - 0.2, 0.2))
        pop_text(ctx, "HE MEANT IT", CX, 1475, 80, t, me - 0.2, PINK, stroke=0)
        heart(ctx, CX + 330, 1455, 90 * eback(prog(t, me, 0.3)), PINK)

# ---- you ----
def s_you(ctx, t, D):
    sid = "you"
    su, sa, ba, ca, re2 = kw(sid, "sun"), kw(sid, "safe"), kw(sid, "bakery"), kw(sid, "care"), kw(sid, "reach", 1)
    pop_text(ctx, "WE ALL HAVE", CX, 300, 76, t, 0.05, WHITE)
    pop_text(ctx, "A SUN", CX, 410, 120, t, su - 0.15, SUN)
    rise = eio(prog(t, ba - 0.2, 1.2))
    sun(ctx, 700, lerp(980, 700, rise), 90 * eback(prog(t, ba - 0.3, 0.4)), t)
    # safe job: briefcase, crossed out, slides away
    out = eio(prog(t, ba - 0.5, 0.6))
    bp = prog(t, sa - 0.2, 0.3)
    if bp > 0 and out < 1:
        bx = lerp(300, -200, out)
        briefcase(ctx, bx, 900, 170 * eback(bp), 1 - out)
        tag(ctx, bx, 1040, "SAFE JOB", bp * (1 - out), -0.06, LILAC, 44)
    bakery(ctx, 420, 1300, 170, prog(t, ba - 0.2, 0.4), t)
    for i in range(3):
        bread(ctx, 720 + i * 120, 1330, 55 * eback(prog(t, ba + 0.1 + i * 0.12, 0.35)), t, "happy")
    tag(ctx, 280, 1490 - 20, "WITH CARE", prog(t, ca - 0.2, 0.3), -0.08, TEAL, 46)
    tag(ctx, 800, 1490 - 20, "BUT REACH!", prog(t, re2 - 0.2, 0.3), 0.08, PINK, 50)
    if t > re2 - 0.1:
        arrow_up(ctx, 960, 1240, 260, eo(prog(t, re2 - 0.1, 0.4)), YEL)

# ---- end ----
def s_end(ctx, t, D):
    sid = "end"
    su, fo = kw(sid, "sun"), kw(sid, "follow")
    pop_text(ctx, "WHAT'S YOUR", CX, 320, 90, t, 0.05, WHITE)
    pop_text(ctx, "SUN?", CX, 450, 150, t, su - 0.15, SUN)
    sun(ctx, CX, 850, 140 * eback(prog(t, 0.1, 0.4)), t, mood="happy", glow=1.2)
    icarus(ctx, 270, 1130 + 20 * math.sin(t * 3), 85 * eback(prog(t, 0.2, 0.4)), t, "happy", look=(0.8, -0.6))
    bread(ctx, 820, 1150, 60 * eback(prog(t, 0.35, 0.4)), t)
    heart(ctx, 560, 1180 + 10 * math.sin(t * 4), 70 * eback(prog(t, 0.5, 0.4)), PINK)
    for i in range(4):
        sparkle(ctx, 180 + i * 240, 620 + (i % 2) * 60, 50 * eback(prog(t, 0.3 + i * 0.1, 0.3)) * (0.8 + 0.2 * math.sin(t * 6 + i)), YEL)
    if t >= fo - 0.1:
        pul = 1 + 0.05 * math.sin(t * 8)
        ctx.save(); ctx.translate(CX, 1420); ctx.scale(pul, pul); ctx.translate(-CX, -1420)
        pill(ctx, CX, 1420, 880, 130, (1, 0.25, 0.35), eback(prog(t, fo - 0.1, 0.3)))
        pop_text(ctx, "FOLLOW @thought.snackss", CX, 1420, 52, t, fo - 0.1, WHITE, stroke=0)
        ctx.restore()

SCENES = {"hook": s_hook, "myth": s_myth, "shore": s_shore, "inside": s_inside, "you": s_you, "end": s_end}
def credit(ctx, alpha=0.75):
    return

LOGO = cairo.ImageSurface.create_from_png(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../branding/logo.png"))
def watermark(ctx):
    d = 92; x, y = 90, 105
    ctx.save(); ctx.arc(x + d / 2, y + d / 2, d / 2, 0, 2 * math.pi); ctx.clip()
    ctx.translate(x, y); ctx.scale(d / 1080, d / 1080); ctx.set_source_surface(LOGO, 0, 0); ctx.paint(); ctx.restore()
    ctx.arc(x + d / 2, y + d / 2, d / 2, 0, 2 * math.pi); ctx.set_source_rgba(0.99, 0.8, 0.42, 0.9); ctx.set_line_width(4); ctx.stroke()
    font(ctx, 36); ctx.move_to(x + d + 20, y + d / 2 + 13); ctx.text_path("@thought.snackss")
    ctx.set_source_rgba(0.04, 0.03, 0.12, 0.8); ctx.set_line_width(6); ctx.stroke_preserve(); ctx.set_source_rgb(0.97, 0.93, 0.85); ctx.fill()

def draw(ctx, sid, t):
    T = SCENE_START[sid] + t
    D = SCENE_LEN[sid]
    background(ctx, T)
    ctx.save()
    # scene entry: quick zoom-settle
    e = prog(t, 0, 0.3)
    sc = lerp(1.06, 1, eo(e))
    ctx.translate(CX, CY); ctx.scale(sc, sc); ctx.translate(-CX, -CY)
    ctx.push_group()
    SCENES[sid](ctx, t, D)
    ctx.pop_group_to_source()
    a = eo(e)
    if sid != "end" and t > D - 0.2:
        a *= 1 - prog(t, D - 0.2, 0.2) * 0.0
    ctx.paint_with_alpha(a)
    ctx.restore()
    captions(ctx, sid, t)
    if sid in ("hook", "end"):
        credit(ctx, 0.75 if sid == "end" else 0.6 * (1 - prog(t, 3.5, 0.5)))
    watermark(ctx)
    # progress bar
    total = sum(SCENE_LEN.values())
    pill(ctx, W / 2, 60, 900, 10, WHITE, 0.15)
    w = 900 * T / total
    ctx.rectangle(W / 2 - 450, 55, w, 10); ctx.set_source_rgba(*YEL, 0.9); ctx.fill()

def render_scene(sid, out=None, still=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    if still is not None:
        ctx = cairo.Context(surf); draw(ctx, sid, still); surf.write_to_png(out); return
    n = int(round(SCENE_LEN[sid] * FPS))
    tmp = f"scenes/{sid}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(n):
        ctx = cairo.Context(surf)
        ctx.set_operator(cairo.OPERATOR_SOURCE); ctx.set_source_rgb(0, 0, 0); ctx.paint(); ctx.set_operator(cairo.OPERATOR_OVER)
        draw(ctx, sid, i / FPS)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, f"scenes/{sid}.mp4")
        print("done", sid, n)

if __name__ == "__main__":
    os.makedirs("scenes", exist_ok=True)
    if sys.argv[1] == "still":
        sid, t = sys.argv[2], float(sys.argv[3])
        render_scene(sid, out=f"still_{sid}_{t}.png", still=t)
    else:
        for sid in sys.argv[2:]:
            render_scene(sid)
