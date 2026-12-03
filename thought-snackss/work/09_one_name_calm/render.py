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

# ---- shared bits for "One name, one breath" ----
SAFFRON = (1.0, 0.62, 0.2)
FLAME = (1.0, 0.8, 0.3)
LOTUS = (1.0, 0.62, 0.75)
VBLUE = (0.35, 0.55, 1.0)
LILAC = (0.8, 0.6, 1.0)
SKYBLUE = (0.55, 0.8, 1.0)
GREY = (0.55, 0.55, 0.68)

def diya(ctx, x, y, s, t, alpha=1, faced=True, mood="happy"):
    """little clay oil lamp with a flickering flame"""
    if s <= 1 or alpha <= 0: return
    ctx.push_group()
    # glow
    fl = 1 + 0.08 * math.sin(t * 13) + 0.05 * math.sin(t * 7.3)
    rg = cairo.RadialGradient(x, y - s * 0.9, s * 0.1, x, y - s * 0.9, s * 2.2 * fl)
    rg.add_color_stop_rgba(0, *FLAME, 0.5); rg.add_color_stop_rgba(1, *FLAME, 0)
    ctx.set_source(rg); ctx.arc(x, y - s * 0.9, s * 2.2 * fl, 0, 2 * math.pi); ctx.fill()
    # flame
    ctx.save(); ctx.translate(x + math.sin(t * 9) * s * 0.04, y - s * 0.55); ctx.scale(fl, fl)
    ctx.move_to(0, -s * 0.85)
    ctx.curve_to(s * 0.32, -s * 0.4, s * 0.3, 0, 0, 0)
    ctx.curve_to(-s * 0.3, 0, -s * 0.32, -s * 0.4, 0, -s * 0.85)
    ctx.set_source_rgb(*SAFFRON); ctx.fill()
    ctx.move_to(0, -s * 0.55)
    ctx.curve_to(s * 0.16, -s * 0.3, s * 0.15, -s * 0.05, 0, -s * 0.05)
    ctx.curve_to(-s * 0.15, -s * 0.05, -s * 0.16, -s * 0.3, 0, -s * 0.55)
    ctx.set_source_rgb(1, 0.95, 0.6); ctx.fill()
    ctx.restore()
    # bowl
    ctx.new_path()
    ctx.move_to(x - s, y - s * 0.4)
    ctx.curve_to(x - s * 0.9, y + s * 0.5, x + s * 0.6, y + s * 0.55, x + s * 1.0, y - s * 0.4)
    ctx.line_to(x + s * 1.35, y - s * 0.62)  # spout
    ctx.line_to(x + s * 0.7, y - s * 0.52)
    ctx.close_path()
    ctx.set_source_rgb(0.85, 0.42, 0.25); ctx.fill()
    ctx.save(); ctx.translate(x, y - s * 0.45); ctx.scale(1, 0.22); ctx.arc(0, 0, s * 0.98, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(0.65, 0.3, 0.18); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    if faced:
        ctx.push_group(); face(ctx, x - s * 0.02, y - s * 0.02, s * 0.42, t, mood, (0, 0), blink_seed=0.7)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

def lotus(ctx, x, y, s, t, alpha=1, open_=1.0):
    if s <= 1 or alpha <= 0: return
    ctx.push_group()
    for layer, (n, L, col) in enumerate(((7, 1.0, (0.95, 0.5, 0.68)), (5, 0.8, LOTUS), (3, 0.6, (1.0, 0.82, 0.88)))):
        spread = 1.25 * open_ * (1 - layer * 0.2)
        for i in range(n):
            a = -math.pi / 2 + (i - (n - 1) / 2) * spread / max(1, n - 1) * 1.6
            ctx.save(); ctx.translate(x, y); ctx.rotate(a + math.pi / 2)
            ctx.move_to(0, 0)
            ctx.curve_to(s * 0.32 * L, -s * 0.35 * L, s * 0.2 * L, -s * 0.85 * L, 0, -s * L)
            ctx.curve_to(-s * 0.2 * L, -s * 0.85 * L, -s * 0.32 * L, -s * 0.35 * L, 0, 0)
            ctx.set_source_rgb(*col); ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 0.4); ctx.set_line_width(3); ctx.stroke()
            ctx.restore()
    # leaf pad
    ctx.save(); ctx.translate(x, y + s * 0.08); ctx.scale(1, 0.25); ctx.arc(0, 0, s * 1.1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(0.25, 0.7, 0.45); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

def sound_wave(ctx, x0, x1, y, amp, freq, t, color, alpha=1, width=10):
    if alpha <= 0: return
    ctx.set_source_rgba(*color, alpha); ctx.set_line_width(width); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.new_path()
    for i in range(121):
        xx = x0 + (x1 - x0) * i / 120
        env = math.sin(math.pi * i / 120)
        yy = y + amp * env * math.sin(i / 120 * freq * 2 * math.pi - t * 4)
        (ctx.move_to if i == 0 else ctx.line_to)(xx, yy)
    ctx.stroke()

def note_glyph(ctx, x, y, s, color=WHITE, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.save(); ctx.translate(-10, 30); ctx.rotate(-0.4); ctx.scale(1, 0.7); ctx.arc(0, 0, 22, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(*color, alpha); ctx.fill()
    ctx.rectangle(8, -45, 8, 78); ctx.fill()
    ctx.move_to(16, -45); ctx.curve_to(40, -35, 45, -15, 30, 0); ctx.set_line_width(8); ctx.stroke()
    ctx.restore()

def car(ctx, x, y, s, color, t, mood="happy", alpha=1, look=(1, 0)):
    if s <= 1: return
    ctx.save(); ctx.translate(x, y + math.sin(t * 10 + x) * 2); ctx.scale(s / 100, s / 100)
    rrect(ctx, -100, -40, 200, 70, 24); ctx.set_source_rgba(*color, alpha); ctx.fill()
    rrect(ctx, -55, -85, 110, 55, 22); ctx.fill()
    rrect(ctx, -42, -75, 84, 38, 12); ctx.set_source_rgba(0.75, 0.9, 1, alpha); ctx.fill()
    for wx in (-58, 58):
        circle(ctx, wx, 32, 24, (0.12, 0.1, 0.2), alpha); circle(ctx, wx, 32, 10, (0.7, 0.7, 0.8), alpha)
    ctx.restore()
    face(ctx, x, y - s * 0.03, s * 0.42, t, mood, look, blink_seed=x * 0.01)

def raincloud(ctx, x, y, s, t, alpha=1, mood="sad"):
    if s <= 1 or alpha <= 0: return
    ctx.push_group()
    for dx, dy, r in ((-0.45, 0.1, 0.35), (0, -0.1, 0.48), (0.45, 0.1, 0.36), (0.2, 0.18, 0.3), (-0.2, 0.2, 0.3)):
        circle(ctx, x + dx * s, y + dy * s, r * s, GREY)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    face(ctx, x, y + s * 0.05, s * 0.35, t, mood, (0, 0.5), blink_seed=x * 0.02)

def drops(ctx, x, y, w, t, alpha=1, speed=1.0, n=6):
    ctx.set_source_rgba(*SKYBLUE, alpha); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        ph = ((t * 1.6 * speed) + i * 0.37) % 1
        xx = x - w / 2 + w * (i + 0.5) / n - ph * 25
        yy = y + ph * 230
        ctx.move_to(xx, yy); ctx.line_to(xx - 10, yy + 34); ctx.stroke()

def breath_ring(ctx, x, y, r, phase, alpha=1, color=TEAL):
    """phase 0..1 = how full the breath is"""
    if alpha <= 0: return
    rr = r * (0.6 + 0.4 * phase)
    rg = cairo.RadialGradient(x, y, rr * 0.2, x, y, rr * 1.3)
    rg.add_color_stop_rgba(0, *color, 0.25 * alpha); rg.add_color_stop_rgba(1, *color, 0)
    ctx.set_source(rg); ctx.arc(x, y, rr * 1.3, 0, 2 * math.pi); ctx.fill()
    ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.set_source_rgba(*color, 0.9 * alpha); ctx.set_line_width(10); ctx.stroke()

# ---- hook ----
def s_hook(ctx, t, D):
    sid = "hook"
    no, wo, qu = kw(sid, "noise"), kw(sid, "word"), kw(sid, "quiet")
    calm = eio(prog(t, qu - 0.1, 0.7))
    # noisy bubbles swirling around a stressed head
    labels = [("PING!", PINK), ("BZZ", ORANGE), ("TO-DO", YEL), ("!!", (1, 0.35, 0.4)), ("WHAT IF?", LILAC), ("HURRY", TEAL), ("ugh", SKYBLUE)]
    for i, (lab, col) in enumerate(labels):
        st = 0.05 + i * 0.13
        p = prog(t, st, 0.3)
        if p <= 0: continue
        a = i * 2 * math.pi / len(labels) + t * 1.4 * (1 - calm)
        R = lerp(340, 120, calm) + 30 * math.sin(t * 6 + i) * (1 - calm)
        x, y = CX + math.cos(a) * R, 950 + math.sin(a) * R * 1.05
        tag(ctx, x, y, lab, p * (1 - calm), 0.2 * math.sin(t * 9 + i) * (1 - calm), col, 44)
    mood = "sad" if calm < 0.5 else "happy"
    shake = 8 * math.sin(t * 40) * (1 - calm) * prog(t, 0.2, 0.2)
    blobby(ctx, CX + shake, 950, 130 * eback(prog(t, 0.05, 0.4)), t, LILAC, mood if t < qu else "happy", seed=1, sleepy=calm > 0.8, glow=calm)
    pop_text(ctx, "MIND FULL", CX, 330, 110, t, 0.05, WHITE)
    pop_text(ctx, "OF NOISE?", CX, 450, 110, t, no - 0.15, ORANGE)
    if t > wo - 0.15:
        pill(ctx, CX, 1370, 640, 130, DARK, 0.85 * prog(t, wo - 0.15, 0.2))
        pop_text(ctx, "ONE WORD", CX, 1370, 86, t, wo - 0.15, YEL, stroke=0)
    for i in range(5):
        sparkle(ctx, CX + math.cos(i * 1.26 + t) * 230, 950 + math.sin(i * 1.26 + t) * 230, 45 * calm, YEL)

# ---- names ----
NAMES = ["Shanta", "Ananta", "Achyuta", "Keshava", "Govinda", "Hari", "Madhava", "Narayana"]
NAME_MEAN = {"Shanta": "peaceful", "Ananta": "infinite", "Achyuta": "unfailing"}

def s_names(ctx, t, D):
    sid = "names"
    hi, th, vi, ho = kw(sid, "hindu"), kw(sid, "thousand"), kw(sid, "vishnu"), kw(sid, "holds")
    pop_text(ctx, "HINDU TRADITION", CX, 300, 80, t, hi - 0.15, SAFFRON)
    # counter rolling up to 1000
    cp = eo(prog(t, th - 0.2, 0.9))
    if t > th - 0.2:
        n = int(1 + 999 * cp)
        pop_text(ctx, f"{n} NAMES", CX, 430, 110, t, th - 0.2, YEL)
    # orbiting names
    for i, nm in enumerate(NAMES):
        p = prog(t, th + i * 0.12, 0.3)
        if p <= 0: continue
        a = i * 2 * math.pi / len(NAMES) + t * 0.5
        x, y = CX + math.cos(a) * 340, 1000 + math.sin(a) * 300
        tag(ctx, x, y, nm, p, 0.08 * math.sin(t * 2 + i), [PINK, TEAL, YEL, LILAC, ORANGE, SKYBLUE, GREEN, LOTUS][i], 38)
    # big soft blue orb that "holds everything"
    hp = eback(prog(t, vi - 0.2, 0.5))
    if hp > 0:
        r = 190 * hp
        rg = cairo.RadialGradient(CX, 1000, r * 0.3, CX, 1000, r * 1.8)
        rg.add_color_stop_rgba(0, *VBLUE, 0.45); rg.add_color_stop_rgba(1, *VBLUE, 0)
        ctx.set_source(rg); ctx.arc(CX, 1000, r * 1.8, 0, 2 * math.pi); ctx.fill()
        blob_path(ctx, CX, 1000, r, t, 4, amp=0.03)
        ctx.set_source_rgba(*VBLUE, 0.35); ctx.fill_preserve(); ctx.set_source_rgba(*SKYBLUE, 0.9); ctx.set_line_width(8); ctx.stroke()
        # little things it holds
        q = prog(t, ho - 0.3, 0.3)
        items = [(-70, -60, "tree"), (70, -50, "fish"), (-60, 70, "house"), (75, 70, "heart"), (0, 0, "lotus")]
        for j, (dx, dy, kind) in enumerate(items):
            qq = eback(prog(t, ho - 0.3 + j * 0.1, 0.3))
            if qq <= 0: continue
            bx, by = CX + dx * hp, 1000 + dy * hp + 6 * math.sin(t * 3 + j)
            if kind == "tree": tree(ctx, bx, by, 80 * qq)
            elif kind == "fish": fish(ctx, bx, by, 70 * qq, t)
            elif kind == "house": house(ctx, bx, by, 80 * qq)
            elif kind == "heart": heart(ctx, bx, by, 70 * qq, PINK)
            else: lotus(ctx, bx, by + 30, 55 * qq, t)
    tag(ctx, CX, 1340, "VISHNU", prog(t, vi - 0.15, 0.3), -0.04, VBLUE, 62)
    tag(ctx, CX, 1460, "HOLDS EVERYTHING", prog(t, ho - 0.2, 0.3), 0.04, YEL, 44)

# ---- rhythm ----
def s_rhythm(ctx, t, D):
    sid = "rhythm"
    wo, rh, so, br, mi = kw(sid, "words"), kw(sid, "rhythm"), kw(sid, "sound"), kw(sid, "breath"), kw(sid, "mind")
    # "words" get a soft strike, "rhythm" takes over
    pop_text(ctx, "NOT ONLY WORDS", CX, 310, 80, t, wo - 0.3, WHITE, end=rh + 0.3)
    pop_text(ctx, "THE RHYTHM", CX, 310, 112, t, rh + 0.35, YEL)
    slow = eio(prog(t, so - 0.2, mi - so + 0.6))
    wp = prog(t, rh - 0.2, 0.3)
    sound_wave(ctx, 120, 960, 560, 110 * (1 - 0.55 * slow), lerp(7, 2, slow), t * lerp(2.2, 0.6, slow), PINK, wp)
    for i in range(3):
        nq = prog(t, rh + i * 0.2, 0.3)
        if nq > 0:
            note_glyph(ctx, 200 + i * 330, 470 + 20 * math.sin(t * 3 + i), 60 * eback(nq), YEL, 0.9)
    # three steps
    rows = [(so, "SLOW SOUND", PINK), (br, "SLOW BREATH", TEAL), (mi, "SLOW MIND", LILAC)]
    for i, (k, lab, col) in enumerate(rows):
        tag(ctx, 300, 830 + i * 170, lab, prog(t, k - 0.2, 0.3), -0.04 + 0.04 * i, col, 50)
    # breathing blob
    ph = 0.5 + 0.5 * math.sin(t * lerp(3.5, 1.4, slow))
    breath_ring(ctx, 790, 1000, 230, ph, prog(t, br - 0.2, 0.3), TEAL)
    blobby(ctx, 790, 1000, (110 + 15 * ph) * eback(prog(t, 0.1, 0.4)), t, LILAC, "happy", seed=1, sleepy=t > mi, glow=prog(t, mi, 0.5))
    if t > mi:
        for i in range(3):
            q = prog(t, mi + i * 0.3, 1.2)
            text(ctx, "z", 900 + i * 40, 860 - q * 160, 50 + i * 10, SKYBLUE, alpha=1 - q, stroke=6)

# ---- traffic ----
def s_traffic(ctx, t, D):
    sid = "traffic"
    tr, pi, sh, pe, bi, so, bo = (kw(sid, "traffic"), kw(sid, "pick"), kw(sid, "shanta"), kw(sid, "peaceful"),
                                  kw(sid, "breathe"), kw(sid, "softly"), kw(sid, "breathe", 1))
    calm = eio(prog(t, bi - 0.2, 1.5))
    pop_text(ctx, "STUCK IN TRAFFIC?", CX, 300, 84, t, 0.05, ORANGE)
    # road
    ctx.rectangle(0, 1180, W, 170); ctx.set_source_rgba(0.2, 0.18, 0.3, prog(t, 0.05, 0.3)); ctx.fill()
    for i in range(7):
        ctx.rectangle(i * 170 + 20, 1260, 90, 12); ctx.set_source_rgba(1, 1, 1, 0.5 * prog(t, 0.05, 0.3)); ctx.fill()
    cols = [ORANGE, PINK, TEAL, (1, 0.35, 0.4)]
    xs = [140, 380, 700, 940]
    for i, (x, c) in enumerate(zip(xs, cols)):
        if i == 2: continue
        car(ctx, x, 1225, 95 * eback(prog(t, 0.05 + i * 0.08, 0.35)), c, t, "sad" if calm < 0.5 else "happy", look=(1, 0))
        if calm < 0.9 and t > 0.4 + i * 0.2:
            hp = (t * 2 + i * 0.4) % 1
            tag(ctx, x + 20, 1080 - hp * 30, "HONK!", (1 - calm) * min(1, hp * 4), 0.15 * (i - 1.5), YEL, 34)
    # our hero in the middle car, calm
    car(ctx, 640, 1225, 120 * eback(prog(t, 0.1, 0.35)), SKYBLUE, t, "happy" if t > sh else "wow", look=(0, -0.5))
    # the chosen name
    if t > pi - 0.2:
        pop_text(ctx, "PICK ONE NAME", CX, 430, 70, t, pi - 0.2, WHITE)
    if t > sh - 0.15:
        pill(ctx, CX, 590, 560, 150, VBLUE, eback(prog(t, sh - 0.15, 0.3)))
        pop_text(ctx, "SHANTA", CX, 590, 100, t, sh - 0.15, WHITE, stroke=0)
    tag(ctx, CX, 735, "= PEACEFUL", prog(t, pe - 0.2, 0.3), 0.03, YEL, 52)
    # breath ring over the car
    if t > bi - 0.2:
        ph = 0.5 - 0.5 * math.cos((t - bi + 0.2) * 2.2)
        breath_ring(ctx, 640, 960, 190, ph, prog(t, bi - 0.2, 0.3), TEAL)
        lab = "BREATHE IN" if t < so - 0.1 else ("shanta..." if t < bo - 0.1 else "BREATHE OUT")
        col = TEAL if t < so - 0.1 else (YEL if t < bo - 0.1 else PINK)
        text(ctx, lab, 640, 960, 52, col, alpha=prog(t, bi - 0.2, 0.3))
    for i in range(3):
        sparkle(ctx, 220 + i * 320, 870 + (i % 2) * 60, 40 * calm * (0.8 + 0.2 * math.sin(t * 5 + i)), YEL)

# ---- storm ----
def s_storm(ctx, t, D):
    sid = "storm"
    ca, st, sp = kw(sid, "calm"), kw(sid, "storm"), kw(sid, "still")
    pop_text(ctx, "CALM", CX, 300, 120, t, ca - 0.15, TEAL)
    # swirling storm around the centre
    sp_ = prog(t, st - 0.3, 0.4)
    for i in range(5):
        a = i * 2 * math.pi / 5 + t * 0.9
        x, y = CX + math.cos(a) * 360, 960 + math.sin(a) * 330
        raincloud(ctx, x, y, 120 * eback(sp_), t, 0.95, "sad")
        drops(ctx, x, y + 50, 140, t + i * 0.3, 0.8 * sp_, 1.0, 4)
        if (t * 1.3 + i * 0.37) % 1 < 0.12 and sp_ > 0.5:
            bolt(ctx, x + 30, y + 110, 90, 0.2, 1, YEL)
    # wind swirl lines
    ctx.set_line_width(6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(3):
        a0 = t * 2 + i * 2.1
        ctx.set_source_rgba(1, 1, 1, 0.25 * sp_)
        ctx.arc(CX, 960, 230 + i * 25, a0, a0 + 1.4); ctx.stroke()
    # still point: lamp + blob perfectly steady
    stp = prog(t, sp - 0.3, 0.4)
    blobby(ctx, CX, 930, 105 * eback(prog(t, 0.1, 0.4)), t, LILAC, "happy", seed=1, sleepy=True, glow=0.5 + 0.5 * stp)
    diya(ctx, CX, 1090, 55 * eback(prog(t, 0.3, 0.4)), t, faced=False)
    tag(ctx, CX, 1440, "YOU = THE STILL POINT", stp, -0.03, YEL, 52)
    if stp > 0:
        ctx.arc(CX, 960, 170 + 8 * math.sin(t * 2), 0, 2 * math.pi)
        ctx.set_source_rgba(*YEL, 0.6 * stp); ctx.set_line_width(6); ctx.stroke()

# ---- end ----
def s_end(ctx, t, D):
    sid = "end"
    na, br, fo = kw(sid, "name"), kw(sid, "breath"), kw(sid, "follow")
    pop_text(ctx, "ONE NAME", CX, 320, 110, t, na - 0.3, YEL)
    pop_text(ctx, "ONE BREATH", CX, 450, 110, t, br - 0.3, TEAL)
    lotus(ctx, CX, 1000, 230 * eback(prog(t, 0.05, 0.5)), t, open_=0.6 + 0.4 * eo(prog(t, 0.2, 1.2)))
    diya(ctx, CX, 1150, 80 * eback(prog(t, 0.3, 0.4)), t, faced=True)
    blobby(ctx, 200, 1150 + 12 * math.sin(t * 3), 75 * eback(prog(t, 0.4, 0.4)), t, LILAC, "happy", seed=2, look=(0.8, -0.3))
    car(ctx, 880, 1180, 75 * eback(prog(t, 0.5, 0.4)), SKYBLUE, t, "happy", look=(-0.8, -0.3))
    for i in range(4):
        sparkle(ctx, 180 + i * 240, 640 + (i % 2) * 60, 50 * eback(prog(t, 0.3 + i * 0.1, 0.3)) * (0.8 + 0.2 * math.sin(t * 6 + i)), YEL)
    if t >= fo - 0.1:
        pul = 1 + 0.05 * math.sin(t * 8)
        ctx.save(); ctx.translate(CX, 1420); ctx.scale(pul, pul); ctx.translate(-CX, -1420)
        pill(ctx, CX, 1420, 880, 130, (1, 0.25, 0.35), eback(prog(t, fo - 0.1, 0.3)))
        pop_text(ctx, "FOLLOW @thought.snackss", CX, 1420, 52, t, fo - 0.1, WHITE, stroke=0)
        ctx.restore()

SCENES = {"hook": s_hook, "names": s_names, "rhythm": s_rhythm, "traffic": s_traffic, "storm": s_storm, "end": s_end}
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
