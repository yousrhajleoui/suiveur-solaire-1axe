"""Lance toutes les simulations des phases 3-4 et exporte figures + metriques.

Usage :  python3 src/run_all.py      (depuis la racine du depot)
Sorties : figures/*.png|pdf, results/metrics.json, results/*.csv, report/numbers.tex
"""
from __future__ import annotations
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal

sys.path.insert(0, os.path.dirname(__file__))
from tracker import (Params, simulate, step_metrics, phi_const, phi_step, phi_day,
                     e_static, small_signal_gain)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
FIG = FIG_DIR; RES = RES_DIR
os.makedirs(FIG, exist_ok=True); os.makedirs(RES, exist_ok=True)

C = dict(blue="#0072B2", orange="#E69F00", green="#009E73", red="#D55E00",
         purple="#CC79A7", sky="#56B4E9", grey="#555555", black="#222222")
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 200,
                     "axes.titlesize": 10})
M = {}   # metriques


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name + ".png")); fig.savefig(os.path.join(FIG, name + ".pdf"))
    plt.close(fig)


P = Params()
g0 = small_signal_gain(P.I_nom, P)
Ki0 = P.Kp * g0 / P.Ts
M["g0"] = g0; M["Ki0"] = Ki0
M["zeta0"] = 1 / (2 * np.sqrt(Ki0 * P.tau_s)); M["wn0"] = float(np.sqrt(Ki0 / P.tau_s))

# ------------------------------------------------------------------ F1 optique
d = np.linspace(-45, 45, 721)
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9))
for I, c in zip((1.0, 0.5, 0.2, 0.05), (C["blue"], C["green"], C["orange"], C["red"])):
    ax[0].plot(d, e_static(d, I, P), color=c, label=f"I = {I}")
    ax[1].plot(d, e_static(d, I, P.with_(normalize=False)), color=c, label=f"I = {I}")
ax[0].set_title("$e_L$ normalisée"); ax[1].set_title("différence brute $L_g-L_d$")
for a in ax:
    a.set_xlabel(r"désalignement $\delta=\varphi-\theta$ (°)"); a.axhline(0, color="k", lw=.6)
ax[0].set_ylabel("erreur optique $e_L$"); ax[0].legend(fontsize=8)
save(fig, "fig01_caracteristique_optique")

# ------------------------------------------------------------------ F2 boucle ouverte
Tday = 600.0
fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.0))
r = simulate(P.with_(mode="open", th0=60), phi_const(80), 3.0,
             theta_c_fn=lambda t: 60 if t < 0.5 else 80)
m = step_metrics({**r, "phi": np.where(r["t"] < 0.5, 60, 80)}, 0.5)  # reponse du servo seul
M["ol_servo"] = dict(t95=float(m["t_band"]), overshoot=float(m["overshoot_pct"]))
ax[0].plot(r["t"], r["theta_c"], color=C["grey"], ls="--", label=r"consigne $\theta_c$")
ax[0].plot(r["t"], r["theta"], color=C["blue"], label=r"angle $\theta$")
ax[0].set_xlabel("temps (s)"); ax[0].set_ylabel("angle (°)")
ax[0].set_title("(a) servo seul : échelon de 20°"); ax[0].legend(); 
r_ol = simulate(P.with_(mode="open", th0=40), phi_day(Tday), Tday)
ax[1].plot(r_ol["t"], r_ol["phi"], color=C["orange"], label="source lumineuse $\\varphi$")
ax[1].plot(r_ol["t"], r_ol["theta"], color=C["blue"], label="panneau (BO, fixe)")
ax[1].set_xlabel("temps (s)"); ax[1].set_title("(b) BO : source mobile, panneau fixe")
ax[1].legend(loc="upper left")
M["ol_day_err_max"] = float(np.max(np.abs(r_ol["delta"])))
save(fig, "fig02_boucle_ouverte")

# ------------------------------------------------------------------ F3 echelon 20 deg, BO vs BF
T_END = 10.0
P1 = P.with_(th0=60)
r_cl = simulate(P1, phi_step(60, 80, 1.0), T_END)
r_ol2 = simulate(P1.with_(mode="open"), phi_step(60, 80, 1.0), T_END)
m_cl = step_metrics(r_cl, 1.0); M["step_cl"] = {k: float(v) for k, v in m_cl.items()}
m_ol = step_metrics(r_ol2, 1.0); M["step_ol"] = {k: (float(v) if not np.isnan(v) else None) for k, v in m_ol.items()}
fig, ax = plt.subplots(2, 1, figsize=(6.4, 4.6), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1]))
ax[0].plot(r_cl["t"], r_cl["phi"], color=C["orange"], label=r"source $\varphi$")
ax[0].plot(r_ol2["t"], r_ol2["theta"], color=C["grey"], ls="--", label=r"$\theta$ en boucle ouverte")
ax[0].plot(r_cl["t"], r_cl["theta"], color=C["blue"], label=r"$\theta$ en boucle fermée ($K_P$=2)")
ax[0].plot(r_cl["t"], r_cl["theta_c"], color=C["green"], lw=.8, alpha=.8, label=r"consigne servo $\theta_c$")
ax[0].set_ylabel("angle (°)"); ax[0].legend(loc="lower right", fontsize=8)
ax[0].set_title("Échelon optique de 20° à t = 1 s")
ax[1].plot(r_cl["t"], r_cl["delta"], color=C["blue"], label="BF"); ax[1].plot(r_ol2["t"], r_ol2["delta"], color=C["grey"], ls="--", label="BO")
ax[1].axhline(5, color=C["red"], lw=.8, ls=":"); ax[1].axhline(-5, color=C["red"], lw=.8, ls=":")
ax[1].set_ylabel(r"erreur $\varphi-\theta$ (°)"); ax[1].set_xlabel("temps (s)"); ax[1].legend(fontsize=8)
save(fig, "fig03_echelon_BO_BF")
np.savetxt(os.path.join(RES, "step_nominal.csv"),
           np.column_stack([r_cl["t"], r_cl["phi"], r_cl["theta"], r_cl["theta_c"], r_cl["e"]])[::4],
           delimiter=",", header="t_s,phi_deg,theta_deg,theta_c_deg,e_L", comments="")

# ------------------------------------------------------------------ F4 balayage de K_P
Ks = [0.25, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 12, 16]
rows = []
for K in Ks:
    r = simulate(P1.with_(Kp=K), phi_step(60, 80, 1.0), 25.0)
    m = step_metrics(r, 1.0, band=0.05)
    Ki = K * g0 / P.Ts; zeta = 1 / (2 * np.sqrt(Ki * P.tau_s))
    os_th = 100 * np.exp(-np.pi * zeta / np.sqrt(1 - zeta**2)) if zeta < 1 else 0.0
    rows.append(dict(Kp=K, Ki=Ki, zeta=zeta, wn=float(np.sqrt(Ki / P.tau_s)),
                     t5=float(m["t_band"]), os_sim=float(m["overshoot_pct"]), os_th=float(os_th)))
M["sweep"] = rows
fig, ax = plt.subplots(1, 3, figsize=(7.6, 2.8))
ax[0].plot(Ks, [x["t5"] for x in rows], "o-", color=C["blue"], ms=3)
ax[0].axhline(5, color=C["red"], ls=":", lw=1); ax[0].text(0.3, 5.1, "cible 5 s", color=C["red"], fontsize=8)
ax[0].set_xscale("log"); ax[0].set_ylabel("$t_{5\\%}$ (s)"); ax[0].set_xlabel("$K_P$ (°)")
ax[1].plot(Ks, [x["os_sim"] for x in rows], "o-", color=C["blue"], ms=3, label="simulation")
ax[1].plot(Ks, [x["os_th"] for x in rows], "s--", color=C["orange"], ms=3, label="2e ordre théorique")
ax[1].set_xscale("log"); ax[1].set_ylabel("dépassement (%)"); ax[1].set_xlabel("$K_P$ (°)"); ax[1].legend(fontsize=7)
ax[2].plot(Ks, [x["zeta"] for x in rows], "o-", color=C["green"], ms=3)
ax[2].axhline(0.7, color=C["grey"], ls=":", lw=1)
ax[2].set_xscale("log"); ax[2].set_ylabel(r"amortissement $\zeta$"); ax[2].set_xlabel("$K_P$ (°)")
save(fig, "fig04_balayage_Kp")

fig, ax = plt.subplots(figsize=(5.6, 3.0))
for K, c in zip((0.5, 2, 4, 8), (C["green"], C["blue"], C["orange"], C["red"])):
    r = simulate(P1.with_(Kp=K), phi_step(60, 80, 1.0), 6.0)
    ax.plot(r["t"], r["theta"], color=c, label=f"$K_P$ = {K}")
ax.plot(r["t"], r["phi"], color=C["black"], ls="--", lw=.8, label="source")
ax.set_xlabel("temps (s)"); ax.set_ylabel(r"$\theta$ (°)"); ax.legend(fontsize=8); ax.set_title("Effet du gain $K_P$ (échelon 20°)")
save(fig, "fig05_effet_Kp")

# ------------------------------------------------------------------ F6 T1 trois directions
fig, ax = plt.subplots(figsize=(5.8, 3.1)); T1 = []
for v, c in zip((40, 85, 130), (C["blue"], C["green"], C["orange"])):
    r = simulate(P, phi_const(v), 25.0); mm = step_metrics(r, 0.0, band=0.05)
    err_series = np.abs(r["delta"]); idx = np.where(err_series > 1.0)[0]
    t1 = r["t"][idx[-1] + 1] if len(idx) else 0.0
    T1.append(dict(phi=v, final_err=float(np.mean(np.abs(r["delta"][-int(3/P.dt):]))), t_1deg=float(t1), theta=float(r["theta"][-1])))
    ax.plot(r["t"], r["theta"], color=c, label=f"source à {v}°"); ax.axhline(v, color=c, ls=":", lw=.8)
ax.set_xlabel("temps (s)"); ax.set_ylabel(r"$\theta$ (°)"); ax.legend(fontsize=8); ax.set_title("T1 — trois directions (départ à 90°)")
M["T1"] = T1; save(fig, "fig06_T1_trois_directions")

# ------------------------------------------------------------------ F7 T3 saturation & anti-emballement
def phi_sat(t):
    if t < 1: return 90.0
    if t < 5: return 90 + (170 - 90) * (t - 1) / 4
    if t < 25: return 170.0
    return 110.0
fig, ax = plt.subplots(1, 2, figsize=(7.6, 3.0), sharey=True); T3 = {}
for a, aw, ttl in zip(ax, (True, False), ("(a) avec écrêtage de la mémoire", "(b) sans écrêtage (emballement)")):
    r = simulate(P.with_(antiwindup=aw), phi_sat, 45.0)
    a.plot(r["t"], r["phi"], color=C["orange"], label="source")
    a.plot(r["t"], r["theta"], color=C["blue"], label=r"$\theta$")
    a.axhline(160, color=C["red"], ls=":", lw=1); a.axhline(20, color=C["red"], ls=":", lw=1)
    a.set_title(ttl, fontsize=9); a.set_xlabel("temps (s)")
    i25 = int(25 / P.dt); dd = np.abs(r["delta"][i25:]); k = np.where(dd > 1.0)[0]
    T3["aw" if aw else "noaw"] = dict(theta_max=float(r["theta"].max()),
                                      t_recov=float(r["t"][i25 + k[-1] + 1] - 25) if len(k) else 0.0)
ax[0].set_ylabel("angle (°)"); ax[0].legend(fontsize=8, loc="lower right")
M["T3"] = T3; save(fig, "fig07_T3_saturation")
# lumiere hors plage (10 et 170 deg)
T3b = []
for v in (10, 170):
    r = simulate(P, phi_const(v), 40.0); T3b.append(dict(phi=v, theta=float(r["theta"][-1]), max=float(r["theta"].max()), min=float(r["theta"].min())))
M["T3b"] = T3b

# ------------------------------------------------------------------ F8 T4 intensite
def I_cloud(t): return 1.0 if t < 6 else 0.12
def phi2(t): return 60.0 if t < 1 else (80.0 if t < 12 else 100.0)
fig, ax = plt.subplots(2, 1, figsize=(6.4, 4.5), sharex=True, gridspec_kw=dict(height_ratios=[0.6, 2]))
ax[0].plot(np.arange(0, 22, .05), [I_cloud(t) for t in np.arange(0, 22, .05)], color=C["grey"]); ax[0].set_ylabel("$I(t)$")
ax[0].set_title("T4 — chute d'intensité lumineuse (nuage) à t = 6 s, puis échelon de 20° à t = 12 s")
for norm, c, lab in ((True, C["blue"], "$e_L$ normalisée"), (False, C["red"], "différence brute")):
    r = simulate(P.with_(th0=60, normalize=norm), phi2, 22.0, I_fn=I_cloud)
    ax[1].plot(r["t"], r["theta"], color=c, label=lab)
ax[1].plot(r["t"], r["phi"], color=C["black"], ls="--", lw=.8, label="source")
ax[1].set_xlabel("temps (s)"); ax[1].set_ylabel(r"$\theta$ (°)"); ax[1].legend(fontsize=8, loc="lower right")
save(fig, "fig08_T4_intensite")
Is = [0.1, 0.25, 0.5, 1.0, 2.0, 3.0]; T4 = []
for I in Is:
    row = dict(I=I)
    for norm in (True, False):
        r = simulate(P.with_(th0=60, normalize=norm), phi_step(60, 80, 1.0), 30.0, I_fn=lambda t, I=I: I)
        m = step_metrics(r, 1.0)
        row["norm" if norm else "raw"] = dict(t5=(None if np.isnan(m["t_band"]) else float(m["t_band"])),
                                              os=float(m["overshoot_pct"]), err=float(m["final_err"]))
    T4.append(row)
M["T4"] = T4

# ------------------------------------------------------------------ F9 journee acceleree BO vs BF
r_cl_day = simulate(P.with_(th0=40), phi_day(Tday), Tday)
fig, ax = plt.subplots(2, 1, figsize=(6.4, 4.4), sharex=True)
ax[0].plot(r_cl_day["t"], r_cl_day["phi"], color=C["orange"], label="source")
ax[0].plot(r_cl_day["t"], r_cl_day["theta"], color=C["blue"], label="BF")
ax[0].plot(r_ol["t"], r_ol["theta"], color=C["grey"], ls="--", label="BO"); ax[0].set_ylabel("angle (°)"); ax[0].legend(fontsize=8)
ax[0].set_title("Journée accélérée (600 s) : source de 40° à 130°")
ax[1].plot(r_cl_day["t"], r_cl_day["delta"], color=C["blue"], label="BF"); ax[1].plot(r_ol["t"], r_ol["delta"], color=C["grey"], ls="--", label="BO")
ax[1].axhline(5, color=C["red"], ls=":", lw=1); ax[1].axhline(-5, color=C["red"], ls=":", lw=1)
ax[1].set_ylabel("erreur (°)"); ax[1].set_xlabel("temps (s)"); ax[1].legend(fontsize=8)
M["day_cl_err_max"] = float(np.max(np.abs(r_cl_day["delta"][int(2/P.dt):])))
M["day_cl_err_rms"] = float(np.sqrt(np.mean(r_cl_day["delta"][int(2/P.dt):] ** 2)))
phidot_max = 0.5 * 90 * np.pi / Tday
M["day_phidot_max"] = float(phidot_max); M["day_lag_theory"] = float(phidot_max / Ki0)
save(fig, "fig09_journee_BO_BF")

# ------------------------------------------------------------------ F10 P absolu vs P incremental
fig, ax = plt.subplots(figsize=(5.8, 3.1)); ABS = []
cfg = [("incremental", 2, C["blue"], "incrémental $K_P$=2 (retenu)"), ("absolute", 2, C["red"], "absolu $K_P$=2"),
       ("absolute", 30, C["orange"], "absolu $K_P$=30")]
for mode, K, c, lab in cfg:
    row = dict(mode=mode, Kp=K, err=[])
    for v in (40, 85, 130):
        r = simulate(P.with_(mode=mode, Kp=K), phi_const(v), 40.0); row["err"].append(float(r["delta"][-1]))
        if v == 130: ax.plot(r["t"], r["theta"], color=c, label=lab)
    ABS.append(row)
ax.axhline(130, color=C["black"], ls="--", lw=.8, label="source à 130°")
ax.set_xlabel("temps (s)"); ax.set_ylabel(r"$\theta$ (°)"); ax.legend(fontsize=8); ax.set_title("Pourquoi la forme incrémentale ? (source à 130°)")
M["abs_vs_inc"] = ABS; save(fig, "fig10_P_absolu_vs_incremental")

# ------------------------------------------------------------------ F11 bruit & zone morte
fig, ax = plt.subplots(1, 2, figsize=(7.6, 2.9)); NZ = []
for dz, c in ((0.0, C["red"]), (0.02, C["blue"]), (0.05, C["green"])):
    r = simulate(P.with_(e_dz=dz, noise_std=0.02), phi_const(85), 60.0)
    sl = slice(int(10 / P.dt), None)
    NZ.append(dict(dz=dz, rms=float(np.sqrt(np.mean(r["delta"][sl] ** 2))),
                   travel=float(np.sum(np.abs(np.diff(r["theta_c"][sl])))/ (r["t"][-1]-10)),
                   dmax=float(np.max(np.abs(r["delta"][sl])))))
    ax[0].plot(r["t"], r["theta"], color=c, lw=.9, label=f"zone morte = {dz}")
ax[0].set_ylim(80, 90); ax[0].set_xlabel("temps (s)"); ax[0].set_ylabel(r"$\theta$ (°)"); ax[0].legend(fontsize=7)
ax[0].set_title("Bruit de mesure : $\\sigma$ = 0,02", fontsize=9)
ax[1].bar([str(x["dz"]) for x in NZ], [x["travel"] for x in NZ], color=[C["red"], C["blue"], C["green"]])
ax[1].set_xlabel("zone morte $e_{dz}$"); ax[1].set_ylabel("mouvement du servo (°/s)")
M["noise"] = NZ; save(fig, "fig11_bruit_zone_morte")

# ------------------------------------------------------------------ F12 validation du modele lineaire
# Petit echelon (regime lineaire, zone morte nulle, pas de saturation de vitesse).
amp = 2.0
Pl = P.with_(th0=80, rate_max=1e4, e_dz=0.0)
rl = simulate(Pl, phi_step(80, 80 + amp, 1.0), 6.0)
Ki = Ki0
alpha = P.Ts / (P.tau_f + P.Ts)
tau_f_eq = float(-P.Ts / np.log(1 - alpha))      # filtre discret -> constante de temps equivalente
den2 = [P.tau_s, 1.0, Ki]; sys2 = signal.TransferFunction([Ki], den2)
den3 = np.polyadd(np.polymul([1, 0], np.polymul([P.tau_s, 1], [tau_f_eq, 1])), [Ki])   # tau_s tau_f p^3 + ... + Ki
sys3 = signal.TransferFunction([Ki], den3)
tt = np.linspace(0, 5, 1001)
_, y2 = signal.step(sys2, T=tt); _, y3 = signal.step(sys3, T=tt)
ts = rl["t"] - 1.0; mask = ts >= 0
sim_y = (rl["theta"][mask] - 80) / amp
y2i = np.interp(ts[mask], tt, y2); y3i = np.interp(ts[mask], tt, y3)
rng_ = (ts[mask] <= 5)
M["val"] = dict(tau_f_eq=tau_f_eq,
                rms2=float(np.sqrt(np.mean((sim_y - y2i)[rng_] ** 2))), rms3=float(np.sqrt(np.mean((sim_y - y3i)[rng_] ** 2))),
                os_sim=float(sim_y.max() - 1) * 100, os2=float(y2.max() - 1) * 100, os3=float(y3.max() - 1) * 100,
                poles2=[[float(np.real(x)), float(np.imag(x))] for x in np.roots(den2)],
                poles3=[[float(np.real(x)), float(np.imag(x))] for x in np.roots(den3)])
fig, ax = plt.subplots(figsize=(5.8, 3.1))
ax.plot(ts[mask], sim_y, color=C["blue"], label="simulation non linéaire")
ax.plot(tt, y2, color=C["orange"], ls="--", label="modèle 2e ordre simplifié")
ax.plot(tt, y3, color=C["green"], ls=":", lw=1.8, label="modèle 3e ordre (avec filtre)")
ax.set_xlim(0, 3); ax.set_xlabel("temps depuis l'échelon (s)"); ax.set_ylabel(r"$\Delta\theta/\Delta\varphi$")
ax.legend(fontsize=8, loc="lower right"); ax.set_title("Validation du modèle linéaire (échelon de 2°)")
save(fig, "fig12_validation_lineaire")

# ------------------------------------------------------------------ sorties
with open(os.path.join(RES, "metrics.json"), "w") as f:
    json.dump(M, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps(M, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))[:6000])
