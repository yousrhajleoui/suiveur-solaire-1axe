"""Vue 3D animee du suiveur (geometrie du modele CAO + angle theta(t) de la simulation Python).
Sorties :
  09_presentation_et_video/demo_3D_suiveur_solaire.mp4   (video 3D, camera tournante, ffmpeg requis)
  09_presentation_et_video/vue_3D_interactive.html       (page web : tourner la scene a la souris ; three.js via internet)
  05_Resultats_figures_csv/figures/fig25_vue3D.{png,pdf} (3 vues fixes)
  05_Resultats_figures_csv/results/vue3D_data.json       (donnees de la scene)
Usage : python3 08_CAO_schema_prefabrication/cad/export_3d.py [--no-video]
"""
from __future__ import annotations
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import animation
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "04_simulation_et_code", "src"))
import model as M
from tracker import Params, simulate, phi_step, phi_day

RES = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
OUTV = os.path.join(ROOT, "09_presentation_et_video"); os.makedirs(OUTV, exist_ok=True)
col = json.load(open(os.path.join(RES, "collision.json")))
PARTS = M.parts(col["alpha_butee_basse"], col["alpha_butee_haute"])

# ------------------------------------------------------------------ scenarios (simulation Python)
FPS = 25
def scenario(name, phi_fn, th0, T):
    r = simulate(Params().with_(th0=th0), phi_fn, T)
    k = int(round(1 / (FPS * 0.005)))                    # dt = 5 ms -> 1 image sur 8
    ix = np.arange(0, len(r["t"]), k)
    return dict(name=name, t=r["t"][ix].round(3).tolist(), phi=r["phi"][ix].round(2).tolist(), theta=r["theta"][ix].round(2).tolist())
SC = [scenario("Journée accélérée (source de 40° à 130°, 20 s)", phi_day(18.0), 40, 20.0),
      scenario("Échelon de 20° (source de 60° à 80°)", phi_step(60, 80, 1.0), 60, 8.0)]

# ------------------------------------------------------------------ geometrie triangulee
def tri(F):
    T = []
    for f in F:
        for i in range(1, len(f) - 1): T.append((f[0], f[i], f[i + 1]))
    return T
GEO = []
for p in PARTS:
    V, F = M.mesh(p)
    GEO.append(dict(name=p.name, color=p.color, moving=bool(p.moving), v=np.round(V, 2).tolist(), f=tri(F)))
data = dict(H=M.H, parts=GEO, scenarios=SC)
json.dump(data, open(os.path.join(RES, "vue3D_data.json"), "w"), ensure_ascii=False)

# ------------------------------------------------------------------ rendu matplotlib 3D
def hexrgb(c): return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
def faces_at(theta):
    polys, cols = [], []
    for p in PARTS:
        V, F = M.posed(p, theta)
        for f in F:
            polys.append(V[list(f)]); cols.append(hexrgb(p.color))
    return polys, cols
def shade(polys, cols, light=np.array([0.4, -0.5, 0.8])):
    out = []
    for P, c in zip(polys, cols):
        n = np.cross(P[1] - P[0], P[2] - P[0]); nn = np.linalg.norm(n)
        s = 0.55 + 0.45 * abs(np.dot(n / nn, light / np.linalg.norm(light))) if nn > 0 else 1
        out.append((*(np.clip(np.array(c) * s, 0, 1)), 1))
    return out
def setup(ax):
    ax.set_xlim(-110, 110); ax.set_ylim(-110, 110); ax.set_zlim(-10, 190)
    ax.set_box_aspect((220, 220, 200)); ax.set_axis_off()
    g = np.array([[-110, -110, 0], [110, -110, 0], [110, 110, 0], [-110, 110, 0]])
def draw(ax, theta, phi, az, el, label=None):
    ax.cla(); setup(ax); ax.view_init(el, az)
    polys, cols = faces_at(theta)
    ax.add_collection3d(Poly3DCollection(polys, facecolors=shade(polys, cols), edgecolors=(0, 0, 0, 0.25), linewidths=0.3))
    # source lumineuse (dans le plan x-z) et son rayon
    a = np.radians(phi); d = np.array([np.cos(a), 0, np.sin(a)]); c = np.array([0, 0, M.H + 5])
    s = c + 125 * d
    ax.plot([c[0] + 30 * d[0], s[0]], [0, 0], [c[2] + 30 * d[2], s[2]], color="#E69F00", lw=2)
    ax.scatter([s[0]], [0], [s[2]], s=420, color="#F2A33A", edgecolors="#B36B00", depthshade=False)
    if label: ax.figure.texts.clear(); ax.figure.text(0.03, 0.95, label, fontsize=11, va="top", family="monospace")

# 3 vues fixes (figure du rapport)
fig = plt.figure(figsize=(11, 3.8))
for i, (th, ph, ttl) in enumerate([(60, 60, r"$\varphi=60^\circ$, $\theta=60^\circ$"), (90, 90, r"$\varphi=\theta=90^\circ$ (horizontal)"), (125, 125, r"$\varphi=\theta=125^\circ$")]):
    ax = fig.add_subplot(1, 3, i + 1, projection="3d"); draw(ax, th, ph, -55, 18); ax.set_title(ttl, fontsize=10)
fig.tight_layout()
for e in ("png", "pdf"): fig.savefig(os.path.join(FIG, f"fig25_vue3D.{e}"), dpi=200)
plt.close(fig)
print("fig25 ok")

# ------------------------------------------------------------------ video 3D
if "--no-video" not in sys.argv:
    S = SC[0]; n = len(S["t"])
    fig = plt.figure(figsize=(9.6, 5.4), dpi=100); ax = fig.add_axes([-0.15, -0.28, 1.3, 1.55], projection="3d")
    def upd(i):
        az = -75 + 110 * np.sin(2 * np.pi * i / n)           # camera qui oscille autour du systeme
        draw(ax, S["theta"][i], S["phi"][i], az, 16 + 6 * np.cos(2 * np.pi * i / n),
             f"t = {S['t'][i]:5.1f} s\nsource  phi = {S['phi'][i]:5.1f} deg\npanneau theta = {S['theta'][i]:5.1f} deg")
        return []
    out = os.path.join(OUTV, "demo_3D_suiveur_solaire.mp4")
    animation.FuncAnimation(fig, upd, frames=n, blit=False).save(out, writer=animation.FFMpegWriter(fps=FPS, bitrate=2500))
    print("video :", out, os.path.getsize(out) // 1024, "ko,", n, "images")

# ------------------------------------------------------------------ page web interactive (three.js)
TEMPLATE = open(os.path.join(HERE, "vue3d_template.html"), encoding="utf8").read()
open(os.path.join(OUTV, "vue_3D_interactive.html"), "w", encoding="utf8").write(TEMPLATE.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False)))
print("html ok")
