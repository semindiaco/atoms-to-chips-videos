"""Diagrams for Day 17: Epitaxial and SOI wafers (From Sand to Wafer, Ep 6).
Run from the repo root."""
import sys; sys.path.insert(0, "tools")
from figkit import *
import numpy as np

OUT = "out/figs/"
SEAT = "#1b2b44"
SILVER = "#9fb3c8"
SILVER2 = "#c9d6e3"
STEEL = "#3a4a66"
GLASS = "#5b8fd9"


def wide(w=14, h=6.6):
    fig = plt.figure(figsize=(w, h), dpi=100)
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.94]); ax.set_axis_off()
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.set_aspect("equal")
    return fig, ax


def square(w=10, h=9.6):
    fig = plt.figure(figsize=(w, h), dpi=100)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96]); ax.set_axis_off()
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.set_aspect("equal")
    return fig, ax


def tag(ax, x, y, text, col=GREEN, fs=18, z=9):
    return ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=col, weight="bold", zorder=z,
                   bbox=dict(fc=BG, ec=col, boxstyle="round,pad=0.4", lw=2), linespacing=1.15)


def arrow(ax, a, b, col=WHITE, lw=3, rad=0.0, z=6, ms=26, style="-|>"):
    ax.annotate("", xy=b, xytext=a, zorder=z,
                arrowprops=dict(arrowstyle=style, color=col, lw=lw, mutation_scale=ms, connectionstyle=f"arc3,rad={rad}"))


def title(ax, text, x=7.0, y=6.15, fs=21):
    ax.text(x, y, text, ha="center", fontsize=fs, color=WHITE, weight="bold")


def atoms(ax, x0, x1, y0, rows, col, s=0.42, r=0.13, z=4, bonds=True):
    xs = np.arange(x0, x1 + 1e-6, s)
    for j in range(rows):
        y = y0 + j * s
        if bonds:
            ax.plot([xs[0], xs[-1]], [y, y], color=col, lw=1.2, alpha=0.45, zorder=z - 1)
        for x in xs:
            if bonds and j < rows - 1:
                ax.plot([x, x], [y, y + s], color=col, lw=1.2, alpha=0.45, zorder=z - 1)
            ax.add_patch(P.Circle((x, y), r, fc=col, ec="none", zorder=z))
    return xs


def mosfet(ax, cx, ytop, w=2.4, z=6):
    """A simple transistor sketch sitting on a silicon surface at height ytop."""
    ax.add_patch(P.Rectangle((cx - w / 2, ytop - 0.35), 0.75, 0.35, fc=AMBER, ec="none", zorder=z))
    ax.add_patch(P.Rectangle((cx + w / 2 - 0.75, ytop - 0.35), 0.75, 0.35, fc=AMBER, ec="none", zorder=z))
    ax.add_patch(P.Rectangle((cx - 0.4, ytop), 0.8, 0.12, fc=WHITE, ec="none", zorder=z))
    ax.add_patch(P.Rectangle((cx - 0.4, ytop + 0.12), 0.8, 0.55, fc=VIOLET, ec="none", zorder=z))
    ax.text(cx, ytop + 0.4, "gate", ha="center", va="center", fontsize=13, color=BG, weight="bold", zorder=z + 1)


# ---------------------------------------------------------------- 1. Epitaxy: atoms copy the crystal below
fig, ax = wide()
title(ax, "epitaxy: new atoms copy the crystal below")
ax.add_patch(P.Rectangle((1.0, 0.4), 12.0, 2.2, fc=STEEL, ec="none", zorder=2))
atoms(ax, 1.3, 12.7, 0.65, 5, SILVER2)
ax.text(13.2, 1.5, "wafer", ha="left", va="center", fontsize=16, color=SILVER2, weight="bold")
anchor("sub", ax, 7.0, 1.5)
save_step(fig, OUT + "day17_grow_0.png")
rng = np.random.default_rng(3)
for k in range(14):
    x = 1.6 + k * 0.82 + rng.uniform(-0.2, 0.2); y = 4.4 + rng.uniform(-0.6, 0.7)
    ax.add_patch(P.Circle((x, y), 0.13, fc=CYAN, ec="none", zorder=5))
    ax.add_patch(P.Circle((x + 0.22, y + 0.12), 0.08, fc=MUTED, ec="none", zorder=5))
    ax.add_patch(P.Circle((x - 0.2, y + 0.14), 0.08, fc=MUTED, ec="none", zorder=5))
ax.text(1.0, 5.55, "hot gas carrying silicon", ha="left", fontsize=16, color=CYAN, weight="bold")
anchor("gas", ax, 7.0, 4.5); anchor("gtop", ax, 4.0, 5.3); anchor("land", ax, 7.15, 2.9)
save_step(fig, OUT + "day17_grow_1.png")
xs = np.arange(1.3, 12.7 + 1e-6, 0.42)
y = 0.65 + 5 * 0.42
for x in xs[:12]:
    ax.add_patch(P.Circle((x, y), 0.13, fc=CYAN, ec="none", zorder=4))
    ax.plot([x, x], [y - 0.42, y], color=CYAN, lw=1.2, alpha=0.6, zorder=3)
ftxt = ax.text(3.6, y + 0.45, "first atoms line up", ha="center", fontsize=15, color=CYAN, weight="bold")
anchor("first", ax, 3.6, y)
save_step(fig, OUT + "day17_grow_2.png")
atoms(ax, 1.3, 12.7, y, 3, CYAN)
ax.plot([xs[0], xs[0]], [y - 0.42, y], color=CYAN, lw=1.2, alpha=0.45)
ftxt.set_visible(False)
ax.text(13.2, y + 0.42, "epi\nlayer", ha="left", va="center", fontsize=16, color=CYAN, weight="bold", linespacing=1.1)
anchor("epi", ax, 7.0, y + 0.42)
save(fig, OUT + "day17_grow_3.png")


# ---------------------------------------------------------------- 2. The epi reactor (generic textbook sketch)
fig, ax = wide()
title(ax, "inside an epitaxy reactor (simplified)")
ax.add_patch(P.FancyBboxPatch((3.6, 1.2), 6.8, 3.6, boxstyle="round,pad=0.1", fc=SEAT, ec=SILVER, lw=3, zorder=2))
ax.add_patch(P.Rectangle((5.0, 2.0), 4.0, 0.35, fc=STEEL, ec=SILVER, lw=1.5, zorder=3))
ax.add_patch(P.Rectangle((5.3, 2.35), 3.4, 0.14, fc=SILVER2, ec="none", zorder=4))
ax.text(7.0, 1.55, "wafer on a holder", ha="center", fontsize=15, color=SILVER2, weight="bold", zorder=4)
anchor("wafer", ax, 7.0, 2.45); anchor("ch", ax, 7.0, 3.3)
save_step(fig, OUT + "day17_reactor_0.png")
for x in np.linspace(4.6, 9.4, 6):
    ax.add_patch(P.FancyBboxPatch((x - 0.3, 4.15), 0.6, 0.3, boxstyle="round,pad=0.04", fc=AMBER, ec="none", zorder=4))
    for dx in (-0.12, 0.12):
        ax.plot([x + dx, x + dx * 2.2], [4.05, 3.15], color=AMBER, lw=1.6, alpha=0.6, zorder=3)
tag(ax, 12.0, 5.3, "about 1,100 °C", AMBER, fs=16)
anchor("heat", ax, 7.0, 4.3)
save_step(fig, OUT + "day17_reactor_1.png")
ax.add_patch(P.Rectangle((0.5, 2.95), 3.1, 0.6, fc=SEAT, ec=CYAN, lw=2, zorder=3))
ax.add_patch(P.Rectangle((10.4, 2.95), 3.1, 0.6, fc=SEAT, ec=MUTED, lw=2, zorder=3))
ax.text(2.05, 3.95, "silicon gas in", ha="center", fontsize=15, color=CYAN, weight="bold")
ax.text(11.95, 2.45, "used gas out", ha="center", fontsize=15, color=MUTED, weight="bold")
anchor("gin", ax, 0.8, 3.25); anchor("gin2", ax, 3.4, 3.25); anchor("over", ax, 7.0, 2.85)
anchor("gout", ax, 10.6, 3.25); anchor("gout2", ax, 13.3, 3.25)
save(fig, OUT + "day17_reactor_2.png")


# ---------------------------------------------------------------- 3. Why epi (split, square)
fig, ax = square()
ax.text(5.0, 9.05, "why add a fresh layer?", ha="center", fontsize=22, color=WHITE, weight="bold")
ax.add_patch(P.Rectangle((1.0, 1.4), 8.0, 4.0, fc=STEEL, ec=SILVER2, lw=2, zorder=2))
rng = np.random.default_rng(7)
for _ in range(16):
    ax.add_patch(P.Circle((rng.uniform(1.4, 8.6), rng.uniform(1.8, 5.1)), 0.11, fc=RED, ec="none", zorder=3))
ax.text(5.0, 0.85, "ordinary wafer: a few tiny flaws", ha="center", fontsize=16, color=SILVER2, weight="bold")
anchor("flaws", ax, 5.0, 3.4)
save_step(fig, OUT + "day17_why_0.png")
ax.add_patch(P.Rectangle((1.0, 5.4), 8.0, 1.1, fc=CYAN, ec="none", alpha=0.9, zorder=3))
ax.text(5.0, 5.95, "epi layer: almost flawless", ha="center", va="center", fontsize=16, color=BG, weight="bold", zorder=4)
mosfet(ax, 3.2, 6.5); mosfet(ax, 6.8, 6.5)
anchor("clean", ax, 5.0, 5.95); anchor("chips", ax, 5.0, 6.9)
save_step(fig, OUT + "day17_why_1.png")
tag(ax, 5.0, 8.15, "doping set exactly, layer by layer", GREEN, fs=15)
anchor("dope", ax, 5.0, 8.15)
save(fig, OUT + "day17_why_2.png")


# ---------------------------------------------------------------- 4. SOI stack: a sandwich
fig, ax = wide()
title(ax, "a silicon-on-insulator wafer, cut open")
ax.add_patch(P.Rectangle((2.0, 0.4), 8.5, 2.6, fc=STEEL, ec=SILVER, lw=2, zorder=2))
ax.text(6.25, 1.7, "thick silicon base", ha="center", va="center", fontsize=17, color=SILVER2, weight="bold", zorder=3)
anchor("handle", ax, 6.25, 1.7)
save_step(fig, OUT + "day17_soi_0.png")
ax.add_patch(P.Rectangle((2.0, 3.0), 8.5, 0.55, fc=GLASS, ec="none", zorder=3))
ax.text(10.8, 3.27, "buried glass layer", ha="left", va="center", fontsize=16, color=GLASS, weight="bold")
anchor("box", ax, 6.25, 3.27)
save_step(fig, OUT + "day17_soi_1.png")
ax.add_patch(P.Rectangle((2.0, 3.55), 8.5, 0.35, fc=SILVER2, ec="none", zorder=3))
ax.text(10.8, 3.85, "thin top silicon", ha="left", va="center", fontsize=16, color=SILVER2, weight="bold")
anchor("top", ax, 6.25, 3.72)
save_step(fig, OUT + "day17_soi_2.png")
mosfet(ax, 4.3, 3.9); mosfet(ax, 8.2, 3.9)
ax.text(6.25, 5.3, "transistors are built in the top layer", ha="center", fontsize=16, color=AMBER, weight="bold")
anchor("trans", ax, 4.3, 4.2)
save(fig, OUT + "day17_soi_3.png")


# ---------------------------------------------------------------- 5. Leakage: bulk vs SOI
fig, ax = wide()
title(ax, "where does the electricity go?")
ax.add_patch(P.Rectangle((0.7, 0.5), 5.6, 3.7, fc=STEEL, ec=SILVER, lw=2, zorder=2))
mosfet(ax, 3.5, 4.2)
ax.text(3.5, 5.4, "ordinary wafer", ha="center", fontsize=17, color=SILVER2, weight="bold")
anchor("bulk", ax, 3.5, 4.3); anchor("bs", ax, 2.68, 3.95); anchor("bd", ax, 4.32, 3.95)
save_step(fig, OUT + "day17_leak_0.png")
for x in (2.68, 4.32):
    arrow(ax, (x, 3.7), (x + (0.0 if x < 3 else 0.0), 1.4), RED, lw=3, ms=22)
ax.text(3.5, 0.85, "some leaks down into the base", ha="center", fontsize=14, color=RED, weight="bold", zorder=5)
anchor("leak", ax, 3.5, 2.2); anchor("ld", ax, 3.5, 1.0)
save_step(fig, OUT + "day17_leak_1.png")
ax.add_patch(P.Rectangle((7.7, 0.5), 5.6, 3.0, fc=STEEL, ec=SILVER, lw=2, zorder=2))
ax.add_patch(P.Rectangle((7.7, 3.5), 5.6, 0.4, fc=GLASS, ec="none", zorder=3))
ax.add_patch(P.Rectangle((7.7, 3.9), 5.6, 0.3, fc=SILVER2, ec="none", zorder=3))
mosfet(ax, 10.5, 4.2)
ax.text(10.5, 5.4, "SOI wafer", ha="center", fontsize=17, color=GREEN, weight="bold")
ax.text(10.5, 2.0, "glass blocks the leak", ha="center", fontsize=15, color=GREEN, weight="bold", zorder=4)
anchor("soi", ax, 10.5, 4.3); anchor("ss", ax, 9.68, 3.95); anchor("sg", ax, 10.5, 4.05); anchor("sd", ax, 11.32, 3.95)
anchor("glass", ax, 10.5, 3.7)
save(fig, OUT + "day17_leak_2.png")


# ---------------------------------------------------------------- 6. Smart Cut: making SOI
fig, ax = wide()
title(ax, "one way to make SOI: slice off a thin skin")


def wafer_side(x, y, w=2.6, h=0.9, glass_top=False, glass_bot=False, col=SILVER):
    ax.add_patch(P.Rectangle((x, y), w, h, fc=col, ec=WHITE, lw=1.2, zorder=3))
    if glass_top: ax.add_patch(P.Rectangle((x, y + h), w, 0.18, fc=GLASS, ec="none", zorder=3))
    if glass_bot: ax.add_patch(P.Rectangle((x, y - 0.18), w, 0.18, fc=GLASS, ec="none", zorder=3))


def label(x, txt, n):
    ax.text(x, 0.35, txt, ha="center", fontsize=15, color=WHITE, weight="bold")
    ax.text(x, 5.45, n, ha="center", fontsize=20, color=AMBER, weight="bold")


wafer_side(0.5, 2.4, glass_top=True)
label(1.8, "1. grow glass skin", "1")
anchor("s1", ax, 1.8, 3.0)
save_step(fig, OUT + "day17_cut_0.png")
wafer_side(3.9, 2.4, glass_top=True)
ax.plot([3.9, 6.5], [3.05, 3.05], color=RED, lw=3, ls=(0, (2, 1.5)), zorder=5)
for x in np.linspace(4.2, 6.2, 5):
    arrow(ax, (x, 4.6), (x, 3.55), RED, lw=2, ms=16)
ax.text(5.2, 4.85, "hydrogen", ha="center", fontsize=14, color=RED, weight="bold")
label(5.2, "2. a dotted line inside", "2")
anchor("s2", ax, 5.2, 3.05); anchor("h0", ax, 5.2, 4.7); anchor("h1", ax, 5.2, 3.1)
save_step(fig, OUT + "day17_cut_1.png")
wafer_side(7.3, 1.3, col=STEEL)
wafer_side(7.3, 2.38, glass_bot=True)
ax.plot([7.3, 9.9], [2.53, 2.53], color=RED, lw=3, ls=(0, (2, 1.5)), zorder=5)
ax.text(8.6, 3.75, "flip and stick", ha="center", fontsize=14, color=MUTED, weight="bold")
label(8.6, "3. bond to a base", "3")
anchor("s3", ax, 8.6, 2.3)
save_step(fig, OUT + "day17_cut_2.png")
wafer_side(10.8, 1.3, col=STEEL)
ax.add_patch(P.Rectangle((10.8, 2.2), 2.6, 0.18, fc=GLASS, ec="none", zorder=3))
ax.add_patch(P.Rectangle((10.8, 2.38), 2.6, 0.14, fc=SILVER2, ec="none", zorder=3))
wafer_side(10.8, 3.4, h=0.75)
ax.text(12.1, 4.5, "leftover: reused", ha="center", fontsize=14, color=GREEN, weight="bold")
ax.text(12.1, 0.9, "SOI wafer", ha="center", fontsize=14, color=CYAN, weight="bold")
label(12.1, "4. heat: it splits", "4")
anchor("s4", ax, 12.1, 2.45); anchor("reuse", ax, 12.1, 3.8)
save(fig, OUT + "day17_cut_3.png")


# ---------------------------------------------------------------- 7. Where SOI is used (split, square)
fig, ax = square()
ax.text(5.0, 9.05, "where SOI chips work", ha="center", fontsize=22, color=WHITE, weight="bold")
# phone
ax.add_patch(P.FancyBboxPatch((0.9, 4.6), 2.0, 3.4, boxstyle="round,pad=0.12", fc=SEAT, ec=CYAN, lw=3, zorder=3))
for r in (0.5, 0.85, 1.2):
    ax.add_patch(P.Arc((1.9, 8.25), r * 2, r * 1.4, theta1=30, theta2=150, color=CYAN, lw=2.5, zorder=3))
ax.text(1.9, 4.0, "phone radios", ha="center", fontsize=16, color=CYAN, weight="bold")
anchor("phone", ax, 1.9, 6.3)
save_step(fig, OUT + "day17_uses_0.png")
# car + satellite
ax.add_patch(P.FancyBboxPatch((4.0, 5.1), 2.2, 0.9, boxstyle="round,pad=0.1", fc=SEAT, ec=AMBER, lw=3, zorder=3))
ax.add_patch(P.FancyBboxPatch((4.5, 6.0), 1.2, 0.6, boxstyle="round,pad=0.08", fc=SEAT, ec=AMBER, lw=3, zorder=3))
for x in (4.5, 5.7): ax.add_patch(P.Circle((x, 5.05), 0.28, fc=BG, ec=AMBER, lw=3, zorder=4))
ax.add_patch(P.Rectangle((4.85, 7.5), 0.5, 0.5, fc=SEAT, ec=AMBER, lw=2.5, zorder=3))
ax.add_patch(P.Rectangle((3.95, 7.6), 0.8, 0.3, fc=AMBER, alpha=0.6, ec="none", zorder=3))
ax.add_patch(P.Rectangle((5.45, 7.6), 0.8, 0.3, fc=AMBER, alpha=0.6, ec="none", zorder=3))
ax.text(5.1, 4.0, "cars & space", ha="center", fontsize=16, color=AMBER, weight="bold")
anchor("car", ax, 5.1, 6.2)
save_step(fig, OUT + "day17_uses_1.png")
# light
ax.plot([7.2, 9.4], [6.3, 6.3], color=SILVER2, lw=8, zorder=3, solid_capstyle="round")
ax.add_patch(P.Circle((7.4, 6.3), 0.32, fc=GREEN, ec="none", alpha=0.85, zorder=4))
ax.text(8.3, 4.0, "chips that\nuse light", ha="center", va="center", fontsize=16, color=GREEN, weight="bold", linespacing=1.15)
anchor("light", ax, 8.3, 6.3); anchor("l0", ax, 7.3, 6.3); anchor("l1", ax, 9.4, 6.3)
tag(ax, 5.0, 1.8, "low power  ·  tough  ·  fast", WHITE, fs=16)
anchor("wins", ax, 5.0, 1.8)
save(fig, OUT + "day17_uses_2.png")
