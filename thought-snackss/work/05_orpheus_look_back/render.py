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


# ---- shared bits for "Would you look back?" (Orpheus) ----
GOLD = (1.0, 0.78, 0.35)
GHOST = (0.75, 0.85, 1.0)

def walker(ctx, x, y, r, t, color, look=(1, 0), mood="happy", alpha=1, walking=True, seed=0, glow=0):
    bob = abs(math.sin(t * 7 + seed)) * 14 if walking else 0
    # little feet
    if alpha > 0:
        for sg in (-1, 1):
            ph = math.sin(t * 7 + seed + (0 if sg < 0 else math.pi)) if walking else 0
            ctx.save(); ctx.translate(x + sg * r * 0.38 + ph * 10, y + r * 0.92); ctx.scale(1, 0.55)
            ctx.arc(0, 0, r * 0.2, 0, 2 * math.pi); ctx.restore()
            ctx.set_source_rgba(*color, alpha); ctx.fill()
    blobby(ctx, x, y - bob, r, t, color, mood, look=look, seed=seed, alpha=alpha, glow=glow)

def lyre(ctx, x, y, s, t, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.rotate(math.sin(t * 3) * 0.08); ctx.scale(s / 100, s / 100)
    ctx.set_source_rgba(*GOLD, alpha); ctx.set_line_width(12); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-30, 40); ctx.curve_to(-70, 0, -50, -50, -30, -60); ctx.stroke()
    ctx.move_to(30, 40); ctx.curve_to(70, 0, 50, -50, 30, -60); ctx.stroke()
    ctx.move_to(-38, -42); ctx.line_to(38, -42); ctx.stroke()
    ctx.move_to(-34, 40); ctx.line_to(34, 40); ctx.stroke()
    ctx.set_line_width(3); ctx.set_source_rgba(1, 1, 1, 0.8 * alpha)
    for i in range(4):
        xx = -18 + i * 12
        ctx.move_to(xx, -42); ctx.line_to(xx, 40); ctx.stroke()
    ctx.restore()

def note(ctx, x, y, s, color=YEL, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.save(); ctx.translate(-10, 30); ctx.rotate(-0.4); ctx.scale(1, 0.7); ctx.arc(0, 0, 22, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(*color, alpha); ctx.fill()
    ctx.set_line_width(8); ctx.move_to(10, 26); ctx.line_to(10, -50); ctx.stroke()
    ctx.move_to(10, -50); ctx.curve_to(30, -40, 40, -20, 30, -5); ctx.stroke()
    ctx.restore()

def doorway(ctx, x, y, w, h, t, alpha=1):
    rg = cairo.RadialGradient(x, y, 20, x, y, w * 1.6)
    rg.add_color_stop_rgba(0, 1, 0.95, 0.7, 0.55 * alpha); rg.add_color_stop_rgba(1, 1, 0.9, 0.5, 0)
    ctx.set_source(rg); ctx.arc(x, y, w * 1.6, 0, 2 * math.pi); ctx.fill()
    ctx.new_path()
    ctx.move_to(x - w / 2, y + h / 2); ctx.line_to(x - w / 2, y - h / 2 + w / 2)
    ctx.arc(x, y - h / 2 + w / 2, w / 2, math.pi, 2 * math.pi)
    ctx.line_to(x + w / 2, y + h / 2); ctx.close_path()
    ctx.set_source_rgba(1, 0.95, 0.75, alpha); ctx.fill()
    for i in range(5):
        a = t * 1.2 + i * 1.3
        circle(ctx, x + math.cos(a) * w * 0.9, y + math.sin(a * 1.3) * h * 0.5, 6, YEL, 0.6 * alpha)

def cave(ctx, alpha):
    if alpha <= 0: return
    ctx.set_source_rgba(0.03, 0.02, 0.08, 0.85 * alpha)
    ctx.move_to(0, 640)
    for i in range(13):
        ctx.line_to(i * 90, 640 + (40 if i % 2 else -10) + (i % 3) * 25)
    ctx.line_to(W, 560); ctx.line_to(W, 560); ctx.line_to(W, 0); ctx.line_to(0, 0); ctx.close_path(); ctx.fill()
    ctx.move_to(0, 1330)
    for i in range(13):
        ctx.line_to(i * 90, 1330 - (40 if i % 2 else 0) - (i % 3) * 20)
    ctx.line_to(W, 1330); ctx.line_to(W, 1500); ctx.line_to(0, 1500); ctx.close_path(); ctx.fill()

def sparkle(ctx, x, y, s, color=YEL, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.move_to(0, -50); ctx.curve_to(6, -6, 6, -6, 50, 0); ctx.curve_to(6, 6, 6, 6, 0, 50)
    ctx.curve_to(-6, 6, -6, 6, -50, 0); ctx.curve_to(-6, -6, -6, -6, 0, -50); ctx.close_path()
    ctx.set_source_rgba(*color, alpha); ctx.fill(); ctx.restore()

def photo(ctx, x, y, s, rot, t, alpha=1):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s / 100, s / 100)
    rrect(ctx, -80, -95, 160, 190, 10); ctx.set_source_rgba(*CREAM, alpha); ctx.fill()
    ctx.rectangle(-66, -80, 132, 120); ctx.set_source_rgba(0.45, 0.7, 0.95, alpha); ctx.fill()
    circle(ctx, 30, -55, 14, YEL, alpha)
    ctx.move_to(-66, 40); ctx.line_to(-20, -10); ctx.line_to(20, 40); ctx.close_path(); ctx.set_source_rgba(0.3, 0.7, 0.45, alpha); ctx.fill()
    circle(ctx, -10, 10, 14, PINK, alpha); circle(ctx, 18, 14, 12, YEL, alpha)
    ctx.restore()

def cross(ctx, x, y, w, p, color=(1, 0.35, 0.4)):
    if p <= 0: return
    ctx.set_source_rgba(*color, 1); ctx.set_line_width(14); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x - w / 2, y); ctx.line_to(x - w / 2 + w * p, y); ctx.stroke()

# ---- hook ----
def s_hook(ctx, t, D):
    sid = "hook"
    wl = kw(sid, "would"); lb = kw(sid, "back")
    pop_text(ctx, "WOULD YOU", CX, 360, 110, t, 0.1, WHITE)
    pop_text(ctx, "LOOK BACK?", CX, 480, 120, t, wl, YEL)
    # path
    a = prog(t, 0.1, 0.4)
    ctx.set_source_rgba(1, 1, 1, 0.15 * a); ctx.set_line_width(110); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(120, 1150); ctx.line_to(960, 1150); ctx.stroke()
    ctx.set_source_rgba(*YEL, 0.5 * a); ctx.set_line_width(8); ctx.set_dash([30, 30], -t * 120)
    ctx.move_to(120, 1150); ctx.line_to(960, 1150); ctx.stroke(); ctx.set_dash([])
    doorway(ctx, 930, 1010, 150, 260, t, a)
    turned = t > lb - 0.2
    wx = 560 + min(t, lb) * 40
    walker(ctx, wx, 1050, 115 * eback(prog(t, 0.15, 0.4)), t, YEL, look=(-1, 0) if turned else (1, 0),
           mood="wow" if turned else "happy", walking=not turned)
    # ghostly friend behind
    ga = 0.55 * prog(t, 0.6, 0.4) * (0.7 + 0.3 * math.sin(t * 4))
    walker(ctx, wx - 330, 1060, 90, t, GHOST, look=(1, 0), alpha=ga, seed=1.5)
    if turned:
        sc = eback(prog(t, lb - 0.2, 0.3))
        text(ctx, "?", wx - 40, 860, 120, PINK, scale=sc, stroke=10, rot=-0.2)
        # curved arrow pointing back
        ctx.set_source_rgba(*PINK, sc); ctx.set_line_width(14); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc_negative(wx - 160, 900, 90, -0.2, math.pi + 0.3); ctx.stroke()

# ---- myth ----
def s_myth(ctx, t, D):
    sid = "myth"
    gr, orp, lv, und, ru = kw(sid, "greek"), kw(sid, "orpheus"), kw(sid, "love"), kw(sid, "underworld"), kw(sid, "rule")
    cave(ctx, prog(t, und - 0.3, 0.6))
    pop_text(ctx, "AN OLD GREEK MYTH", CX, 330, 78, t, gr - 0.2, YEL)
    if t > und:
        pop_text(ctx, "UNDERWORLD", CX, 470, 64, t, und, (0.7, 0.75, 1), end=ru - 0.3)
    walking = t > und - 0.3
    adv = eio(prog(t, und - 0.3, 3.5)) * 110
    ox = 590 + adv
    doorway(ctx, 960, 960, 120, 230, t, prog(t, und, 0.5))
    if t > orp - 0.25:
        walker(ctx, ox, 1050, 110 * eback(prog(t, orp - 0.25, 0.35)), t, YEL, look=(1, 0), walking=walking)
        lyre(ctx, ox + 120, 1090, 70, t)
        for i in range(4):
            q = ((t * 0.6) + i / 4) % 1
            note(ctx, ox + 60 + math.sin(q * 6 + i) * 50, 920 - q * 260, 40, [YEL, PINK, TEAL, WHITE][i], (1 - q) * prog(t, orp, 0.3))
        pop_text(ctx, "ORPHEUS", ox, 1260, 54, t, orp, YEL, stroke=8, end=ru - 0.2)
    if t > lv - 0.2:
        ex = ox - 330
        walker(ctx, ex, 1065, 92 * eback(prog(t, lv - 0.2, 0.35)), t, PINK, look=(1, 0), walking=walking, seed=1.3)
        heart(ctx, (ex + ox) / 2, 880 + math.sin(t * 5) * 10, 70 * eback(prog(t, lv, 0.3)), PINK)
    if t > ru - 0.2:
        p = prog(t, ru - 0.2, 0.2)
        pill(ctx, CX, 1440, 900, 150, (1, 0.3, 0.4), 0.95 * p)
        pop_text(ctx, "RULE: DON'T LOOK BACK", CX, 1440, 66, t, ru - 0.2, WHITE, stroke=0)

# ---- turn ----
def s_turn(ctx, t, D):
    sid = "turn"
    ex, tu, ch, go = kw(sid, "exit"), kw(sid, "turns"), kw(sid, "check"), kw(sid, "gone")
    cave(ctx, 1 - prog(t, ex, 0.8) * 0.6)
    doorway(ctx, 930, 950, 160, 320, t, 1)
    pop_text(ctx, "SO CLOSE...", CX, 360, 90, t, ex - 0.1, YEL, end=go - 0.2)
    turned = t > tu - 0.1
    ox = 640
    rot = 0.0
    walker(ctx, ox, 1050, 115, t, YEL, look=(-1, 0) if turned else (1, 0), mood="wow" if t > go - 0.1 else "happy", walking=not turned)
    # Eurydice behind: fades into sparkles when gone
    fade = 1 - prog(t, go - 0.1, 0.25)
    exx = 330
    if fade > 0.4:
        walker(ctx, exx, 1065, 95, t, PINK, look=(1, 0), alpha=fade, walking=not turned, seed=1.3)
    if t > go - 0.1:
        q = prog(t, go - 0.1, 1.4)
        random.seed(5)
        for i in range(14):
            a = random.uniform(0, 2 * math.pi); d = random.uniform(40, 180)
            sparkle(ctx, exx + math.cos(a) * d * (0.4 + q), 1060 + math.sin(a) * d * (0.4 + q) - q * 200, 40 * (1 - q) + 5,
                    random.choice([PINK, YEL, WHITE]), 1 - q)
        pop_text(ctx, "GONE.", CX, 1430, 110, t, go, PINK)
    if turned and t < go:
        sc = eback(prog(t, tu - 0.1, 0.3))
        text(ctx, "!", ox - 20, 860, 120, YEL, scale=sc, stroke=10)
    if t > ch - 0.2 and t < go - 0.2:
        p = prog(t, ch - 0.2, 0.2)
        pill(ctx, CX, 1430, 820, 140, DARK, 0.8 * p)
        pop_text(ctx, "JUST TO CHECK...", CX, 1430, 70, t, ch - 0.2, WHITE, stroke=0)

# ---- us ----
def s_us(ctx, t, D):
    sid = "us"
    bl, al, ph, so, ho = kw(sid, "blame"), kw(sid, "all"), kw(sid, "photos"), kw(sid, "songs"), kw(sid, "house")
    pop_text(ctx, "WE BLAME HIM", CX, 330, 92, t, bl - 0.2, WHITE)
    cross(ctx, CX, 330, 720, eio(prog(t, al - 0.3, 0.4)))
    pop_text(ctx, "BUT WE ALL DO IT", CX, 460, 80, t, al - 0.1, YEL)
    # finger-pointing crowd turns into looking-back crowd
    cols = [TEAL, PINK, BLUE, GREEN]
    for i, c in enumerate(cols):
        x = 210 + i * 220
        s = eback(prog(t, 0.2 + i * 0.1, 0.35))
        if s > 0:
            lk = (-1, -0.3) if t > al else (0, 0)
            md = "happy" if t > al else "sad"
            walker(ctx, x, 1300, 70 * s, t, c, look=lk, mood=md, walking=False, seed=i)
    # memory items pop above
    items = [(ph, 250), (so, 540), (ho, 830)]
    for k, (st, x) in enumerate(items):
        if t > st - 0.15:
            s = eback(prog(t, st - 0.15, 0.35))
            y = 880 + math.sin(t * 2.5 + k) * 15
            rg = cairo.RadialGradient(x, y, 10, x, y, 190); rg.add_color_stop_rgba(0, *YEL, 0.25 * s); rg.add_color_stop_rgba(1, *YEL, 0)
            ctx.set_source(rg); ctx.arc(x, y, 190, 0, 2 * math.pi); ctx.fill()
            if k == 0:
                photo(ctx, x, y, 120 * s, -0.12 + math.sin(t * 2) * 0.05, t)
            elif k == 1:
                note(ctx, x - 30, y, 140 * s, PINK); note(ctx, x + 50, y - 40, 100 * s, TEAL)
            else:
                house(ctx, x, y + 20, 230 * s)
            pop_text(ctx, ["PHOTOS", "SONGS", "HOME"][k], x, y + 170, 50, t, st, [BLUE, PINK, GREEN][k], stroke=8)

# ---- love ----
def s_love(ctx, t, D):
    sid = "love"
    wk, lo, en, la = kw(sid, "weakness"), kw(sid, "loved"), kw(sid, "enough"), kw(sid, "last")
    pop_text(ctx, "WEAKNESS?", CX, 380, 110, t, wk - 0.3, (0.7, 0.75, 1))
    cross(ctx, CX, 380, 640, eio(prog(t, wk + 0.4, 0.4)))
    # big heart grows on "loved"
    if t > lo - 0.2:
        s = eback(prog(t, lo - 0.2, 0.45)) * (1 + 0.06 * math.sin(t * 7))
        rg = cairo.RadialGradient(CX, 960, 30, CX, 960, 420); rg.add_color_stop_rgba(0, *PINK, 0.4); rg.add_color_stop_rgba(1, *PINK, 0)
        ctx.set_source(rg); ctx.arc(CX, 960, 420, 0, 2 * math.pi); ctx.fill()
        heart(ctx, CX, 1000, 520 * s, PINK)
        face(ctx, CX, 950, 120 * s, t, "happy")
        pop_text(ctx, "IT'S LOVE", CX, 560, 100, t, lo, PINK)
        for i in range(6):
            q = ((t * 0.5) + i / 6) % 1
            a = i / 6 * 2 * math.pi
            heart(ctx, CX + math.cos(a) * (280 + q * 160), 980 + math.sin(a) * (240 + q * 140), 60 * (1 - q), YEL if i % 2 else PINK, (1 - q))
    else:
        # small blob looking back over shoulder
        walker(ctx, CX, 1050, 120 * eback(prog(t, 0.1, 0.4)), t, YEL, look=(-1, -0.2), mood="sad", walking=False)
    if t > la - 0.3:
        p = prog(t, la - 0.3, 0.2)
        pill(ctx, CX, 1440, 820, 140, DARK, 0.8 * p)
        pop_text(ctx, "ONE LAST LOOK", CX, 1440, 76, t, la - 0.3, YEL, stroke=0)

# ---- end ----
def s_end(ctx, t, D):
    sid = "end"
    kp, lb, fl = kw(sid, "keep"), kw(sid, "back"), kw(sid, "follow")
    pop_text(ctx, "KEEP WALKING", CX, 340, 104, t, kp - 0.1, WHITE)
    pop_text(ctx, "& LOOK BACK SOMETIMES", CX, 460, 70, t, lb - 0.2, YEL)
    # path forward to sunrise
    a = prog(t, 0.1, 0.4)
    ctx.set_source_rgba(1, 1, 1, 0.15 * a); ctx.set_line_width(110); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(100, 1150); ctx.line_to(980, 1150); ctx.stroke()
    doorway(ctx, 940, 1010, 140, 250, t, a)
    lookback = (math.sin((t - lb) * 3) > 0.3) and t > lb
    walker(ctx, 470 + t * 25, 1050, 115 * eback(prog(t, 0.1, 0.4)), t, YEL, look=(-1, 0) if lookback else (1, 0))
    # warm memories trailing behind
    for i in range(5):
        x = 330 - i * 60 + t * 25
        heart(ctx, x, 950 + math.sin(t * 3 + i) * 20, 50 * eback(prog(t, 0.4 + i * 0.15, 0.3)), [PINK, YEL][i % 2], 0.85)
    if t >= fl - 0.1:
        pul = 1 + 0.05 * math.sin(t * 8)
        ctx.save(); ctx.translate(CX, 1420); ctx.scale(pul, pul); ctx.translate(-CX, -1420)
        pill(ctx, CX, 1420, 880, 130, (1, 0.25, 0.35), eback(prog(t, fl - 0.1, 0.3)))
        pop_text(ctx, "FOLLOW @thought.snackss", CX, 1420, 52, t, fl - 0.1, WHITE, stroke=0)
        ctx.restore()

SCENES = {"hook": s_hook, "myth": s_myth, "turn": s_turn, "us": s_us, "love": s_love, "end": s_end}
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
