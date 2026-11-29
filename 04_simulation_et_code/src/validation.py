"""Phase 5 -- validation : essais E1-E5, trois reglages, essai original, comparaison des lois.

Usage :  python3 src/validation.py        (depuis la racine du depot)
Sorties : figures/fig13..fig17 (.png/.pdf), results/metrics_validation.json

E1 consigne nominale (3 directions)  E2 deuxieme consigne (echelon de 20 deg)
E3 perturbation (intensite + bruit)  E4 parametres modifies (+-20 %)
E5 saturation et defaut capteur       + trois reglages de K_P + essai original (desaccord des LDR)
Comparaison : tout-ou-rien (hysteresis) / P (retenu) / PI.
Les criteres sont ceux du catalogue (sujet 14) : erreur finale <= 5 deg,
repositionnement de 20 deg en <= 5 s, butees [20, 160] deg, depassement <= 10 %.
"""
from __future__ import annotations
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
from tracker import Params, simulate, step_metrics, phi_const, phi_step, phi_day

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
FIG = FIG_DIR; RES = RES_DIR
os.makedirs(FIG, exist_ok=True); os.makedirs(RES, exist_ok=True)
C = dict(blue="#0072B2", orange="#E69F00", green="#009E73", red="#D55E00",
         purple="#CC79A7", sky="#56B4E9", grey="#555555")
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "savefig.dpi": 200, "axes.titlesize": 10})

# criteres du cahier des charges
SPEC = dict(err_max=5.0, t5_max=5.0, overshoot_max=10.0, th_min=20.0, th_max=160.0)
P0 = Params()


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name + ".png")); fig.savefig(os.path.join(FIG, name + ".pdf"))
    plt.close(fig)


def effort(res, t_from=0.0):
    """Effort de commande : vitesse max de consigne [deg/s] et course totale du servo [deg]."""
    m = res["t"] >= t_from
    thc = res["theta_c"][m]; th = res["theta"][m]
    return dict(rate_c_max=float(np.max(np.abs(np.diff(thc))) / P0.Ts),   # un saut par periode Ts
                travel=float(np.sum(np.abs(np.diff(th)))))


def run_step(p, phi0=60.0, dphi=20.0, t0=1.0, t_end=10.0, **kw):
    r = simulate(p.with_(th0=phi0), phi_step(phi0, phi0 + dphi, t0), t_end, **kw)
    m = step_metrics(r, t0)
    e = effort(r, t0)
    t5 = None if np.isnan(m["t_band"]) else float(m["t_band"])
    return r, dict(t5=t5, os=float(m["overshoot_pct"]), err=float(m["final_err"]),
                   th_min=float(r["theta"].min()), th_max=float(r["theta"].max()), **e)


def meets(d):
    """Vrai si l'essai de repositionnement respecte le cahier des charges."""
    return (d["t5"] is not None and d["t5"] <= SPEC["t5_max"] and d["err"] <= SPEC["err_max"]
            and d["os"] <= SPEC["overshoot_max"]
            and SPEC["th_min"] - 1e-6 <= d["th_min"] and d["th_max"] <= SPEC["th_max"] + 1e-6)


M = {}


# ---------------------------------------------------------------- E1 consigne nominale
E1 = []
for phi in (40.0, 85.0, 130.0):
    r = simulate(P0.with_(th0=90.0), phi_const(phi), 10.0)
    E1.append(dict(phi=phi, err=float(np.mean(np.abs(r["delta"][r["t"] >= 7]))),
                   theta_final=float(r["theta"][-1])))
M["E1"] = E1

# ---------------------------------------------------------------- E2 deuxieme consigne
r2, M["E2"] = run_step(P0)
M["E2"]["ok"] = bool(meets(M["E2"]))
# aller-retour : 60 -> 80 -> 60 (deuxieme consigne dans l'autre sens)
r2b = simulate(P0.with_(th0=60), lambda t: 60.0 if t < 1 else (80.0 if t < 6 else 60.0), 12.0)
m2b = step_metrics({**r2b, "phi": np.where(r2b["t"] < 6, 80.0, 60.0)}, 6.0)
M["E2"]["retour"] = dict(t5=None if np.isnan(m2b["t_band"]) else float(m2b["t_band"]),
                         os=float(m2b["overshoot_pct"]), err=float(m2b["final_err"]))

# ---------------------------------------------------------------- E3 perturbations
I_drop = lambda t: 1.0 if t < 4.0 else 0.2
r3b = simulate(P0.with_(th0=60), phi_step(60, 80, 6.0), 14.0, I_fn=I_drop)
m3b = step_metrics(r3b, 6.0)
r3c = simulate(P0.with_(th0=60, noise_std=0.02), phi_step(60, 80, 1.0), 12.0, I_fn=I_drop)
m3c = step_metrics(r3c, 1.0)
tv = lambda m: None if np.isnan(m["t_band"]) else float(m["t_band"])
M["E3"] = dict(
    echelon_apres_chute=dict(t5=tv(m3b), os=float(m3b["overshoot_pct"]), err=float(m3b["final_err"])),
    chute_bruit=dict(t5=tv(m3c), os=float(m3c["overshoot_pct"]), err=float(m3c["final_err"])))
fig, ax = plt.subplots(1, 2, figsize=(7.6, 3.0))
for a, r, ttl in ((ax[0], r3b, "(a) chute d'intensité puis échelon de 20°"),
                  (ax[1], r3c, r"(b) échelon avec bruit ($\sigma=0{,}02$) et chute d'intensité")):
    a.plot(r["t"], r["phi"], color=C["orange"], label=r"source $\varphi$")
    a.plot(r["t"], r["theta"], color=C["blue"], label=r"panneau $\theta$")
    a.set_xlabel("temps (s)"); a.set_title(ttl, fontsize=9); a.legend(loc="lower right")
ax[0].axvline(4.0, color=C["grey"], ls=":"); ax[0].text(4.1, 70, "$I$ : 1 → 0,2", fontsize=8)
ax[0].set_ylabel("angle (°)")
save(fig, "fig13_E3_perturbations")

# ---------------------------------------------------------------- E4 parametres +-20 %
def e4_table(frac):
    cases = [("nominal", {})]
    for name, nom in (("tau_s", P0.tau_s), ("delta_w", P0.delta_w), ("L0", P0.L0)):
        for f in (1 - frac, 1 + frac):
            cases.append((f"{name} x{f:.1f}", {name: nom * f}))
    return cases

def run_e4(frac, plot=None):
    out = []
    for lab, kw in e4_table(frac):
        r, d = run_step(P0.with_(**kw))
        out.append(dict(cas=lab, ok=bool(meets(d)), **d))
        if plot is not None:
            for a, name in zip(plot, ("tau_s", "delta_w", "L0")):
                if lab == "nominal" or lab.startswith(name):
                    col = C["grey"] if lab == "nominal" else (C["blue"] if f"x{1-frac:.1f}" in lab else C["red"])
                    a.plot(r["t"], r["theta"], color=col, lw=1.2, label=lab)
    return out

fig, ax = plt.subplots(1, 3, figsize=(8.0, 2.8), sharey=True)
M["E4"] = run_e4(0.20, plot=ax)
for a, name in zip(ax, ("tau_s", "delta_w", "L0")):
    a.axhline(80, color=C["grey"], ls=":", lw=.8)
    a.set_title({"tau_s": r"$\tau_s$ (servo)", "delta_w": r"$\delta_w$ (cloison)", "L0": r"$L_0$ (diffuse)"}[name])
    a.set_xlim(0, 5); a.set_xlabel("temps (s)"); a.legend(fontsize=7, loc="lower right")
ax[0].set_ylabel(r"angle $\theta$ (°)")
save(fig, "fig14_E4_parametres")
M["E4_stress30"] = run_e4(0.30)
rng = np.random.default_rng(2026)
def monte_carlo(frac, n=200):
    MC = []
    for _ in range(n):
        f = rng.uniform(1 - frac, 1 + frac, 3)
        _, d = run_step(P0.with_(tau_s=P0.tau_s * f[0], delta_w=P0.delta_w * f[1], L0=P0.L0 * f[2]))
        MC.append(d)
    t5 = np.array([np.inf if d["t5"] is None else d["t5"] for d in MC])
    return dict(n=n, ok_pct=100.0 * float(np.mean([meets(d) for d in MC])), t5_max=float(t5.max()),
                os_max=float(max(d["os"] for d in MC)), err_max=float(max(d["err"] for d in MC)))
M["E4_mc20"] = monte_carlo(0.20); M["E4_mc30"] = monte_carlo(0.30)

# ---------------------------------------------------------------- E5 saturation et defaut
# (a) source hors plage puis retour (butees + anti-emballement)
def phi_out(t): return 170.0 if t < 20 else 110.0
r5a = simulate(P0.with_(th0=90), phi_out, 40.0)
r5a_nw = simulate(P0.with_(th0=90, antiwindup=False), phi_out, 40.0)
def t_back(r):
    i = np.where((r["t"] > 20) & (np.abs(r["theta"] - 110) <= 1.0))[0]
    return float(r["t"][i[0]] - 20) if len(i) else None
M["E5_sat"] = dict(theta_max=float(r5a["theta"].max()), t_retour=t_back(r5a),
                   t_retour_sans_antiwindup=t_back(r5a_nw))
# (b) defaut : LDR gauche ou droite coupee a t = 5 s (source fixe a 85 deg)
E5f = []
fig, ax = plt.subplots(1, 3, figsize=(8.4, 2.9))
for lab, flt, col in (("LDR gauche coupée", "g_dark", C["red"]), ("LDR droite coupée", "d_dark", C["purple"])):
    r = simulate(P0.with_(th0=85, fault=flt, t_fault=5.0), phi_const(85.0), 30.0)
    S = None
    # somme des eclairements lue (detection) : reconstruite a partir de e_L n'est pas possible ; on la calcule
    from tracker import optical
    Lg, Ld = optical(r["delta"], r["I"], P0)
    if flt == "g_dark": Lg = np.where(r["t"] >= 5.0, P0.L0, Lg)
    else: Ld = np.where(r["t"] >= 5.0, P0.L0, Ld)
    S = Lg + Ld
    ax[0].plot(r["t"], r["theta"], color=col, label=lab)
    ax[1].plot(r["t"], r["e"], color=col, label=lab)
    ax[2].plot(r["t"], S, color=col, label=lab)
    E5f.append(dict(defaut=lab, theta_final=float(r["theta"][-1]), erreur_finale=float(r["delta"][-1]),
                    e_L_final=float(r["e"][-1]), somme_avant=float(S[int(4.5 / 0.005)]),
                    somme_apres=float(S[-1]), th_min=float(r["theta"].min()), th_max=float(r["theta"].max())))
ax[0].axhline(85, color=C["grey"], ls=":", lw=.8); ax[0].set_ylabel(r"$\theta$ (°)")
ax[0].set_title(r"(a) angle ($\varphi$ = 85°)", fontsize=9); ax[1].set_title(r"(b) erreur optique $e_L$", fontsize=9)
ax[2].set_title(r"(c) somme $L_g+L_d$", fontsize=9)
for a in ax: a.set_xlabel("temps (s)"); a.axvline(5, color=C["grey"], ls=":", lw=.8)
ax[0].legend(fontsize=7, loc="center right")
save(fig, "fig16_E5_defaut_capteur")
M["E5_defaut"] = E5f
fig, ax = plt.subplots(figsize=(4.4, 2.9))
ax.plot(r5a["t"], r5a["phi"], color=C["orange"], ls="--", label=r"source $\varphi$")
ax.plot(r5a["t"], r5a["theta"], color=C["blue"], label="avec écrêtage (anti-emballement)")
ax.plot(r5a_nw["t"], r5a_nw["theta"], color=C["red"], lw=1, label="sans écrêtage")
ax.axhline(160, color="k", lw=.6); ax.set_xlabel("temps (s)"); ax.set_ylabel(r"$\theta$ (°)")
ax.set_title("E5 : source hors plage puis retour"); ax.legend(fontsize=7, loc="lower right")
save(fig, "fig17_E5_saturation")

# ---------------------------------------------------------------- trois reglages de K_P
def poles(Kp, p=P0):
    from tracker import small_signal_gain
    Ki = Kp * small_signal_gain(p.I_nom, p) / p.Ts
    tf = -p.Ts / np.log(1 - p.Ts / (p.tau_f + p.Ts))
    r = np.roots([p.tau_s * tf, p.tau_s + tf, 1.0, Ki])
    Ki_crit = 1 / p.tau_s + 1 / tf
    return r, Ki / (small_signal_gain(p.I_nom, p) / p.Ts) * (Ki_crit / Ki)

REG = [("A : lent", P0.with_(Kp=1.0)), ("B : retenu", P0.with_(Kp=2.0)), ("C : rapide", P0.with_(Kp=4.0))]
reglages = []
fig, ax = plt.subplots(1, 2, figsize=(7.6, 3.0))
for (lab, p), c in zip(REG, (C["orange"], C["blue"], C["red"])):
    r, d = run_step(p)
    rn = simulate(p.with_(th0=85, noise_std=0.02), phi_const(85.0), 60.0)
    rt, kp_crit = poles(p.Kp)
    reglages.append(dict(reglage=lab, Kp=p.Kp, t5=d["t5"], os=d["os"], err=d["err"],
                         rate_c_max=d["rate_c_max"],
                         bruit_course=float(effort(rn, 10.0)["travel"] / 50.0),
                         bruit_rms=float(np.sqrt(np.mean(rn["delta"][rn["t"] > 10] ** 2))),
                         pole_dom=float(np.max(rt.real)), marge_gain=float(kp_crit / p.Kp),
                         ok=bool(meets(d))))
    ax[0].plot(r["t"], r["theta"], color=c, label=f"{lab} ($K_P$={p.Kp:g}°)")
    ax[1].plot(r["t"], r["theta_c"], color=c, label=lab)
ax[0].plot(r["t"], r["phi"], color=C["grey"], ls=":", lw=.9)
ax[0].set_xlim(0, 6); ax[1].set_xlim(0.8, 3.5)
ax[0].set_xlabel("temps (s)"); ax[0].set_ylabel(r"$\theta$ (°)"); ax[0].set_title(r"(a) angle $\theta$")
ax[1].set_xlabel("temps (s)"); ax[1].set_title(r"(b) consigne $\theta_c$ (effort de commande)")
ax[0].legend(fontsize=7, loc="lower right")
save(fig, "fig18_trois_reglages")
M["reglages"] = reglages

# ---------------------------------------------------------------- essai original : desaccord des LDR
p_eq = P0.with_(th0=85)
g0 = (P0.I_nom / (2 * P0.L0 + P0.I_nom + P0.eps)) / P0.delta_w
orig = []
for eta in (0.05, 0.10, 0.20, -0.10):
    r = simulate(p_eq.with_(eta=eta), phi_const(85.0), 25.0)
    Lg = P0.L0 + P0.I_nom / 2
    e0 = eta * Lg / ((2 + eta) * Lg + P0.eps)          # e_L a delta = 0
    pred_naif = -e0 / g0                                # sans zone morte
    pred_dz = -(e0 - np.sign(e0) * P0.e_dz) / g0 if abs(e0) > P0.e_dz else 0.0
    orig.append(dict(eta=eta, e0=float(e0), pred_naif=float(pred_naif), pred_zm=float(pred_dz),
                     sim=float(np.mean(r["delta"][r["t"] > 15]))))
M["original"] = orig
fig, ax = plt.subplots(figsize=(4.6, 2.9))
etas = np.linspace(-0.25, 0.25, 51); sim_off = []
for eta in etas:
    r = simulate(p_eq.with_(eta=eta), phi_const(85.0), 15.0)
    sim_off.append(np.mean(r["delta"][r["t"] > 10]))
Lg = P0.L0 + P0.I_nom / 2
e0s = etas * Lg / ((2 + etas) * Lg + P0.eps)
ax.plot(etas * 100, -e0s / g0, color=C["orange"], ls="--", label="prédiction sans zone morte")
ax.plot(etas * 100, np.where(np.abs(e0s) > P0.e_dz, -(e0s - np.sign(e0s) * P0.e_dz) / g0, 0.0),
        color=C["green"], ls="-.", label="prédiction avec zone morte")
ax.plot(etas * 100, sim_off, color=C["blue"], label="simulation")
ax.set_xlabel(r"désaccord de sensibilité $\eta$ (%)"); ax.set_ylabel(r"erreur statique $\varphi-\theta$ (°)")
ax.legend(fontsize=7); ax.set_title("Essai original : désaccord des deux LDR")
save(fig, "fig19_essai_original")

# ---------------------------------------------------------------- comparaison des lois
CTRL = [("Tout-ou-rien (pas 0,5°)", P0.with_(ctrl="onoff", h_step=0.5)),
        ("P (retenu, $K_P$=2°)", P0.with_(ctrl="P")),
        ("PI ($K_P$=2°, $K_{ic}$=1)", P0.with_(ctrl="PI", Ki_c=1.0))]
cols = [C["orange"], C["blue"], C["green"]]
comp = []
fig, ax = plt.subplots(1, 2, figsize=(7.6, 3.0))
for (lab, p), c in zip(CTRL, cols):
    r, d = run_step(p, t_end=12.0)
    rd = simulate(p.with_(th0=40.0), phi_day(600.0), 600.0)
    rn = simulate(p.with_(th0=85.0, noise_std=0.02), phi_const(85.0), 60.0)
    en = effort(rn, 10.0)
    comp.append(dict(loi=lab, t5=d["t5"], os=d["os"], err=d["err"], rate_c_max=d["rate_c_max"],
                     day_err_max=float(np.max(np.abs(rd["delta"][rd["t"] > 5]))),
                     noise_err_rms=float(np.sqrt(np.mean(rn["delta"][rn["t"] > 10] ** 2))),
                     noise_travel=en["travel"] / 50.0))
    ax[0].plot(r["t"], r["theta"], color=c, label=lab)
    ax[1].plot(rn["t"], rn["theta"], color=c, label=lab)
ax[0].plot(r["t"], r["phi"], color=C["grey"], ls=":", lw=.9)
ax[0].set_xlim(0, 8); ax[0].set_xlabel("temps (s)"); ax[0].set_ylabel(r"angle $\theta$ (°)")
ax[0].set_title("(a) échelon de 20°"); ax[0].legend(fontsize=7, loc="lower right")
ax[1].set_ylim(83, 87); ax[1].set_xlim(10, 60); ax[1].set_xlabel("temps (s)")
ax[1].set_title("(b) source fixe à 85°, bruit $\\sigma=0{,}02$")
save(fig, "fig15_comparaison_lois")
M["comparaison"] = comp
rows = []
for kic in (0.0, 0.5, 1.0, 2.0, 4.0, 8.0):
    _, d = run_step(P0.with_(ctrl="PI", Ki_c=kic), t_end=15.0)
    rows.append(dict(Ki_c=kic, t5=d["t5"], os=d["os"], err=d["err"]))
M["pi_sweep"] = rows

# ---------------------------------------------------------------- bilan
M["bilan"] = dict(
    T1_err_max=max(e["err"] for e in E1), T2_t5=M["E2"]["t5"], T2_os=M["E2"]["os"],
    butees=bool(M["E5_sat"]["theta_max"] <= 160 + 1e-6),
    E4_20_ok=bool(all(e["ok"] for e in M["E4"])), E4_30_ok=bool(all(e["ok"] for e in M["E4_stress30"])))
with open(os.path.join(RES, "metrics_validation.json"), "w", encoding="utf8") as f:
    json.dump(M, f, indent=1, ensure_ascii=False)
if __name__ == "__main__":
    for k in ("E2", "E3", "E4_mc20", "E4_mc30", "E5_sat", "bilan"): print(k, json.dumps(M[k], ensure_ascii=False)[:400])
    for e in M["E4"]: print(e["cas"], e["ok"], e["t5"], round(e["os"], 1), round(e["err"], 2))
    for e in M["E5_defaut"]: print(e)
    for e in reglages: print(e)
    for e in orig: print(e)
