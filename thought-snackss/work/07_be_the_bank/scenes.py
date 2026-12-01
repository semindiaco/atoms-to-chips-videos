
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
