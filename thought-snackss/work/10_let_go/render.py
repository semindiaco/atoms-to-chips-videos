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


# ---- shared bits for "Let go of the fruit" ----
SAFFRON = (1.0, 0.62, 0.2)
KBLUE = (0.3, 0.5, 1.0)
LILAC = (0.8, 0.6, 1.0)
ICE = (0.65, 0.88, 1.0)
RED = (1.0, 0.32, 0.38)
WOOD = (0.62, 0.4, 0.24)
MANGO = (1.0, 0.72, 0.18)

def mango(ctx, x, y, s, t, mood="happy", alpha=1, rot=0, wings=0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    if wings > 0:
        for sg in (-1, 1):
            flap = 0.35 * math.sin(t * 18)
            ctx.save(); ctx.translate(sg * s * 0.8, -s * 0.2); ctx.rotate(sg * (-0.5 + flap)); ctx.scale(wings, wings)
            ctx.save(); ctx.scale(1.0, 0.55); ctx.arc(sg * s * 0.35, 0, s * 0.45, 0, 2 * math.pi); ctx.restore()
            ctx.set_source_rgba(1, 1, 1, 0.9 * alpha); ctx.fill(); ctx.restore()
    g = cairo.RadialGradient(-s * 0.3, -s * 0.3, s * 0.1, 0, 0, s * 1.1)
    g.add_color_stop_rgba(0, 1.0, 0.85, 0.3, alpha); g.add_color_stop_rgba(1, 1.0, 0.45, 0.15, alpha)
    blob_path(ctx, 0, 0, s, t, 3, amp=0.03, sx=0.85, sy=1.0)
    ctx.set_source(g); ctx.fill()
    # leaf + stem
    ctx.set_source_rgba(0.4, 0.25, 0.1, alpha); ctx.set_line_width(s * 0.08)
    ctx.move_to(0, -s * 0.95); ctx.line_to(s * 0.05, -s * 1.2); ctx.stroke()
    ctx.save(); ctx.translate(s * 0.3, -s * 1.15); ctx.rotate(-0.4); ctx.scale(1, 0.45)
    ctx.arc(0, 0, s * 0.3, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(*GREEN, alpha); ctx.fill()
    face(ctx, 0, s * 0.1, s * 0.75, t, mood, blink_seed=2)
    ctx.restore()

def feather(ctx, x, y, s, t):
    ctx.save(); ctx.translate(x, y); ctx.rotate(0.25 + 0.08 * math.sin(t * 3))
    ctx.set_source_rgb(0.2, 0.7, 0.45); ctx.set_line_width(s * 0.06)
    ctx.move_to(0, s); ctx.line_to(0, -s * 0.2); ctx.stroke()
    ctx.save(); ctx.scale(0.55, 1); ctx.arc(0, -s * 0.25, s * 0.6, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(0.15, 0.65, 0.4); ctx.fill()
    ctx.save(); ctx.scale(0.6, 0.8); ctx.arc(0, -s * 0.3, s * 0.32, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(0.1, 0.45, 0.85); ctx.fill()
    circle(ctx, 0, -s * 0.22, s * 0.14, (0.08, 0.1, 0.35))
    circle(ctx, 0, -s * 0.22, s * 0.06, YEL)
    ctx.restore()

def bow(ctx, x, y, s, pull, alpha=1):
    # bow bulges to the right; pull 0..1 draws the string left
    cx0 = x - s * 0.55
    R = math.hypot(s * 0.55, s)
    a = math.atan2(s, s * 0.55)
    ctx.set_source_rgba(*WOOD, alpha); ctx.set_line_width(s * 0.13); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.arc(cx0, y, R, -a, a); ctx.stroke()
    tx, ty = cx0 + R * math.cos(-a), y + R * math.sin(-a)
    bx, by = cx0 + R * math.cos(a), y + R * math.sin(a)
    px = tx - pull * s * 0.65
    ctx.set_source_rgba(1, 1, 1, 0.85 * alpha); ctx.set_line_width(4)
    ctx.move_to(tx, ty); ctx.line_to(px, y); ctx.line_to(bx, by); ctx.stroke()
    return px

def arrow_at(ctx, x, y, L, rot, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    ctx.set_source_rgba(0.95, 0.9, 0.8, alpha); ctx.set_line_width(8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, 0); ctx.line_to(L, 0); ctx.stroke()
    ctx.move_to(L + 34, 0); ctx.line_to(L - 4, -18); ctx.line_to(L - 4, 18); ctx.close_path()
    ctx.set_source_rgba(0.85, 0.88, 0.95, alpha); ctx.fill()
    for dx in (0, 22):
        ctx.move_to(dx, 0); ctx.line_to(dx - 22, -20); ctx.line_to(dx - 8, 0); ctx.line_to(dx - 22, 20); ctx.close_path()
        ctx.set_source_rgba(*PINK, alpha); ctx.fill()
    ctx.restore()

def target(ctx, x, y, r, sc=1, wob=0):
    if sc <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(wob); ctx.scale(sc, sc)
    ctx.set_source_rgb(*WOOD); ctx.set_line_width(14)
    ctx.move_to(-r * 0.5, r * 0.6); ctx.line_to(-r * 0.7, r * 1.5); ctx.stroke()
    ctx.move_to(r * 0.5, r * 0.6); ctx.line_to(r * 0.7, r * 1.5); ctx.stroke()
    for i, col in enumerate((RED, WHITE, RED, WHITE, YEL)):
        circle(ctx, 0, 0, r * (1 - i * 0.19), col)
    ctx.restore()

def wind(ctx, x, y, w, t, alpha=1):
    if alpha <= 0: return
    ctx.set_source_rgba(1, 1, 1, 0.5 * alpha); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(3):
        off = ((t * 500 + i * 160) % (w + 200)) - 100
        yy = y + i * 45
        ctx.move_to(x + off, yy); ctx.curve_to(x + off + 60, yy - 20, x + off + 120, yy + 20, x + off + 180, yy); ctx.stroke()

def bubble(ctx, x, y, w, h, alpha=1, tail=(0, 0)):
    if alpha <= 0: return
    rrect(ctx, x - w / 2, y - h / 2, w, h, h / 2)
    ctx.set_source_rgba(1, 1, 1, 0.95 * alpha); ctx.fill()
    for i, rr in enumerate((18, 11)):
        circle(ctx, lerp(x, tail[0], 0.45 + i * 0.3), lerp(y + h / 2, tail[1], 0.45 + i * 0.3), rr, WHITE, 0.95 * alpha)

def clock(ctx, x, y, r, t, speed=1, sc=1):
    if sc <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc); ctx.rotate(0.06 * math.sin(t * 30) * speed / 6)
    circle(ctx, 0, 0, r, CREAM); ctx.set_source_rgb(*DARK); ctx.set_line_width(8); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.stroke()
    for sg in (-1, 1):
        circle(ctx, sg * r * 0.6, -r * 0.95, r * 0.25, RED)
    ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    a1 = t * speed; a2 = t * speed / 12
    ctx.move_to(0, 0); ctx.line_to(math.sin(a1) * r * 0.75, -math.cos(a1) * r * 0.75); ctx.stroke()
    ctx.move_to(0, 0); ctx.line_to(math.sin(a2) * r * 0.5, -math.cos(a2) * r * 0.5); ctx.stroke()
    ctx.restore()

def moon(ctx, x, y, r, alpha=1):
    if alpha <= 0: return
    ctx.push_group()
    circle(ctx, x, y, r, (1, 0.93, 0.6))
    ctx.set_operator(cairo.OPERATOR_CLEAR); circle(ctx, x + r * 0.45, y - r * 0.3, r * 0.85, (0, 0, 0))
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

# ---- hook: did your best, now can't sleep ----
def s_hook(ctx, t, D):
    sid = "hook"
    be, sl, re_ = kw(sid, "best"), kw(sid, "sleep"), kw(sid, "result")
    night = eo(prog(t, sl - 0.2, 0.5))
    moon(ctx, 850, 640, 70 * eback(prog(t, sl - 0.2, 0.4)), night)
    for i, (sx, sy) in enumerate(((180, 620), (320, 720), (700, 560), (960, 800))):
        sparkle(ctx, sx, sy, 30 * night * (0.7 + 0.3 * math.sin(t * 5 + i)), WHITE, 0.8)
    # bed
    by = 1200
    rrect(ctx, 230, by - 40, 620, 150, 30); ctx.set_source_rgb(*WOOD); ctx.fill()
    rrect(ctx, 250, by - 200, 110, 200, 40); ctx.set_source_rgb(*WOOD); ctx.fill()
    pill(ctx, 330, by - 70, 170, 90, CREAM)
    toss = 6 * math.sin(t * 9) * night
    blobby(ctx, 340 + toss, by - 135, 85 * eback(prog(t, 0.05, 0.4)), t, LILAC,
           "wow" if t > sl else "happy", look=(0.5, -0.8) if t > sl else (0, 0), seed=1)
    rrect(ctx, 390, by - 110, 450, 110, 40); ctx.set_source_rgb(*TEAL); ctx.fill()
    for i in range(4):
        ctx.set_source_rgba(1, 1, 1, 0.25); ctx.arc(470 + i * 100, by - 55, 18, 0, 2 * math.pi); ctx.fill()
    clock(ctx, 760, 900, 75, t, speed=2 + 14 * night, sc=eback(prog(t, sl, 0.35)))
    # result thought bubble with question marks
    rp = eback(prog(t, re_ - 0.15, 0.35))
    if rp > 0:
        bubble(ctx, 470, 860, 330 * rp, 120 * rp, 1, tail=(360, 1020))
        text(ctx, "RESULT??", 470, 860, 60, DARK, scale=rp, stroke=0)
        for i in range(3):
            pop_text(ctx, "?", 220 + i * 110, 760 - 30 * math.sin(t * 6 + i), 80, t, re_ + i * 0.12, [YEL, PINK, TEAL][i])
    pop_text(ctx, "DID YOUR BEST...", CX, 330, 96, t, 0.05, WHITE)
    if t > be:
        check(ctx, 960, 320, 60, prog(t, be, 0.3))
    pop_text(ctx, "CAN'T SLEEP?", CX, 450, 104, t, sl - 0.1, PINK)

# ---- gita: chariot, frozen warrior, let go of the fruit ----
def chariot(ctx, x, y, t, sc=1):
    if sc <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    # flag
    ctx.set_source_rgb(*WOOD); ctx.set_line_width(10); ctx.move_to(190, 0); ctx.line_to(190, -330); ctx.stroke()
    ctx.move_to(190, -330)
    for i in range(9):
        fx = 190 + i * 15; fy = -330 + 12 * math.sin(t * 7 - i * 0.7)
        ctx.line_to(fx, fy)
    ctx.line_to(190 + 120, -260 + 10 * math.sin(t * 7 - 6)); ctx.line_to(190, -250); ctx.close_path()
    ctx.set_source_rgb(*SAFFRON); ctx.fill()
    # body
    rrect(ctx, -200, -60, 400, 150, 30); ctx.set_source_rgb(*SAFFRON); ctx.fill()
    rrect(ctx, -200, -60, 400, 40, 20); ctx.set_source_rgb(*YEL); ctx.fill()
    # wheel
    wr = 110; wy = 120
    circle(ctx, 0, wy, wr, WOOD); circle(ctx, 0, wy, wr - 18, (0.25, 0.15, 0.3))
    ctx.set_source_rgb(*YEL); ctx.set_line_width(9)
    for i in range(8):
        a = i * math.pi / 4 + t * 2.5
        ctx.move_to(0, wy); ctx.line_to(math.cos(a) * (wr - 18), wy + math.sin(a) * (wr - 18)); ctx.stroke()
    circle(ctx, 0, wy, 20, YEL)
    ctx.restore()

def s_gita(ctx, t, D):
    sid = "gita"
    gi, kr, fr, ac, le, fu = kw(sid, "gita"), kw(sid, "krishna"), kw(sid, "frozen"), kw(sid, "act"), kw(sid, "let"), kw(sid, "fruit")
    pop_text(ctx, "BHAGAVAD GITA", CX, 330, 100, t, gi - 0.25, YEL)
    pop_text(ctx, "the Song of God", CX, 430, 46, t, gi + 0.1, CREAM, stroke=8)
    # ground dashes moving
    ctx.set_source_rgba(1, 1, 1, 0.25); ctx.set_line_width(8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(7):
        gx = (i * 180 - t * 300) % 1260 - 90
        ctx.move_to(gx, 1290); ctx.line_to(gx + 80, 1290); ctx.stroke()
    bounce = 6 * math.sin(t * 10)
    csc = eback(prog(t, 0.05, 0.45))
    chariot(ctx, CX + 40, 1080 + bounce, t, csc)
    # warrior (frozen -> moving)
    frz = prog(t, fr - 0.1, 0.3) * (1 - prog(t, ac - 0.1, 0.4))
    shiver = 7 * math.sin(t * 50) * frz
    wx, wy = CX + 120 + shiver, 930 + bounce
    col = tuple(lerp(c, i, frz * 0.7) for c, i in zip(ORANGE, ICE))
    blobby(ctx, wx, wy, 95 * csc, t, col, "wow" if frz > 0.5 else "happy", look=(-0.6, 0), seed=4)
    if frz > 0:
        for i in range(5):
            a = i * 1.25 + t
            sparkle(ctx, wx + math.cos(a) * 140, wy + math.sin(a) * 120, 34 * frz, ICE)
        tag(ctx, wx + 170, 760, "FROZEN", frz, 0.12, ICE, 44)
    # Krishna, the calm charioteer
    ksc = eback(prog(t, kr - 0.2, 0.4))
    kx, ky = CX - 170, 940 + bounce
    feather(ctx, kx + 20, ky - 120 * ksc, 70 * ksc, t)
    blobby(ctx, kx, ky, 85 * ksc, t, KBLUE, "happy", look=(0.7, -0.2), seed=6)
    # reins
    if ksc > 0.5:
        ctx.set_source_rgba(*CREAM, 0.7); ctx.set_line_width(5)
        ctx.move_to(kx - 60, ky + 30); ctx.curve_to(kx - 160, ky + 80, kx - 220, ky + 20, kx - 330, ky + 60); ctx.stroke()
    pop_text(ctx, "Krishna", kx, ky - 230, 50, t, kr, KBLUE, stroke=8)
    # act fully
    if t > ac - 0.1:
        tag(ctx, 270, 620, "ACT FULLY", prog(t, ac - 0.1, 0.3), -0.08, GREEN, 50)
    # the fruit floats away
    if t > le - 0.2:
        p = prog(t, le - 0.2, 2.0)
        mx = lerp(wx + 60, 860, eio(p)); my = lerp(wy - 40, 600, eio(p)) + 15 * math.sin(t * 4)
        mango(ctx, mx, my, 60 * eback(prog(t, le - 0.2, 0.35)), t, "happy", rot=0.2 * math.sin(t * 3), wings=eo(prog(t, fu - 0.2, 0.3)))
    if t > fu - 0.1:
        tag(ctx, 760, 1430, "LET GO OF THE FRUIT", prog(t, fu - 0.1, 0.3), 0.04, PINK, 46)

# ---- arrow: aim is yours, flight is not ----
def s_arrow(ctx, t, D):
    sid = "arrow"
    ar, ai, he, le, no = kw(sid, "archer"), kw(sid, "aim"), kw(sid, "heart"), kw(sid, "leaves"), kw(sid, "not")
    ax, ay = 230, 1050
    tx, ty = 880, 980
    blobby(ctx, ax, ay, 90 * eback(prog(t, 0.05, 0.4)), t, ORANGE, "happy", look=(0.9, -0.1), seed=4)
    pull = eio(prog(t, ai - 0.1, 0.8)) * (1 - prog(t, le - 0.05, 0.08))
    bx = ax + 130
    px = bow(ctx, bx, ay - 10, 150 * eback(prog(t, ar - 0.2, 0.35)), pull)
    # heart on the archer
    if t > he - 0.1:
        hp = eback(prog(t, he - 0.1, 0.3)) * (1 + 0.1 * math.sin(t * 10))
        heart(ctx, ax, ay - 160, 55 * hp, PINK)
    target(ctx, tx, ty, 120, eback(prog(t, 0.2, 0.4)), wob=0.04 * math.sin(t * 2))
    # aim line
    if ai - 0.1 < t < le:
        ctx.set_source_rgba(*YEL, 0.6); ctx.set_line_width(5); ctx.set_dash([18, 16], -t * 80)
        ctx.move_to(px + 200, ay - 10); ctx.line_to(tx - 30, ty); ctx.stroke(); ctx.set_dash([])
    # arrow: nocked, then flying
    if t > ar - 0.1:
        if t < le:
            arrow_at(ctx, px, ay - 10, 190, -0.05, prog(t, ar - 0.1, 0.2))
        else:
            fp = prog(t, le, 1.1)
            x0, y0, x1, y1 = bx + 220, ay - 10, tx - 5, ty
            fx = lerp(x0, x1, fp); fy = lerp(y0, y1, fp) - math.sin(math.pi * fp) * 110 + 30 * math.sin(fp * 9) * (1 - fp)
            dy = (y1 - y0) - math.pi * math.cos(math.pi * fp) * 110
            rot = math.atan2(dy, x1 - x0)
            tl = 224
            arrow_at(ctx, fx - tl * math.cos(rot), fy - tl * math.sin(rot), 190, rot)
            wind(ctx, 300, 620, 600, t, prog(t, le, 0.3))
    # labels
    if t > ai:
        tag(ctx, 300, 420, "AIM: YOURS", prog(t, ai, 0.3), -0.06, GREEN, 50)
    if t > no - 0.15:
        tag(ctx, 750, 540, "FLIGHT: NOT YOURS", prog(t, no - 0.15, 0.3), 0.06, PINK, 44)
    pop_text(ctx, "Like an archer", CX, 300, 60, t, 0.05, CREAM, end=ai - 0.1, stroke=8)

# ---- inbox: sent it, done, stop refreshing ----
def laptop(ctx, x, y, s, sc=1):
    if sc <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    rrect(ctx, -s, -s * 0.65, 2 * s, s * 1.25, 30); ctx.set_source_rgb(0.75, 0.78, 0.9); ctx.fill()
    rrect(ctx, -s + 22, -s * 0.65 + 22, 2 * s - 44, s * 1.25 - 44, 16); ctx.set_source_rgb(0.12, 0.1, 0.25); ctx.fill()
    ctx.move_to(-s * 1.2, s * 0.6); ctx.line_to(s * 1.2, s * 0.6); ctx.line_to(s * 1.05, s * 0.75); ctx.line_to(-s * 1.05, s * 0.75); ctx.close_path()
    ctx.set_source_rgb(0.65, 0.68, 0.82); ctx.fill()
    ctx.restore()

def plane(ctx, x, y, s, rot, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    ctx.move_to(s, 0); ctx.line_to(-s, -s * 0.6); ctx.line_to(-s * 0.5, 0); ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, alpha); ctx.fill()
    ctx.move_to(s, 0); ctx.line_to(-s * 0.5, 0); ctx.line_to(-s * 0.7, s * 0.55); ctx.close_path()
    ctx.set_source_rgba(0.8, 0.85, 0.95, alpha); ctx.fill()
    ctx.restore()

def refresh_icon(ctx, x, y, r, rot, color, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    ctx.set_source_rgba(*color, alpha); ctx.set_line_width(r * 0.28); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.arc(0, 0, r, 0.3, 2 * math.pi - 0.5); ctx.stroke()
    ex, ey = r * math.cos(-0.5), r * math.sin(-0.5)
    ctx.move_to(ex + r * 0.45, ey + r * 0.05); ctx.line_to(ex - r * 0.1, ey - r * 0.5); ctx.line_to(ex - r * 0.2, ey + r * 0.35); ctx.close_path(); ctx.fill()
    ctx.restore()

def s_inbox(ctx, t, D):
    sid = "inbox"
    se, ap, do, rf, fi = kw(sid, "sent"), kw(sid, "application"), kw(sid, "done"), kw(sid, "refresh"), kw(sid, "fifty")
    lx, ly = CX + 60, 980
    laptop(ctx, lx, ly, 260, eback(prog(t, 0.0, 0.4)))
    # application document on screen, folds into a plane and flies off
    fly = prog(t, ap + 0.2, 0.9)
    if fly <= 0:
        dp = eback(prog(t, se - 0.1, 0.3))
        if dp > 0:
            rrect(ctx, lx - 80 * dp, ly - 120 * dp, 160 * dp, 200 * dp, 12); ctx.set_source_rgb(*CREAM); ctx.fill()
            ctx.set_source_rgba(*DARK, 0.4); ctx.set_line_width(8)
            for i in range(4):
                ctx.move_to(lx - 50 * dp, ly + (-70 + i * 40) * dp); ctx.line_to(lx + (50 - (i == 3) * 40) * dp, ly + (-70 + i * 40) * dp); ctx.stroke()
            pop_text(ctx, "CV", lx, ly - 175, 44, t, se, YEL, stroke=6)
    elif fly < 1:
        fx = lerp(lx, 1150, eio(fly)); fy = lerp(ly - 20, 380, eio(fly)) - math.sin(fly * 6) * 40
        ctx.set_source_rgba(1, 1, 1, 0.4); ctx.set_line_width(5); ctx.set_dash([14, 14])
        ctx.move_to(lx, ly - 20); ctx.line_to(fx, fy); ctx.stroke(); ctx.set_dash([])
        plane(ctx, fx, fy, 55, -0.6)
    # done stamp
    dn = prog(t, do - 0.1, 0.3)
    if dn > 0 and t < rf - 0.2:
        ctx.save(); ctx.translate(lx, ly - 20); ctx.scale(lerp(2, 1, eo(dn)), lerp(2, 1, eo(dn)))
        circle(ctx, 0, 0, 95, GREEN, dn); ctx.restore()
        check(ctx, lx, ly - 20, 90, prog(t, do, 0.3), WHITE)
    if t > ap:
        tag(ctx, 280, 560, "SENT!", prog(t, ap, 0.3), -0.1, GREEN, 56)
    # refresh frenzy
    if t > rf - 0.2:
        rp = prog(t, rf - 0.2, 0.3)
        spin = (t - rf) * (6 + 14 * prog(t, rf, 1.0))
        refresh_icon(ctx, lx, ly - 20, 70 * eback(rp), spin, TEAL)
        n = int(1 + 49 * eio(prog(t, rf, fi - rf + 0.2)))
        stop = prog(t, fi + 0.3, 0.3)
        pill(ctx, lx, 620, 260, 110, PINK, rp)
        text(ctx, f"x{n}", lx, 620, 64, WHITE, alpha=rp, stroke=0)
        if stop > 0:
            ctx.set_source_rgba(*RED, 1); ctx.set_line_width(18); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(lx - 140, 560); ctx.line_to(lx - 140 + 280 * stop, 560 + 120 * stop); ctx.stroke()
    # a nervous little blob with a finger tapping
    nerv = prog(t, rf, 0.3) * (1 - prog(t, fi + 0.3, 0.3))
    bxp = 190 + 6 * math.sin(t * 40) * nerv
    blobby(ctx, bxp, 1220, 80 * eback(prog(t, 0.2, 0.4)), t, LILAC, "wow" if nerv > 0.5 else "happy", look=(1, -0.4), seed=2)
    if nerv > 0:
        circle(ctx, 250, 1130 + 8 * math.sin(t * 30), 14, (0.6, 0.85, 1), nerv)
    pop_text(ctx, "SENT IT?", CX, 330, 104, t, 0.05, YEL)

# ---- free: hold the effort, release the result ----
def s_free(ctx, t, D):
    sid = "free"
    ef, re_, ar, fr, gi = kw(sid, "effort"), kw(sid, "results"), kw(sid, "arent"), kw(sid, "freedom"), kw(sid, "giving")
    bx, by = CX, 1180
    rel = prog(t, ar, 1.0)
    joy = prog(t, fr - 0.2, 0.4)
    hop = -abs(math.sin(t * 7)) * 50 * joy
    # balloon on a string
    if t > re_ - 0.2:
        bp = eback(prog(t, re_ - 0.2, 0.35))
        hx, hy = bx + 110, by - 40 + hop
        blx = lerp(bx + 250, bx + 420, rel) + 20 * math.sin(t * 2)
        bly = lerp(760, -300, eio(rel) ** 1.4)
        sy0 = hy if rel <= 0 else lerp(hy, bly + 300, eo(rel * 3))
        ctx.set_source_rgba(1, 1, 1, 0.7); ctx.set_line_width(4)
        ctx.move_to(blx, bly + 110 * bp); ctx.curve_to(blx - 40, bly + 220, hx + 40, sy0 - 80, hx if rel <= 0 else blx - 20, sy0 if rel <= 0 else bly + 300); ctx.stroke()
        ctx.save(); ctx.translate(blx, bly); ctx.scale(bp, bp)
        ctx.save(); ctx.scale(0.85, 1); circle(ctx, 0, 0, 110, PINK); ctx.restore()
        circle(ctx, -30, -40, 22, WHITE, 0.4)
        ctx.restore()
        text(ctx, "RESULT", blx, bly, 40, WHITE, scale=bp, stroke=6)
    # effort heart held close, glowing
    ep = eback(prog(t, ef - 0.2, 0.35))
    rg = cairo.RadialGradient(bx - 150, by - 20 + hop, 10, bx - 150, by - 20 + hop, 170)
    rg.add_color_stop_rgba(0, *YEL, 0.45 * ep); rg.add_color_stop_rgba(1, *YEL, 0)
    ctx.set_source(rg); ctx.arc(bx - 150, by - 20 + hop, 170, 0, 2 * math.pi); ctx.fill()
    blobby(ctx, bx, by + hop, 115 * eback(prog(t, 0.0, 0.4)), t, TEAL, "happy", look=(0.6, -0.7) if rel > 0 else (-0.6, 0), seed=3)
    heart(ctx, bx - 150, by - 20 + hop, 120 * ep * (1 + 0.06 * math.sin(t * 8)), YEL)
    if t > ef:
        tag(ctx, 250, 900, "EFFORT: YOURS", prog(t, ef, 0.3), -0.06, YEL, 46)
    # freedom burst
    if joy > 0:
        for i in range(8):
            a = i * math.pi / 4 + t * 0.6
            d = 180 + 140 * eo(joy)
            sparkle(ctx, bx + math.cos(a) * d, by - 40 + math.sin(a) * d * 0.8, 40 * joy * (0.7 + 0.3 * math.sin(t * 7 + i)), [YEL, PINK, WHITE][i % 3])
    pop_text(ctx, "FREEDOM", CX, 360, 130, t, fr - 0.15, YEL)
    if t > gi - 0.15:
        tag(ctx, CX, 500, "not giving up", prog(t, gi - 0.15, 0.3), 0.03, GREEN, 50)
    pop_text(ctx, "HOLD THIS.", CX, 360, 96, t, ef - 0.2, WHITE, end=fr - 0.4)

# ---- end ----
def s_end(ctx, t, D):
    sid = "end"
    ai, rl, br, fo = kw(sid, "aim"), kw(sid, "release"), kw(sid, "breathe"), kw(sid, "follow")
    for i, (w, st, col) in enumerate((("AIM", ai, GREEN), ("RELEASE", rl, PINK), ("BREATHE", br, TEAL))):
        pop_text(ctx, w, CX, 320 + i * 105, 100, t, st - 0.2, col)
    target(ctx, CX + 40, 1000, 150, eback(prog(t, 0.05, 0.4)))
    # arrow lands in the bullseye
    lp = prog(t, rl - 0.2, 0.45)
    if lp > 0:
        x = lerp(-200, CX + 40 - 205, eo(lp))
        arrow_at(ctx, x, 1000, 190, 0)
        if lp >= 1:
            sh = 0.06 * math.sin(t * 40) * math.exp(-(t - rl) * 4)
            for i in range(6):
                a = i * math.pi / 3
                sparkle(ctx, CX + 40 + math.cos(a) * 210, 1000 + math.sin(a) * 210, 40 * (1 - prog(t, rl + 0.25, 0.8)), YEL)
    # calm breathing blob + mango friend
    brp = 1 + 0.08 * math.sin(t * 2.2) * prog(t, br - 0.2, 0.3)
    blobby(ctx, 200, 1270, 80 * eback(prog(t, 0.3, 0.4)) * brp, t, LILAC, "happy", seed=2, sleepy=t > br and t < fo, look=(0.8, -0.4))
    mango(ctx, 890, 1270 + 10 * math.sin(t * 3), 60 * eback(prog(t, 0.45, 0.4)), t, "happy", wings=1)
    if t >= fo - 0.1:
        pul = 1 + 0.05 * math.sin(t * 8)
        ctx.save(); ctx.translate(CX, 1450); ctx.scale(pul, pul); ctx.translate(-CX, -1450)
        pill(ctx, CX, 1450, 880, 130, (1, 0.25, 0.35), eback(prog(t, fo - 0.1, 0.3)))
        pop_text(ctx, "FOLLOW @thought.snackss", CX, 1450, 52, t, fo - 0.1, WHITE, stroke=0)
        ctx.restore()

SCENES = {"hook": s_hook, "gita": s_gita, "arrow": s_arrow, "inbox": s_inbox, "free": s_free, "end": s_end}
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
