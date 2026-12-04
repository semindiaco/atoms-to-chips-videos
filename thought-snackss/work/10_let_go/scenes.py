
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
