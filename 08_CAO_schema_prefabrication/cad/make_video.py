"""Video de demonstration : mecanisme (geometrie du modele CAO) anime par theta(t) issu de la simulation.
Entree : results/step_nominal.csv (colonnes t_s, phi_deg, theta_deg, theta_c_deg, e_L)
Sortie : video/demo_suiveur_solaire.mp4  (necessite ffmpeg)
Usage  : python3 cad/make_video.py
"""
from __future__ import annotations
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import animation
from scipy.spatial import ConvexHull
sys.path.insert(0, os.path.dirname(__file__))
import model as M

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
col = json.load(open(os.path.join(RES_DIR, "collision.json")))
PARTS = M.parts(col["alpha_butee_basse"], col["alpha_butee_haute"])
D = np.genfromtxt(os.path.join(RES_DIR, "step_nominal.csv"), delimiter=",", names=True)
t, phi, th, thc, eL = (D[k] for k in ("t_s", "phi_deg", "theta_deg", "theta_c_deg", "e_L"))
STEP = 2                                    # 50 Hz -> 25 images/s
idx = np.arange(0, len(t), STEP)
os.makedirs(os.path.join(ROOT, "09_presentation_et_video"), exist_ok=True)

fig = plt.figure(figsize=(9.6, 4.8), dpi=100)
ax = fig.add_axes([0.03, 0.08, 0.50, 0.84]); ax2 = fig.add_axes([0.62, 0.55, 0.35, 0.34]); ax3 = fig.add_axes([0.62, 0.12, 0.35, 0.30])
ax.set_aspect("equal"); ax.set_xlim(-130, 170); ax.set_ylim(-20, 185); ax.axis("off")
ax.set_title("Vue de côté (x, z) : mécanisme du modèle CAO", fontsize=9)
polys = []
for p in PARTS:
    pl, = ax.fill([0], [0], facecolor=p.color, edgecolor="k", lw=0.4); polys.append(pl)
ray, = ax.plot([], [], color="#E69F00", lw=2); src, = ax.plot([], [], "o", color="#E69F00", ms=14)
txt = ax.text(-125, 120, "", fontsize=9, va="top", family="monospace")
ax2.plot(t, phi, "--", color="#555555", label=r"source $\varphi$"); ax2.plot(t, th, color="#0072B2", label=r"panneau $\theta$")
ax2.set_ylabel("angle (°)"); ax2.legend(fontsize=7, loc="lower right"); ax2.grid(alpha=.3); ax2.set_xlim(0, t[-1])
c2 = ax2.axvline(0, color="#D55E00", lw=1)
ax3.plot(t, phi - th, color="#009E73"); ax3.set_ylabel(r"erreur $\varphi-\theta$ (°)"); ax3.set_xlabel("temps (s)")
ax3.grid(alpha=.3); ax3.set_xlim(0, t[-1]); c3 = ax3.axvline(0, color="#D55E00", lw=1)


def update(n):
    i = idx[n]
    for p, pl in zip(PARTS, polys):
        V, _ = M.posed(p, th[i]); P = V[:, [0, 2]]
        pl.set_xy(P[ConvexHull(P).vertices])
    a = np.radians(phi[i]); c = np.array([0, M.H + 5]); d = np.array([np.cos(a), np.sin(a)])
    ray.set_data([c[0] + 78 * d[0], c[0] + 28 * d[0]], [c[1] + 78 * d[1], c[1] + 28 * d[1]])
    src.set_data([c[0] + 88 * d[0]], [c[1] + 88 * d[1]])
    txt.set_text(f"t = {t[i]:5.2f} s\nφ = {phi[i]:5.1f}°\nθ = {th[i]:5.1f}°\ne_L = {eL[i]:+.3f}")
    c2.set_xdata([t[i], t[i]]); c3.set_xdata([t[i], t[i]])
    return polys + [ray, src, txt, c2, c3]


ani = animation.FuncAnimation(fig, update, frames=len(idx), blit=False)
out = os.path.join(ROOT, "09_presentation_et_video", "demo_suiveur_solaire.mp4")
ani.save(out, writer=animation.FFMpegWriter(fps=25, bitrate=2000))
print("video :", out, os.path.getsize(out) // 1024, "ko,", len(idx), "images")
