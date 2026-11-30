"""Diagrams for Day 18: Beyond silicon: SiC, GaN and GaAs (From Sand to Wafer, Ep 7).
Run from the repo root."""
import sys; sys.path.insert(0, "tools")
from figkit import *
import numpy as np

OUT = "out/figs/"
SEAT = "#1b2b44"
SILVER = "#9fb3c8"
SILVER2 = "#c9d6e3"
STEEL = "#3a4a66"
CARBON = "#5f6f86"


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


def grid(ax, cx, cy, cols, n=5, s=0.62, r=0.19):
    """A square patch of crystal; cols(i, j) gives each atom's colour."""
    x0 = cx - (n - 1) * s / 2; y0 = cy - (n - 1) * s / 2
    for i in range(n):
        ax.plot([x0, x0 + (n - 1) * s], [y0 + i * s] * 2, color=MUTED, lw=1.3, alpha=0.5, zorder=3)
        ax.plot([x0 + i * s] * 2, [y0, y0 + (n - 1) * s], color=MUTED, lw=1.3, alpha=0.5, zorder=3)
    for i in range(n):
        for j in range(n):
            ax.add_patch(P.Circle((x0 + i * s, y0 + j * s), r, fc=cols(i, j), ec="none", zorder=4))


def mosfet(ax, cx, ytop, w=2.4, z=6):
    ax.add_patch(P.Rectangle((cx - w / 2, ytop - 0.35), 0.75, 0.35, fc=AMBER, ec="none", zorder=z))
    ax.add_patch(P.Rectangle((cx + w / 2 - 0.75, ytop - 0.35), 0.75, 0.35, fc=AMBER, ec="none", zorder=z))
    ax.add_patch(P.Rectangle((cx - 0.4, ytop), 0.8, 0.12, fc=WHITE, ec="none", zorder=z))
    ax.add_patch(P.Rectangle((cx - 0.4, ytop + 0.12), 0.8, 0.55, fc=VIOLET, ec="none", zorder=z))
    ax.text(cx, ytop + 0.4, "gate", ha="center", va="center", fontsize=13, color=BG, weight="bold", zorder=z + 1)


# ---------------------------------------------------------------- 1. Compound crystals: two kinds of atom
fig, ax = wide()
title(ax, "one kind of atom, or two?")
grid(ax, 2.6, 3.2, lambda i, j: SILVER2)
ax.text(2.6, 0.75, "silicon", ha="center", fontsize=19, color=SILVER2, weight="bold")
ax.text(2.6, 0.25, "one kind of atom", ha="center", fontsize=14, color=MUTED)
anchor("si", ax, 2.6, 3.2)
save_step(fig, OUT + "day18_lattice_0.png")
grid(ax, 7.0, 3.2, lambda i, j: AMBER if (i + j) % 2 == 0 else VIOLET)
ax.text(7.0, 0.75, "gallium arsenide", ha="center", fontsize=19, color=AMBER, weight="bold")
ax.text(7.0, 0.25, "gallium + arsenic", ha="center", fontsize=14, color=MUTED)
anchor("gaas", ax, 7.0, 3.2)
save_step(fig, OUT + "day18_lattice_1.png")
ax.add_patch(P.Circle((5.55, 5.35), 0.17, fc=AMBER, ec="none"))
ax.text(5.8, 5.35, "3 outer electrons", ha="left", va="center", fontsize=13, color=AMBER, weight="bold")
ax.add_patch(P.Circle((5.55, 4.95), 0.17, fc=VIOLET, ec="none"))
ax.text(5.8, 4.95, "5 outer electrons", ha="left", va="center", fontsize=13, color=VIOLET, weight="bold")
anchor("pair", ax, 7.0, 5.15)
save_step(fig, OUT + "day18_lattice_2.png")
grid(ax, 11.4, 3.2, lambda i, j: SILVER2 if (i + j) % 2 == 0 else CARBON)
ax.text(11.4, 0.75, "silicon carbide", ha="center", fontsize=19, color=GREEN, weight="bold")
ax.text(11.4, 0.25, "silicon + carbon", ha="center", fontsize=14, color=MUTED)
anchor("sic", ax, 11.4, 3.2)
save(fig, OUT + "day18_lattice_3.png")


# ---------------------------------------------------------------- 2. Bandgap ladder: floors of a building
fig, ax = wide()
title(ax, "how big is the jump? (the bandgap)")
mats = [("silicon", 1.12, SILVER2, "1x"), ("gallium\narsenide", 1.42, AMBER, "1.3x"),
        ("silicon\ncarbide", 3.26, GREEN, "about 3x"), ("gallium\nnitride", 3.4, CYAN, "about 3x")]
xs = [2.2, 5.4, 8.6, 11.8]
names = ["si", "gaas", "sic", "gan"]
for k, ((nm, eg, col, rel), x, key) in enumerate(zip(mats, xs, names)):
    lo = 1.55; gap = eg * 1.1
    ax.add_patch(P.Rectangle((x - 1.0, lo - 0.55), 2.0, 0.55, fc=STEEL, ec=SILVER, lw=1.5, zorder=3))
    ax.add_patch(P.Rectangle((x - 1.0, lo + gap), 2.0, 0.45, fc=SEAT, ec=col, lw=2, zorder=3))
    arrow(ax, (x, lo + 0.05), (x, lo + gap - 0.05), col, lw=2.5, ms=20, style="<|-|>")
    ax.text(x + 0.15, lo + gap / 2, rel, ha="left", va="center", fontsize=15, color=col, weight="bold", zorder=5)
    ax.text(x, 0.45, nm, ha="center", va="center", fontsize=15, color=col, weight="bold", linespacing=1.05)
    anchor(key, ax, x, lo + gap / 2); anchor(key + "_lo", ax, x - 0.5, lo - 0.1); anchor(key + "_hi", ax, x - 0.5, lo + gap + 0.2)
    if k == 0:
        ax.text(0.15, lo - 0.28, "ground\nfloor", ha="left", va="center", fontsize=12, color=MUTED, linespacing=1.0)
        ax.text(0.15, lo + gap + 0.22, "upper\nfloor", ha="left", va="center", fontsize=12, color=MUTED, linespacing=1.0)
    if k in (0, 1, 3):
        save_step(fig, OUT + f"day18_gap_{[0, 1, None, 2][k]}.png") if k != 3 else save(fig, OUT + "day18_gap_2.png")


# ---------------------------------------------------------------- 3. Thinner wall, same voltage
fig, ax = wide()
title(ax, "holding back a high voltage")
ax.add_patch(P.Rectangle((1.6, 0.9), 3.2, 4.2, fc=STEEL, ec=SILVER, lw=2, zorder=2))
ax.text(3.2, 3.0, "silicon:\na thick\nlayer", ha="center", va="center", fontsize=17, color=SILVER2, weight="bold", linespacing=1.15, zorder=4)
ax.text(3.2, 0.4, "more power lost as heat", ha="center", fontsize=14, color=MUTED, weight="bold")
anchor("thick", ax, 3.2, 3.0); anchor("t_top", ax, 2.0, 5.0); anchor("t_bot", ax, 2.0, 1.0)
save_step(fig, OUT + "day18_wall_0.png")
ax.add_patch(P.Rectangle((8.6, 4.65), 3.2, 0.45, fc=GREEN, ec="none", zorder=2))
ax.add_patch(P.Rectangle((8.6, 0.9), 3.2, 3.75, fc=SEAT, ec=MUTED, lw=1.5, ls="--", zorder=2))
ax.text(12.0, 4.87, "silicon carbide:\nabout 10x thinner", ha="left", va="center", fontsize=15, color=GREEN, weight="bold", linespacing=1.1)
ax.text(10.2, 2.6, "silicon would\nneed all this", ha="center", va="center", fontsize=15, color=MUTED, weight="bold")
anchor("thin", ax, 10.2, 4.87)
save_step(fig, OUT + "day18_wall_1.png")
ax.text(10.2, 0.4, "shorter path: less heat", ha="center", fontsize=14, color=GREEN, weight="bold")
anchor("s_top", ax, 9.4, 5.3); anchor("s_bot", ax, 9.4, 4.5)
tag(ax, 6.7, 3.0, "same\n1,000 volts", AMBER, fs=15)
anchor("volts", ax, 6.7, 3.0)
save(fig, OUT + "day18_wall_2.png")


# ---------------------------------------------------------------- 4. Where SiC works (split, square)
fig, ax = square()
ax.text(5.0, 9.05, "inside an electric car", ha="center", fontsize=22, color=WHITE, weight="bold")
ax.add_patch(P.FancyBboxPatch((0.6, 5.6), 2.2, 1.6, boxstyle="round,pad=0.1", fc=SEAT, ec=AMBER, lw=3, zorder=3))
ax.add_patch(P.Rectangle((2.85, 6.1), 0.2, 0.6, fc=AMBER, ec="none", zorder=3))
ax.text(1.7, 6.4, "battery", ha="center", va="center", fontsize=16, color=AMBER, weight="bold", zorder=4)
ax.add_patch(P.Circle((8.4, 6.4), 0.95, fc=SEAT, ec=VIOLET, lw=3, zorder=3))
ax.text(8.4, 6.4, "motor", ha="center", va="center", fontsize=16, color=VIOLET, weight="bold", zorder=4)
anchor("bat", ax, 1.7, 6.4); anchor("mot", ax, 8.4, 6.4); anchor("b_out", ax, 3.1, 6.4)
save_step(fig, OUT + "day18_ev_0.png")
ax.add_patch(P.FancyBboxPatch((4.0, 5.65), 2.2, 1.5, boxstyle="round,pad=0.1", fc=SEAT, ec=GREEN, lw=3, zorder=3))
for x in (4.5, 5.1, 5.7):
    ax.add_patch(P.Rectangle((x - 0.2, 6.0), 0.4, 0.4, fc=GREEN, ec="none", zorder=4))
ax.text(5.1, 6.8, "inverter", ha="center", va="center", fontsize=15, color=GREEN, weight="bold", zorder=4)
ax.text(5.1, 5.0, "SiC chips switch\nthe power", ha="center", va="center", fontsize=14, color=GREEN, weight="bold", linespacing=1.1)
anchor("inv", ax, 5.1, 6.4); anchor("i_in", ax, 4.0, 6.4); anchor("i_out", ax, 6.3, 6.4); anchor("m_in", ax, 7.45, 6.4)
save_step(fig, OUT + "day18_ev_1.png")
# fast charger + solar
ax.add_patch(P.FancyBboxPatch((1.4, 1.3), 1.4, 2.2, boxstyle="round,pad=0.1", fc=SEAT, ec=CYAN, lw=3, zorder=3))
ax.plot([2.3, 1.9, 2.25, 1.85], [3.0, 2.4, 2.4, 1.8], color=CYAN, lw=4, zorder=4)
ax.text(2.1, 0.7, "fast chargers", ha="center", fontsize=15, color=CYAN, weight="bold")
for i in range(3):
    for j in range(2):
        ax.add_patch(P.Rectangle((6.3 + i * 0.8, 1.6 + j * 0.8), 0.72, 0.72, fc="#2a4f8a", ec=SILVER2, lw=1.5, zorder=3))
ax.text(7.5, 0.7, "solar power", ha="center", fontsize=15, color=AMBER, weight="bold")
anchor("chg", ax, 2.1, 2.4); anchor("sun", ax, 7.5, 2.4)
save(fig, OUT + "day18_ev_2.png")


# ---------------------------------------------------------------- 5. Growing SiC: it doesn't melt, it turns to vapour
fig, ax = wide()
title(ax, "growing a silicon carbide crystal (simplified)")
ax.add_patch(P.Rectangle((4.6, 0.6), 4.8, 4.8, fc=SEAT, ec=SILVER, lw=3, zorder=2))
ax.add_patch(P.Rectangle((4.85, 0.85), 4.3, 1.0, fc=CARBON, ec="none", zorder=3))
rng = np.random.default_rng(5)
for _ in range(60):
    ax.add_patch(P.Circle((rng.uniform(5.0, 9.0), rng.uniform(0.95, 1.75)), 0.07, fc=SILVER2, ec="none", zorder=4))
ax.text(7.0, 0.25, "SiC powder", ha="center", fontsize=15, color=SILVER2, weight="bold")
ax.add_patch(P.Rectangle((5.8, 4.85), 2.4, 0.3, fc=GREEN, ec="none", zorder=3))
ax.text(10.2, 5.0, "seed crystal", ha="left", va="center", fontsize=15, color=GREEN, weight="bold")
anchor("powder", ax, 7.0, 1.35); anchor("seed", ax, 7.0, 5.0); anchor("pot", ax, 7.0, 3.0)
save_step(fig, OUT + "day18_pvt_0.png")
for y in np.linspace(1.0, 5.0, 7):
    ax.add_patch(P.Ellipse((4.3, y), 0.35, 0.22, fc="none", ec=AMBER, lw=3, zorder=3))
    ax.add_patch(P.Ellipse((9.7, y), 0.35, 0.22, fc="none", ec=AMBER, lw=3, zorder=3))
tag(ax, 2.0, 3.0, "over\n2,000 °C", AMBER, fs=16)
ax.text(7.0, 3.0, "vapour rises", ha="center", va="center", fontsize=15, color=CYAN, weight="bold", zorder=5)
anchor("heat", ax, 2.0, 3.0); anchor("v0", ax, 6.2, 1.9); anchor("v1", ax, 6.6, 3.5); anchor("v2", ax, 7.0, 4.5)
save_step(fig, OUT + "day18_pvt_1.png")
ax.add_patch(P.Polygon([(5.8, 4.85), (8.2, 4.85), (7.9, 3.9), (6.1, 3.9)], closed=True, fc=GREEN, alpha=0.75, ec="none", zorder=3))
ax.text(11.9, 2.0, "grows slowly,\nover days", ha="center", va="center", fontsize=15, color=GREEN, weight="bold", linespacing=1.1)
anchor("crystal", ax, 7.0, 4.35)
save(fig, OUT + "day18_pvt_2.png")


# ---------------------------------------------------------------- 6. GaN grown on a silicon wafer
fig, ax = wide()
title(ax, "gallium nitride, grown on a silicon wafer")
ax.add_patch(P.Rectangle((2.0, 0.5), 10.0, 2.0, fc=STEEL, ec=SILVER, lw=2, zorder=2))
ax.text(7.0, 1.5, "ordinary silicon wafer", ha="center", va="center", fontsize=17, color=SILVER2, weight="bold", zorder=3)
anchor("base", ax, 7.0, 1.5)
save_step(fig, OUT + "day18_gan_0.png")
for k, c in enumerate(["#3d6a7a", "#3a7f90", "#3795a8"]):
    ax.add_patch(P.Rectangle((2.0, 2.5 + k * 0.28), 10.0, 0.28, fc=c, ec="none", zorder=2))
ax.text(12.2, 2.92, "in-between\nlayers", ha="left", va="center", fontsize=15, color=MUTED, weight="bold", linespacing=1.05)
anchor("buf", ax, 7.0, 2.92)
save_step(fig, OUT + "day18_gan_1.png")
ax.add_patch(P.Rectangle((2.0, 3.34), 10.0, 0.75, fc=CYAN, ec="none", zorder=2))
ax.text(7.0, 3.72, "gallium nitride layer", ha="center", va="center", fontsize=16, color=BG, weight="bold", zorder=3)
anchor("gan", ax, 7.0, 3.72)
save_step(fig, OUT + "day18_gan_2.png")
mosfet(ax, 7.0, 4.09, w=4.6)
ax.plot([4.9, 9.1], [3.98, 3.98], color=WHITE, lw=3, ls=(0, (1.5, 1.2)), zorder=4)
ax.text(7.0, 5.35, "electrons race along a thin sheet", ha="center", fontsize=16, color=AMBER, weight="bold")
anchor("sheet", ax, 7.0, 3.98); anchor("src", ax, 5.0, 3.98); anchor("drn", ax, 9.0, 3.98)
save(fig, OUT + "day18_gan_3.png")


# ---------------------------------------------------------------- 7. Where GaN works (split, square)
fig, ax = square()
ax.text(5.0, 9.05, "where gallium nitride works", ha="center", fontsize=22, color=WHITE, weight="bold")
ax.add_patch(P.FancyBboxPatch((0.6, 5.0), 1.9, 2.4, boxstyle="round,pad=0.1", fc=SEAT, ec=MUTED, lw=3, zorder=3))
ax.text(1.55, 6.2, "old", ha="center", va="center", fontsize=15, color=MUTED, weight="bold", zorder=4)
ax.add_patch(P.FancyBboxPatch((3.0, 5.0), 1.0, 1.2, boxstyle="round,pad=0.08", fc=SEAT, ec=CYAN, lw=3, zorder=3))
ax.text(3.5, 5.6, "GaN", ha="center", va="center", fontsize=13, color=CYAN, weight="bold", zorder=4)
ax.text(2.3, 4.2, "small chargers", ha="center", fontsize=16, color=CYAN, weight="bold")
anchor("chg", ax, 2.4, 6.0)
save_step(fig, OUT + "day18_ganuse_0.png")
ax.add_patch(P.Circle((7.5, 6.7), 0.8, fc=SEAT, ec=CYAN, lw=3, zorder=3))
ax.add_patch(P.Rectangle((7.15, 5.4), 0.7, 0.55, fc=STEEL, ec="none", zorder=3))
for a in np.linspace(0.3, 2.85, 6):
    ax.plot([7.5 + 1.0 * np.cos(a), 7.5 + 1.45 * np.cos(a)], [6.7 + 1.0 * np.sin(a), 6.7 + 1.45 * np.sin(a)], color="#7aa8ff", lw=3, zorder=3)
ax.text(7.5, 4.2, "blue & white LEDs", ha="center", fontsize=16, color="#7aa8ff", weight="bold")
anchor("led", ax, 7.5, 6.7)
save_step(fig, OUT + "day18_ganuse_1.png")
ax.plot([5.0, 5.0], [0.6, 3.0], color=SILVER2, lw=5, zorder=3)
ax.plot([4.4, 5.0, 5.6], [0.6, 3.0, 0.6], color=SILVER2, lw=3, zorder=3)
for r in (0.5, 0.9, 1.3):
    ax.add_patch(P.Arc((5.0, 3.0), r * 2, r * 1.6, theta1=-50, theta2=50, color=AMBER, lw=2.5, zorder=3))
    ax.add_patch(P.Arc((5.0, 3.0), r * 2, r * 1.6, theta1=130, theta2=230, color=AMBER, lw=2.5, zorder=3))
ax.text(7.8, 1.8, "5G towers\n& radar", ha="center", va="center", fontsize=16, color=AMBER, weight="bold", linespacing=1.1)
anchor("tower", ax, 5.0, 2.2)
save(fig, OUT + "day18_ganuse_2.png")


# ---------------------------------------------------------------- 8. GaAs: fast electrons, and light
fig, ax = wide()
title(ax, "gallium arsenide: fast, and it glows")
for y, col, name in ((4.0, SILVER2, "silicon"), (1.6, AMBER, "gallium arsenide")):
    ax.add_patch(P.FancyBboxPatch((0.8, y - 0.55), 7.6, 1.1, boxstyle="round,pad=0.05", fc=SEAT, ec=col, lw=2.5, zorder=2))
    ax.text(0.8, y + 0.85, name, ha="left", fontsize=16, color=col, weight="bold")
rng = np.random.default_rng(11)
for _ in range(16):
    ax.add_patch(P.Circle((rng.uniform(1.3, 8.0), rng.uniform(3.6, 4.4)), 0.12, fc=MUTED, ec="none", zorder=3))
ax.text(5.6, 5.0, "a crowded street", ha="left", fontsize=14, color=MUTED, weight="bold")
anchor("si_lane", ax, 4.6, 4.0); anchor("a0", ax, 1.0, 4.0); anchor("a1", ax, 3.0, 4.25); anchor("a2", ax, 5.0, 3.75); anchor("a3", ax, 8.2, 4.0)
save_step(fig, OUT + "day18_gaas_0.png")
ax.text(5.6, 2.6, "a clear race track", ha="left", fontsize=14, color=AMBER, weight="bold")
ax.plot([1.1, 8.1], [1.6, 1.6], color=AMBER, lw=1.5, ls="--", alpha=0.6, zorder=3)
anchor("gaas_lane", ax, 4.6, 1.6); anchor("b0", ax, 1.0, 1.6); anchor("b1", ax, 8.2, 1.6)
save_step(fig, OUT + "day18_gaas_1.png")
ax.add_patch(P.Rectangle((10.2, 2.2), 1.6, 0.9, fc=AMBER, ec="none", zorder=3))
ax.add_patch(P.Rectangle((10.2, 1.9), 1.6, 0.3, fc=STEEL, ec="none", zorder=3))
for a in np.linspace(0.45, 2.7, 5):
    ax.plot([11.0 + 0.8 * np.cos(a), 11.0 + 1.5 * np.cos(a)], [3.1 + 0.6 * np.sin(a), 3.1 + 1.3 * np.sin(a)], color=RED, lw=3.5, zorder=3)
ax.text(11.0, 1.3, "it can make light:\nlasers & LEDs", ha="center", va="center", fontsize=15, color=RED, weight="bold", linespacing=1.1)
anchor("glow", ax, 11.0, 3.4)
save(fig, OUT + "day18_gaas_2.png")
