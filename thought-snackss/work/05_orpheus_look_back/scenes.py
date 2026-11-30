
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
