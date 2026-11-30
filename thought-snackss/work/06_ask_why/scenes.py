
# ---- shared bits for "Keep asking why ----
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

LILAC = (0.8, 0.6, 1.0)

def horns(ctx, x, y, r, p, color=(1, 0.3, 0.35)):
    if p <= 0: return
    for sg in (-1, 1):
        ctx.save(); ctx.translate(x + sg * r * 0.45, y - r * 0.82); ctx.scale(p, p)
        ctx.move_to(-r * 0.16, 0); ctx.curve_to(-r * 0.1, -r * 0.3, sg * r * 0.2, -r * 0.42, sg * r * 0.22, -r * 0.45)
        ctx.curve_to(sg * r * 0.1, -r * 0.25, r * 0.16, -r * 0.1, r * 0.16, 0); ctx.close_path()
        ctx.set_source_rgb(*color); ctx.fill(); ctx.restore()

def qbubble(ctx, x, y, s, t, color=WHITE, label="?", alpha=1):
    if s <= 0: return
    ctx.save(); ctx.translate(x, y + math.sin(t * 3) * 8); ctx.scale(s / 100, s / 100)
    R = 60 if len(label) < 2 else 82
    circle(ctx, 0, 0, R, color, alpha)
    ctx.move_to(-30, 40); ctx.line_to(-55, 80); ctx.line_to(0, 55); ctx.close_path(); ctx.set_source_rgba(*color, alpha); ctx.fill()
    ctx.restore()
    text(ctx, label, x, y + math.sin(t * 3) * 8, 70 * s / 100 if len(label) < 2 else 40 * s / 100, PINK, alpha=alpha, stroke=0)

def tag(ctx, x, y, label, p, rot, color=YEL):
    if p <= 0: return
    font(ctx, 50); w = ctx.text_extents(label).x_advance + 60
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(eback(p), eback(p))
    rrect(ctx, -w / 2, -45, w, 90, 12); ctx.set_source_rgb(*color); ctx.fill()
    ctx.restore()
    text(ctx, label, x, y, 50, DARK, scale=eback(p), rot=rot, stroke=0)

def scroll(ctx, x, y, s, alpha=1):
    if s <= 0.5: return
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    rrect(ctx, -90, -110, 180, 220, 10); ctx.set_source_rgba(*CREAM, alpha); ctx.fill()
    for yy in (-110, 110):
        pill(ctx, 0, yy, 220, 36, (0.75, 0.55, 0.35), alpha)
    ctx.set_source_rgba(0.5, 0.4, 0.3, alpha); ctx.set_line_width(8)
    for i in range(5):
        ctx.move_to(-60, -65 + i * 32); ctx.line_to(60 - (i % 2) * 30, -65 + i * 32); ctx.stroke()
    ctx.restore()

def bulb(ctx, x, y, s, t, alpha=1):
    rg = cairo.RadialGradient(x, y, s * 0.3, x, y, s * 2.2)
    rg.add_color_stop_rgba(0, *YEL, 0.45 * alpha); rg.add_color_stop_rgba(1, *YEL, 0)
    ctx.set_source(rg); ctx.arc(x, y, s * 2.2, 0, 2 * math.pi); ctx.fill()
    circle(ctx, x, y, s, YEL, alpha)
    ctx.rectangle(x - s * 0.4, y + s * 0.8, s * 0.8, s * 0.45); ctx.set_source_rgba(0.7, 0.7, 0.78, alpha); ctx.fill()
    if alpha > 0.5: face(ctx, x, y - s * 0.05, s * 0.7, t, "happy")

def stormcloud(ctx, x, y, s, t, alpha=1):
    cloud(ctx, x, y, s, alpha, (0.45, 0.47, 0.6))

def cloud(ctx, x, y, s, alpha, color=(0.85, 0.85, 0.95)):
    for dx, dy, r in ((-0.6, 0.1, 0.45), (-0.15, -0.2, 0.6), (0.4, 0, 0.5), (0.0, 0.2, 0.5)):
        circle(ctx, x + dx * s, y + dy * s, r * s, color, alpha)

def wheat(ctx, x, y, h, wilt, alpha=1):
    ctx.set_source_rgba(lerp(0.95, 0.55, wilt), lerp(0.8, 0.45, wilt), lerp(0.3, 0.25, wilt), alpha)
    ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    tx, ty = x + wilt * 50, y - h * (1 - 0.45 * wilt)
    ctx.move_to(x, y); ctx.curve_to(x, y - h * 0.6, tx, ty + 30, tx, ty); ctx.stroke()
    for i in range(4):
        ctx.save(); ctx.translate(tx - wilt * i * 8, ty + i * 16); ctx.scale(1, 0.55); ctx.arc(0, 0, 13, 0, 2 * math.pi); ctx.restore(); ctx.fill()

# ---- hook ----
def s_hook(ctx, t, D):
    sid = "hook"
    cu, wi = kw(sid, "curious"), kw(sid, "wicked")
    pop_text(ctx, "CURIOUS", CX, 340, 120, t, 0.1, YEL)
    pop_text(ctx, "= WICKED?", CX, 470, 110, t, wi - 0.15, PINK)
    r = 140 * eback(prog(t, 0.15, 0.4))
    walker(ctx, CX, 1060, r, t, LILAC, look=(0.5, -0.6), mood="wow" if t > wi else "happy", walking=False)
    horns(ctx, CX, 1060 - abs(math.sin(t * 7)) * 0, 140, eback(prog(t, wi, 0.35)))
    for i in range(3):
        st = cu - 0.2 + i * 0.25
        qbubble(ctx, CX + [-280, 270, 330][i], [860, 800, 1120][i], 70 * eback(prog(t, st, 0.35)), t + i)
    if t > wi:
        # pointing grey crowd
        for i, x in enumerate((160, 920)):
            s = eback(prog(t, wi + i * 0.1, 0.35))
            walker(ctx, x, 1340, 70 * s, t, (0.55, 0.58, 0.7), look=(1 if x < CX else -1, -0.5), mood="sad", walking=False, seed=i)

# ---- pattern ----
def s_pattern(ctx, t, D):
    sid = "pattern"
    ce, la, pa, wh, pu = kw(sid, "centuries"), kw(sid, "laws"), kw(sid, "pattern"), kw(sid, "why"), kw(sid, "pushed")
    pop_text(ctx, "THE SAME OLD PATTERN", CX, 340, 76, t, pa - 0.3, YEL)
    scroll(ctx, 300, 660, 100 * eback(prog(t, ce - 0.1, 0.35)) * (1 - prog(t, wh - 0.6, 0.3)))
    scroll(ctx, 780, 660, 100 * eback(prog(t, la - 0.1, 0.35)) * (1 - prog(t, wh - 0.6, 0.3)))
    # circle of grey blobs
    cx, cy = CX, 1080
    n = 6
    for i in range(n):
        a = i / n * 2 * math.pi + 0.5
        s = eback(prog(t, 0.6 + i * 0.12, 0.3))
        walker(ctx, cx + math.cos(a) * 260, cy + math.sin(a) * 170, 62 * s, t, (0.55, 0.58, 0.7), look=(-math.cos(a), -math.sin(a)),
               mood="sad" if t > wh else "happy", walking=False, seed=i)
    push = eio(prog(t, pu, 0.8))
    if t > wh - 0.6:
        bx = lerp(cx, 960, push); by = lerp(cy, 1330, push)
        walker(ctx, bx, by, 75 * eback(prog(t, wh - 0.6, 0.35)), t, LILAC, look=(-1, -0.4), mood="sad" if t > pu else "happy", walking=False, seed=3)
        qbubble(ctx, bx - 110, by - 150, 75 * eback(prog(t, wh - 0.1, 0.3)) * (1 - push), t, label="WHY?")
    if t > pu:
        pill(ctx, CX, 1440, 760, 140, DARK, 0.8 * prog(t, pu, 0.2))
        pop_text(ctx, "PUSHED OUT", CX, 1440, 80, t, pu, PINK, stroke=0)

# ---- hunt ----
def s_hunt(ctx, t, D):
    sid = "hunt"
    wh, bl, ha, si, di = kw(sid, "witch"), kw(sid, "blamed"), kw(sid, "harvests"), kw(sid, "sickness"), kw(sid, "different")
    pop_text(ctx, "WITCH HUNTS", CX, 330, 104, t, wh - 0.2, YEL)
    pop_text(ctx, "OLD EUROPE", CX, 440, 56, t, wh + 0.2, (0.7, 0.75, 1))
    # storm clouds + rain
    ca = prog(t, ha - 0.4, 0.4)
    for i, x in enumerate((250, 560, 860)):
        stormcloud(ctx, x + math.sin(t + i) * 15, 640, 110, t, ca)
        if ca > 0: rain(ctx, x, 700, 160, t + i * 0.3, ca * 0.7, n=5)
    gy = 1000
    ctx.rectangle(90, gy, W - 180, 26); ctx.set_source_rgba(0.45, 0.3, 0.18, prog(t, 0.2, 0.3)); ctx.fill()
    wilt = eio(prog(t, ha, 0.8))
    for i in range(9):
        wheat(ctx, 140 + i * 100, gy, 130, wilt, prog(t, 0.3 + i * 0.05, 0.3))
    # blamed women
    if t > bl - 0.3:
        cols = [LILAC, PINK, TEAL]
        for i, c in enumerate(cols):
            x = 300 + i * 240
            s = eback(prog(t, bl - 0.3 + i * 0.15, 0.35))
            special = i == 1 and t > di - 0.2
            walker(ctx, x, 1250, 78 * s, t, c, look=(0, -0.3), mood="sad", walking=False, seed=i, glow=0.8 if special else 0)
            if special:
                sparkle(ctx, x + 75, 1160, 55 * eback(prog(t, di - 0.2, 0.3)), YEL)
        # pointing fingers / blame arrows
        p = prog(t, bl, 0.3)
        for i in range(3):
            x = 300 + i * 240
            ctx.set_source_rgba(1, 0.35, 0.4, p); ctx.set_line_width(10); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(x, 1080 - 10 * math.sin(t * 6 + i)); ctx.line_to(x, 1140); ctx.stroke()
            ctx.move_to(x - 18, 1120); ctx.line_to(x, 1145); ctx.line_to(x + 18, 1120); ctx.stroke()
    if t > si - 0.2:
        circle(ctx, 880, 860, 0, WHITE)
    if t > di - 0.2:
        pill(ctx, CX, 1440, 860, 140, DARK, 0.8 * prog(t, di - 0.2, 0.2))
        pop_text(ctx, "JUST FOR BEING DIFFERENT", CX, 1440, 58, t, di - 0.2, YEL, stroke=0)
    elif t > bl:
        pop_text(ctx, "BLAMED", CX, 1440, 84, t, bl, PINK)

def rain(ctx, x, y, w, t, alpha=1, n=10):
    ctx.set_source_rgba(0.5, 0.75, 1, alpha); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        xx = x - w / 2 + (i + 0.5) * w / n
        ph = ((t * 2.2 + i * 0.37) % 1)
        yy = y + ph * 200
        ctx.move_to(xx, yy); ctx.line_to(xx - 5, yy + 28); ctx.stroke()

# ---- today ----
def s_today(ctx, t, D):
    sid = "today"
    qu, wh, di, to = kw(sid, "quieter"), kw(sid, "why"), kw(sid, "difficult"), kw(sid, "too")
    pop_text(ctx, "TODAY?", CX, 330, 110, t, 0.1, WHITE)
    pop_text(ctx, "IT'S QUIETER", CX, 450, 70, t, qu - 0.1, (0.7, 0.75, 1))
    gx, gy = CX, 1080
    walker(ctx, gx, gy, 130 * eback(prog(t, 0.2, 0.4)), t, LILAC, look=(0, -0.6), mood="sad" if t > di else "happy", walking=False)
    # raised hand
    if t > wh - 0.3:
        p = eback(prog(t, wh - 0.3, 0.3))
        ctx.set_source_rgb(*LILAC); ctx.set_line_width(26); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(gx + 110, gy - 10); ctx.line_to(gx + 110 + 40 * p, gy - 10 - 200 * p); ctx.stroke()
        circle(ctx, gx + 110 + 40 * p, gy - 10 - 200 * p, 26, LILAC)
        qbubble(ctx, gx - 200, gy - 250, 90 * p, t, label="WHY?")
    tag(ctx, gx - 220, gy + 150, "DIFFICULT", prog(t, di - 0.1, 0.35), -0.15, (1, 0.55, 0.45))
    tag(ctx, gx + 230, gy + 40, "TOO MUCH", prog(t, to - 0.1, 0.35), 0.12, PINK)
    if t > to:
        # sticky note slaps: small shake
        pass

# ---- truth ----
def s_truth(ctx, t, D):
    sid = "truth"
    qu, wk, an, be = kw(sid, "question"), kw(sid, "wickedness"), kw(sid, "anything"), kw(sid, "better")
    pop_text(ctx, "WICKED?", CX, 360, 120, t, wk - 0.3, (0.7, 0.75, 1))
    cross(ctx, CX, 360, 560, eio(prog(t, wk + 0.4, 0.35)))
    s = eback(prog(t, qu - 0.2, 0.4))
    if s > 0:
        qbubble(ctx, CX, 820, 150 * s * (1 - prog(t, an - 0.3, 0.3)), t, label="?")
    if t > an - 0.3:
        b = eback(prog(t, an - 0.3, 0.45))
        bulb(ctx, CX, 860, 150 * b, t)
        for i in range(8):
            a = i / 8 * 2 * math.pi + t * 0.5
            sparkle(ctx, CX + math.cos(a) * 330, 860 + math.sin(a) * 330, 40 * b, [YEL, PINK, TEAL, WHITE][i % 4])
    # growing steps
    if t > be - 0.6:
        for i in range(4):
            p = eback(prog(t, be - 0.6 + i * 0.15, 0.3))
            rrect(ctx, 200 + i * 180, 1320 - i * 50, 150, 40 + i * 50, 10); ctx.set_source_rgba(*[TEAL, GREEN, YEL, PINK][i], p); ctx.fill()
        pop_text(ctx, "IT'S HOW THINGS GET BETTER", CX, 1450, 56, t, be - 0.3, YEL)

# ---- end ----
def s_end(ctx, t, D):
    sid = "end"
    kp, fl = kw(sid, "keep"), kw(sid, "follow")
    pop_text(ctx, "KEEP ASKING", CX, 350, 110, t, kp - 0.1, WHITE)
    pop_text(ctx, "WHY", CX, 490, 150, t, kp + 0.4, YEL)
    walker(ctx, CX, 1020, 130 * eback(prog(t, 0.1, 0.4)), t, LILAC, look=(0, -0.5), walking=False)
    for i in range(6):
        q = ((t * 0.35) + i / 6) % 1
        x = CX + (1 if i % 2 else -1) * (220 + 120 * abs(math.sin(i * 2.1 + q * 4)))
        qbubble(ctx, x, 820 - q * 300, 55 * (1 - q * 0.6) * eback(prog(t, 0.3 + i * 0.1, 0.3)), t + i, alpha=1 - q)
    if t >= fl - 0.1:
        pul = 1 + 0.05 * math.sin(t * 8)
        ctx.save(); ctx.translate(CX, 1420); ctx.scale(pul, pul); ctx.translate(-CX, -1420)
        pill(ctx, CX, 1420, 880, 130, (1, 0.25, 0.35), eback(prog(t, fl - 0.1, 0.3)))
        pop_text(ctx, "FOLLOW @thought.snackss", CX, 1420, 52, t, fl - 0.1, WHITE, stroke=0)
        ctx.restore()

SCENES = {"hook": s_hook, "pattern": s_pattern, "hunt": s_hunt, "today": s_today, "truth": s_truth, "end": s_end}
