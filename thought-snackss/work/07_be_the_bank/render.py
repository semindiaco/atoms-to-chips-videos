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


# ---- shared bits for "Be the bank" ----
WATER = (0.35, 0.7, 1.0)
DEEPW = (0.18, 0.45, 0.9)
GRASS = (0.35, 0.8, 0.45)
LILAC = (0.8, 0.6, 1.0)

def river_path(ctx, yc, hw, t, x0=-60, x1=W + 60, wig=18, curve=0, top_lift=0, bot_lift=0):
    n = 40
    pts_top, pts_bot = [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        c = curve * math.sin(x / W * 2 * math.pi)
        w1 = wig * math.sin(x * 0.012 - t * 3)
        w2 = wig * math.sin(x * 0.011 - t * 2.6 + 1.5)
        pts_top.append((x, yc + c - hw - top_lift + w1))
        pts_bot.append((x, yc + c + hw + bot_lift + w2))
    ctx.new_path(); ctx.move_to(*pts_top[0])
    for p in pts_top[1:]: ctx.line_to(*p)
    for p in reversed(pts_bot): ctx.line_to(*p)
    ctx.close_path()

def river(ctx, yc, hw, t, alpha=1, wig=18, curve=0, top_lift=0, bot_lift=0, speed=1.0):
    if alpha <= 0: return
    river_path(ctx, yc, hw, t, wig=wig, curve=curve, top_lift=top_lift, bot_lift=bot_lift)
    g = cairo.LinearGradient(0, yc - hw - top_lift, 0, yc + hw + bot_lift)
    g.add_color_stop_rgba(0, *WATER, alpha); g.add_color_stop_rgba(1, *DEEPW, alpha)
    ctx.set_source(g); ctx.fill()
    # flowing streaks
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_width(8)
    for i in range(9):
        ph = ((t * 0.35 * speed + i * 0.137) % 1)
        x = -150 + ph * (W + 300)
        y = yc + curve * math.sin(x / W * 2 * math.pi) + (i % 3 - 1) * hw * 0.5 + 6 * math.sin(t * 3 + i)
        ctx.set_source_rgba(1, 1, 1, 0.45 * alpha)
        ctx.move_to(x, y); ctx.line_to(x + 90, y); ctx.stroke()

def droplet(ctx, x, y, s, t, mood="happy", look=(1, 0), alpha=1, color=WATER, seed=0):
    if s <= 0.5 or alpha <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(math.sin(t * 5 + seed) * 0.12); ctx.scale(s / 100, s / 100)
    ctx.new_path(); ctx.move_to(0, -120)
    ctx.curve_to(30, -70, 80, -20, 80, 25); ctx.curve_to(80, 75, 40, 100, 0, 100)
    ctx.curve_to(-40, 100, -80, 75, -80, 25); ctx.curve_to(-80, -20, -30, -70, 0, -120); ctx.close_path()
    ctx.set_source_rgba(*color, alpha); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.5 * alpha); ctx.set_line_width(7); ctx.stroke()
    ctx.save(); ctx.translate(-40, -15); ctx.rotate(-0.5); ctx.scale(0.5, 1); ctx.arc(0, 0, 14, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(1, 1, 1, 0.6 * alpha); ctx.fill()
    ctx.restore()
    if alpha > 0.5:
        face(ctx, x, y + s * 0.3, s * 0.55, t, mood, look, blink_seed=seed)

def flower(ctx, x, y, s, t, color=PINK, alpha=1, seed=0):
    if s <= 0.5: return
    sw = math.sin(t * 2.5 + seed) * 0.08
    ctx.save(); ctx.translate(x, y); ctx.rotate(sw); ctx.scale(s / 100, s / 100)
    ctx.set_source_rgba(*GRASS, alpha); ctx.set_line_width(10); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, 0); ctx.curve_to(-10, -50, 10, -90, 0, -130); ctx.stroke()
    ctx.save(); ctx.translate(-14, -55); ctx.rotate(-0.6); ctx.scale(1, 0.45); ctx.arc(0, 0, 26, 0, 2 * math.pi); ctx.restore()
    ctx.fill()
    for k in range(6):
        a = k / 6 * 2 * math.pi + t * 0.4
        circle(ctx, math.cos(a) * 30, -130 + math.sin(a) * 30, 24, color, alpha)
    circle(ctx, 0, -130, 20, YEL, alpha)
    ctx.restore()

def bank_strip(ctx, y0, y1, alpha=1, xoff=0):
    if alpha <= 0: return
    ctx.rectangle(-20 + xoff, y0, W + 40, y1 - y0)
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, 0.3, 0.72, 0.42, alpha); g.add_color_stop_rgba(1, 0.2, 0.55, 0.35, alpha)
    ctx.set_source(g); ctx.fill()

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

def wall(ctx, x, y, w, h, p):
    if p <= 0: return
    ctx.save(); ctx.translate(x, y + (1 - eback(p)) * 200)
    rows = 4; bh = h / rows
    for r in range(rows):
        off = (r % 2) * 0.5
        for c in range(-1, 3):
            bx = -w / 2 + (c + off) * w / 2
            x0, x1 = max(-w / 2, bx), min(w / 2, bx + w / 2)
            if x1 - x0 < 5: continue
            rrect(ctx, x0 + 3, -h + r * bh + 3, x1 - x0 - 6, bh - 6, 6)
            ctx.set_source_rgba(0.85, 0.45, 0.35, p); ctx.fill()
    ctx.restore()

# ---- hook ----
def s_hook(ctx, t, D):
    sid = "hook"
    fl, ga = kw(sid, "flood"), kw(sid, "garden")
    pop_text(ctx, "FLOOD", CX, 330, 120, t, 0.05, (0.55, 0.8, 1))
    pop_text(ctx, "INTO A GARDEN?", CX, 470, 96, t, ga - 0.2, PINK)
    # wild wave on top half, garden below
    lift = 60 + 30 * math.sin(t * 4)
    river(ctx, 830, 120, t, prog(t, 0.0, 0.3), wig=40, top_lift=lift, speed=2.2)
    for i in range(3):
        droplet(ctx, 250 + i * 290 + math.sin(t * 3 + i) * 30, 780 - abs(math.sin(t * 5 + i)) * 50,
                70 * eback(prog(t, 0.15 + i * 0.12, 0.35)), t, "wow", look=(1, -0.4), seed=i)
    gp = prog(t, ga - 0.2, 0.3)
    bank_strip(ctx, 1150, 1420, gp)
    cols = [PINK, YEL, LILAC, ORANGE, PINK, TEAL]
    for i in range(6):
        flower(ctx, 140 + i * 160, 1370, 90 * eback(prog(t, ga - 0.1 + i * 0.07, 0.35)), t, cols[i], seed=i)

# ---- river ----
def s_river(ctx, t, D):
    sid = "river"
    en, fa, wi, mo, fl = kw(sid, "energy"), kw(sid, "fast"), kw(sid, "wild"), kw(sid, "moving"), kw(sid, "floods")
    pop_text(ctx, "A RIVER =", CX, 320, 84, t, 0.1, WHITE)
    pop_text(ctx, "PURE ENERGY", CX, 430, 96, t, en - 0.15, YEL)
    flood = eio(prog(t, fl - 0.35, 0.7))
    speed = 1 + 1.5 * prog(t, fa, 0.5)
    river(ctx, 960, 130, t, prog(t, 0.1, 0.4), wig=20 + 40 * flood, top_lift=260 * flood, bot_lift=300 * flood, speed=speed)
    # zooming droplets
    for i in range(4):
        st = 0.3 + i * 0.25
        s = eback(prog(t, st, 0.35))
        x = ((t * 220 * speed + i * 300) % (W + 300)) - 150
        y = 940 + (i % 2) * 60 - abs(math.sin(t * 6 + i)) * 40 - flood * (120 + i * 60)
        droplet(ctx, x, y, 60 * s, t, "wow" if t > fl else "happy", look=(1, 0), seed=i)
    tag(ctx, 230, 680, "FAST", prog(t, fa - 0.1, 0.3), -0.12, PINK)
    tag(ctx, CX, 640, "WILD", prog(t, wi - 0.1, 0.3), 0.08, ORANGE)
    tag(ctx, 840, 690, "MOVING", prog(t, mo - 0.1, 0.3), -0.06, TEAL)
    if t > fl - 0.3:
        pill(ctx, CX, 1440, 640, 140, DARK, 0.8 * prog(t, fl - 0.3, 0.2))
        pop_text(ctx, "FLOOD!", CX, 1440, 90, t, fl - 0.3, (0.55, 0.8, 1), stroke=0)

# ---- bank ----
def s_bank(ctx, t, D):
    sid = "bank"
    fi, st_, sh = kw(sid, "fight"), kw(sid, "still"), kw(sid, "shape")
    pop_text(ctx, "THE BANK", CX, 320, 110, t, 0.05, GREEN)
    # banks slide in
    p = eio(prog(t, 0.1, 0.6))
    curve = 90 * eio(prog(t, sh - 0.3, 0.8))
    river(ctx, 980, 130, t, 1, wig=lerp(40, 10, p), curve=curve, top_lift=(1 - p) * 120, bot_lift=(1 - p) * 120)
    # bank masses following the curve
    for side in (-1, 1):
        ctx.new_path()
        n = 30
        for i in range(n + 1):
            x = -40 + (W + 80) * i / n
            c = curve * math.sin(x / W * 2 * math.pi)
            edge = 980 + c + side * (150 + (1 - p) * 500)
            (ctx.move_to if i == 0 else ctx.line_to)(x, edge)
        far = 620 if side < 0 else 1360
        far = far + side * (1 - p) * 500
        ctx.line_to(W + 40, far); ctx.line_to(-40, far); ctx.close_path()
        ctx.set_source_rgba(0.3, 0.72, 0.42, 1); ctx.fill()
    # calm bank buddy sitting on top bank
    by = 760 + 40 * math.sin(0 / W)
    s = eback(prog(t, 0.5, 0.4))
    blobby(ctx, 280, 720, 90 * s, t, GRASS, "happy", look=(0.6, 0.6), sleepy=(t > st_ and t < st_ + 1.2))
    if t > fi - 0.2:
        tag(ctx, 760, 690, "NO FIGHT", prog(t, fi - 0.1, 0.3), 0.06, PINK, size=44)
        cross(ctx, 760, 690, 300, 0)
    tag(ctx, 280, 560, "STILL", prog(t, st_ - 0.1, 0.3), -0.08, WHITE, size=46)
    # droplets flowing happily along the curve
    for i in range(3):
        x = ((t * 200 + i * 360) % (W + 200)) - 100
        y = 980 + curve * math.sin(x / W * 2 * math.pi) - 20 - abs(math.sin(t * 5 + i)) * 20
        droplet(ctx, x, y, 55 * eback(prog(t, 0.6 + i * 0.2, 0.3)), t, "happy", seed=i)
    if t > sh - 0.3:
        pill(ctx, CX, 1460, 760, 140, DARK, 0.8 * prog(t, sh - 0.3, 0.2))
        pop_text(ctx, "IT GIVES SHAPE", CX, 1460, 72, t, sh - 0.3, YEL, stroke=0)

# ---- mind ----
def s_mind(ctx, t, D):
    sid = "mind"
    mi, th, fe, ru, ca, wa = kw(sid, "mind"), kw(sid, "thoughts"), kw(sid, "feelings"), kw(sid, "rush"), kw(sid, "calm"), kw(sid, "watching")
    pop_text(ctx, "YOUR MIND", CX, 320, 110, t, mi - 0.2, WHITE)
    pop_text(ctx, "WORKS THE SAME", CX, 440, 64, t, mi + 0.2, (0.7, 0.75, 1))
    # big head outline
    hs = eback(prog(t, 0.1, 0.5))
    hx, hy = CX, 1000
    if hs > 0:
        ctx.save(); ctx.translate(hx, hy); ctx.scale(hs, hs)
        ctx.arc(0, 0, 420, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 0.07); ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.5); ctx.set_line_width(10); ctx.set_dash([28, 20], t * 30); ctx.stroke(); ctx.set_dash([])
        ctx.restore()
    # river inside the head
    ctx.save(); ctx.arc(hx, hy, 415 * hs, 0, 2 * math.pi); ctx.clip()
    river(ctx, 1080, 90, t, prog(t, th - 0.4, 0.4), wig=14, curve=40, speed=1.6)
    bank_strip(ctx, 1190, 1450, prog(t, ca - 0.4, 0.4))
    ctx.restore()
    labels = [("WORRY", BLUE, th), ("JOY", YEL, th + 0.3), ("ANGER", (1, 0.45, 0.4), fe), ("HOPE", PINK, fe + 0.35)]
    for i, (lab, col, st) in enumerate(labels):
        if t < st - 0.1: continue
        q = (t * 0.16 + i * 0.25) % 1.0
        x = lerp(hx - 380, hx + 380, q)
        y = 1060 - abs(math.sin(t * 4 + i)) * 30 - (i % 2) * 40
        a = prog(t, st - 0.1, 0.25) * (1 - prog(q, 0.88, 0.12)) * prog(q, 0, 0.08)
        droplet(ctx, x, y, 48 * a, t, "happy", look=(1, 0), color=col, seed=i)
        text(ctx, lab, x, y - 110, 40, col, alpha=a, stroke=8)
    # YOU, the calm bank
    if t > ca - 0.4:
        s = eback(prog(t, ca - 0.4, 0.4))
        look = (math.sin(t * 1.6), -0.4) if t > wa - 0.3 else (0, -0.2)
        blobby(ctx, hx, 1270, 85 * s, t, GRASS, "happy", look=look, glow=0.6 * prog(t, ca, 0.4))
        tag(ctx, hx + 200, 1270, "YOU", prog(t, ca - 0.1, 0.3), 0.1, YEL, size=44)
    if t > ru - 0.2:
        for i in range(3):
            sparkle(ctx, hx - 330 + i * 330, 700 + math.sin(t * 3 + i) * 15, 30 * prog(t, ru - 0.2 + i * 0.1, 0.3), WHITE, 0.7)

# ---- grow ----
def s_grow(ctx, t, D):
    sid = "grow"
    bl, dr, gu, gr = kw(sid, "block"), kw(sid, "drown"), kw(sid, "guide"), kw(sid, "grow")
    # row 1: block (wall), row 2: drown, row 3: guide (check + flowers)
    # BLOCK
    y1 = 470
    a1 = prog(t, bl - 0.3, 0.3)
    tag(ctx, 250, y1, "BLOCK", a1, -0.05, (0.7, 0.75, 1), size=52)
    wall(ctx, 700, y1 + 90, 180, 170, prog(t, bl - 0.1, 0.4))
    droplet(ctx, 560, y1 + 40, 55 * eback(a1), t, "sad", look=(1, 0), seed=1)
    cross(ctx, 250, y1, 300, eio(prog(t, bl + 0.6, 0.3)))
    # DROWN
    y2 = 790
    a2 = prog(t, dr - 0.3, 0.3)
    tag(ctx, 250, y2, "DROWN", a2, 0.05, (0.7, 0.75, 1), size=52)
    if a2 > 0:
        lvl = lerp(y2 + 110, y2 - 60, eio(prog(t, dr, 0.8)))
        blobby(ctx, 710, y2 - 10, 70 * eback(a2), t, LILAC, "wow" if t > dr + 0.3 else "happy", look=(0, -0.5))
        ctx.save(); rrect(ctx, 520, y2 - 150, 380, 270, 40); ctx.clip()
        ctx.new_path(); ctx.move_to(500, y2 + 200)
        for i in range(21):
            xx = 500 + i * 21; ctx.line_to(xx, lvl + 14 * math.sin(xx * 0.03 + t * 5))
        ctx.line_to(920, y2 + 200); ctx.close_path(); ctx.set_source_rgba(*DEEPW, 0.85); ctx.fill()
        ctx.restore()
        rrect(ctx, 520, y2 - 150, 380, 270, 40); ctx.set_source_rgba(1, 1, 1, 0.35 * a2); ctx.set_line_width(6); ctx.stroke()
        if t > dr + 0.3:
            for i in range(3):
                circle(ctx, 680 + i * 30, lvl - 30 - ((t * 120 + i * 40) % 90), 8, WHITE, 0.6)
    cross(ctx, 250, y2, 300, eio(prog(t, dr + 0.6, 0.3)))
    # GUIDE
    y3 = 1150
    a3 = prog(t, gu - 0.25, 0.3)
    if a3 > 0:
        river(ctx, y3 + 120, 60, t, a3, wig=8, curve=25)
        bank_strip(ctx, y3 + 190, y3 + 330, a3)
    tag(ctx, 250, y3, "GUIDE", a3, -0.04, GREEN, size=60)
    check(ctx, 470, y3, 90, prog(t, gu + 0.1, 0.4))
    cols = [PINK, YEL, LILAC, ORANGE, TEAL, PINK]
    for i in range(6):
        flower(ctx, 120 + i * 170, y3 + 270, 85 * eback(prog(t, gr - 0.5 + i * 0.1, 0.35)), t, cols[i], seed=i)
    if t > gr - 0.3:
        for i in range(5):
            sparkle(ctx, 140 + i * 200, y3 - 60 + math.sin(t * 3 + i) * 20, 35 * prog(t, gr - 0.3 + i * 0.08, 0.3), YEL)

# ---- end ----
def s_end(ctx, t, D):
    sid = "end"
    ba, fo = kw(sid, "bank"), kw(sid, "follow")
    pop_text(ctx, "BE THE", CX, 340, 100, t, 0.05, WHITE)
    pop_text(ctx, "BANK", CX, 480, 150, t, ba - 0.15, GREEN)
    bank_strip(ctx, 820, 900, prog(t, 0.1, 0.3))
    river(ctx, 990, 90, t, prog(t, 0.1, 0.3), wig=10, curve=30)
    bank_strip(ctx, 1080, 1250, prog(t, 0.1, 0.3))
    blobby(ctx, 300, 780, 80 * eback(prog(t, 0.2, 0.4)), t, GRASS, "happy", look=(0.5, 0.6))
    for i in range(3):
        x = ((t * 200 + i * 380) % (W + 200)) - 100
        droplet(ctx, x, 975 + 30 * math.sin(x / W * 2 * math.pi) - abs(math.sin(t * 5 + i)) * 20, 50 * eback(prog(t, 0.3 + i * 0.15, 0.3)), t, seed=i)
    cols = [PINK, YEL, LILAC, ORANGE, TEAL]
    for i in range(5):
        flower(ctx, 560 + i * 110, 870, 70 * eback(prog(t, 0.4 + i * 0.12, 0.35)), t, cols[i], seed=i)
        flower(ctx, 130 + i * 200, 1230, 80 * eback(prog(t, 0.6 + i * 0.12, 0.35)), t, cols[(i + 2) % 5], seed=i + 5)
    if t >= fo - 0.1:
        pul = 1 + 0.05 * math.sin(t * 8)
        ctx.save(); ctx.translate(CX, 1420); ctx.scale(pul, pul); ctx.translate(-CX, -1420)
        pill(ctx, CX, 1420, 880, 130, (1, 0.25, 0.35), eback(prog(t, fo - 0.1, 0.3)))
        pop_text(ctx, "FOLLOW @thought.snackss", CX, 1420, 52, t, fo - 0.1, WHITE, stroke=0)
        ctx.restore()

SCENES = {"hook": s_hook, "river": s_river, "bank": s_bank, "mind": s_mind, "grow": s_grow, "end": s_end}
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
