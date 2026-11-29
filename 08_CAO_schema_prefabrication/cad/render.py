"""Rendus 3D, vue eclatee et plans cotes a partir du modele parametrique (cad/model.py).
Usage : python3 cad/render.py     -> figures/fig20..fig22 (.png/.pdf)
"""
from __future__ import annotations
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy.spatial import ConvexHull
sys.path.insert(0, os.path.dirname(__file__))
import model as M
from check_collision import calibrate_pegs

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
FIG = FIG_DIR
cj = os.path.join(RES_DIR, "collision.json")
col = json.load(open(cj)) if os.path.exists(cj) else None
PARTS = M.parts(col["alpha_butee_basse"], col["alpha_butee_haute"]) if col else M.parts()
plt.rcParams.update({"font.size": 8, "savefig.dpi": 200})
LIGHT = np.array([0.4, -0.6, 0.7]); LIGHT /= np.linalg.norm(LIGHT)


def shade(hexcol, n):
    base = np.array(matplotlib.colors.to_rgb(hexcol))
    k = 0.55 + 0.45 * max(0.0, float(n @ LIGHT))
    return np.clip(base * k, 0, 1)


def add_part(ax, part, theta, shift=(0, 0, 0), alpha=1.0):
    V, F = M.posed(part, theta); V = V + np.array(shift)
    polys, cols = [], []
    for f in F:
        P = V[list(f)]
        n = np.cross(P[1] - P[0], P[2] - P[0]); nn = np.linalg.norm(n)
        n = n / nn if nn > 0 else n
        if n @ (P.mean(0) - V.mean(0)) < 0: n = -n
        polys.append(P); cols.append(shade(part.color, n))
    pc = Poly3DCollection(polys, facecolors=cols, edgecolors="k", linewidths=0.25, alpha=alpha)
    ax.add_collection3d(pc)
    return V


def setup(ax, lim=((-70, 70), (-80, 90), (-10, 130)), elev=22, azim=-58):
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_zlim(*lim[2])
    ax.set_box_aspect((lim[0][1] - lim[0][0], lim[1][1] - lim[1][0], lim[2][1] - lim[2][0]))
    ax.view_init(elev, azim); ax.set_axis_off()


# ------------------------------------------------------------ fig20 : vue d'ensemble, 3 poses
fig = plt.figure(figsize=(9.0, 3.4))
for k, th in enumerate((20, 90, 160)):
    ax = fig.add_subplot(1, 3, k + 1, projection="3d")
    for p in PARTS: add_part(ax, p, th)
    setup(ax); ax.set_title(rf"$\theta$ = {th}°", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig20_cao_ensemble.png")); fig.savefig(os.path.join(FIG, "fig20_cao_ensemble.pdf")); plt.close(fig)

# ------------------------------------------------------------ fig21 : vue eclatee (theta = 90)
EXPL = {"Socle": (0, 0, -40), "Montant +y (servo)": (0, 38, 0), "Montant -y (palier)": (0, -38, 0),
        "Servo SG90": (0, 80, 0), "Palier bronze": (0, -62, -32), "Butee basse": (-30, -92, -20), "Butee haute": (30, -92, -20),
        "Panneau": (0, 0, 55), "Bloc d'extremite +y": (0, 22, 25), "Bloc d'extremite -y": (0, -22, 25),
        "Cloison": (0, 0, 95), "LDR droite": (22, 0, 105), "LDR gauche": (-22, 0, 105),
        "Cor de servo": (0, 52, -28), "Axe passif": (0, -52, 30), "Patte de butee": (0, -75, 12)}
NUMS = []
fig = plt.figure(figsize=(6.6, 5.0)); ax = fig.add_subplot(111, projection="3d")
for p in PARTS: add_part(ax, p, 90, EXPL.get(p.name, (0, 0, 0)))
from mpl_toolkits.mplot3d import proj3d
NUMS = []
for i, p in enumerate(PARTS, 1):
    V, _ = M.posed(p, 90); NUMS.append((i, V.mean(0) + np.array(EXPL.get(p.name, (0, 0, 0)))))
setup(ax, lim=((-60, 60), (-120, 150), (-60, 230)), elev=20, azim=-62)
ax.set_title("Vue éclatée (θ = 90°) : 16 pièces", fontsize=9)
fig.tight_layout(); fig.canvas.draw()
for i, c in NUMS:
    x2, y2, _ = proj3d.proj_transform(c[0], c[1], c[2], ax.get_proj())
    fx, fy = fig.transFigure.inverted().transform(ax.transData.transform((x2, y2)))
    fig.text(fx, fy, str(i), fontsize=7, color="#c00000", weight="bold", ha="center", va="center",
             bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec="#c00000", lw=0.6))
fig.savefig(os.path.join(FIG, "fig21_vue_eclatee.png")); fig.savefig(os.path.join(FIG, "fig21_vue_eclatee.pdf")); plt.close(fig)


# ------------------------------------------------------------ fig22 : plans cotes
def hull_poly(P2):
    h = ConvexHull(P2); return P2[h.vertices]


def draw_view(ax, ix, iz, theta=90):
    for p in PARTS:
        V, _ = M.posed(p, theta)
        poly = hull_poly(V[:, [ix, iz]])
        ax.fill(poly[:, 0], poly[:, 1], facecolor=p.color, edgecolor="k", lw=0.4, alpha=0.9)
    ax.set_aspect("equal"); ax.grid(alpha=0.25)


def dim(ax, p1, p2, text, off=(0, 0), rot=0):
    ax.annotate("", xy=p1, xytext=p2, arrowprops=dict(arrowstyle="<->", lw=0.7, color="#c00000"))
    mx, my = (p1[0] + p2[0]) / 2 + off[0], (p1[1] + p2[1]) / 2 + off[1]
    ax.text(mx, my, text, color="#c00000", fontsize=7, ha="center", va="center", rotation=rot,
            bbox=dict(fc="white", ec="none", pad=0.6))


fig, ax = plt.subplots(1, 3, figsize=(10.5, 4.0))
draw_view(ax[0], 0, 2); ax[0].set_title("Vue de face (x, z), θ = 90°", fontsize=9)
dim(ax[0], (-50, M.H + 10), (50, M.H + 10), "100", (0, 5)); dim(ax[0], (66, 0), (66, M.H), f"H = {M.H:g}", (0, 0), 90)
dim(ax[0], (-50, -14), (50, -14), "socle 100", (0, 0)); dim(ax[0], (-40, M.H + 8), (-40, M.H + 32), "25", (-6, 0), 90)
ax[0].set_xlabel("x (mm)"); ax[0].set_ylabel("z (mm)"); ax[0].set_xlim(-72, 78); ax[0].set_ylim(-24, 118)
draw_view(ax[1], 1, 2); ax[1].set_title("Vue de côté (y, z)", fontsize=9)
dim(ax[1], (-35, M.H + 16), (35, M.H + 16), "panneau 70", (0, 5)); dim(ax[1], (-75, -14), (75, -14), "socle 150", (0, 0))
dim(ax[1], (49, M.H - 22), (71.7, M.H - 22), "22,7 servo", (0, -5)); dim(ax[1], (41, M.H + 36), (49, M.H + 36), "8", (0, 5))
ax[1].set_xlabel("y (mm)"); ax[1].set_xlim(-85, 85); ax[1].set_ylim(-24, 118)
draw_view(ax[2], 0, 1); ax[2].set_title("Vue de dessus (x, y)", fontsize=9)
dim(ax[2], (-50, 80), (50, 80), "100", (0, 4)); dim(ax[2], (62, -75), (62, 75), "150", (0, 0), 90)
dim(ax[2], (-28, -60), (28, -60), "montant 56", (0, -4))
ax[2].set_xlabel("x (mm)"); ax[2].set_ylabel("y (mm)"); ax[2].set_xlim(-60, 72); ax[2].set_ylim(-85, 90)
fig.suptitle("Plans cotés (mm) : socle, montants, panneau, cloison + 2 LDR, servo, butées", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig22_plans_cotes.png")); fig.savefig(os.path.join(FIG, "fig22_plans_cotes.pdf")); plt.close(fig)
print("ok", len(PARTS), "pieces")
