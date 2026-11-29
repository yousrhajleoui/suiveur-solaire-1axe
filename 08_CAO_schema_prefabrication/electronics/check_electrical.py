"""Verifications electriques du schema (diviseurs LDR, CAN, alimentation du servo, protections).

Usage : python3 electronics/check_electrical.py -> results/electrique.json, figures/fig23_diviseur_ldr.*
Hypotheses (a reconfirmer sur les fiches) : GL5528 : R(10 lux) ~ 20 kOhm (10-20 kOhm), gamma = 0,7,
SG90 : 4,8-6 V, courant de blocage ~ 650 mA (marge 1 A), carte a 5 V / CAN 10 bits.
"""
import json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
VCC, RF = 5.0, 4700.0
R10, GAMMA = 20e3, 0.7
R_dark = 1e6


def r_ldr(E):                         # loi de puissance de la fiche (10-100 lux)
    return R10 * (np.asarray(E, float) / 10.0) ** (-GAMMA)


def v_div(E, rf=RF):                  # LDR vers Vcc, Rf vers GND : V augmente avec l'eclairement
    return VCC * rf / (rf + r_ldr(E))


E = np.logspace(0.5, 4, 300)
V = v_div(E)
res = {}
res["V_10lux"] = float(v_div(10)); res["V_100lux"] = float(v_div(100)); res["V_1000lux"] = float(v_div(1000))
res["V_obscurite"] = float(VCC * RF / (RF + R_dark))
res["LSB_mV"] = 1000 * VCC / 1023
# puissance dissipee maximale dans une LDR (pire cas : R_ldr = Rf)
res["P_LDR_max_mW"] = 1000 * (VCC / (2 * RF)) ** 2 * RF
res["P_LDR_limite_mW"] = 100.0
res["I_pont_max_mA"] = 1000 * VCC / (RF + float(r_ldr(1e4)))
# alimentation
I_servo_stall, I_servo_idle, I_mcu = 0.650, 0.010, 0.050
res["courant_servo_blocage_A"] = I_servo_stall
res["alim_servo_dimensionnee_A"] = 1.0
res["marge_alim_servo"] = res["alim_servo_dimensionnee_A"] / I_servo_stall
res["alim_logique_dimensionnee_A"] = 0.5
res["marge_alim_logique"] = res["alim_logique_dimensionnee_A"] / (I_mcu + 0.002)
# condensateur de decouplage servo : chute admissible 0,2 V pendant un appel de 650 mA
# pendant t_rep = 100 us (hypothese : temps de reponse de l'alimentation + cablage)
t_rep = 100e-6
C_req = I_servo_stall * t_rep / 0.2
res["C_decouplage_min_uF"] = 1e6 * C_req
res["C_choisi_uF"] = 1000.0
res["marge_C"] = res["C_choisi_uF"] / res["C_decouplage_min_uF"]
res["t_rep_us"] = 1e6 * t_rep
# resistance serie sur le signal PWM (limitation du courant de la broche)
res["R_serie_PWM_ohm"] = 220
# sensibilite differentielle : variation relative de V pour +-10 % d'eclairement autour de 100 lux
dV = (v_div(110) - v_div(90)) / v_div(100)
res["dV_rel_pm10pct"] = float(dV)
json.dump(res, open(os.path.join(RES_DIR, "electrique.json"), "w"), indent=1)

fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.9))
ax[0].semilogx(E, V, color="#0072B2"); ax[0].axhline(VCC, color="k", lw=.6, ls=":")
ax[0].set_xlabel("éclairement (lux)"); ax[0].set_ylabel("tension $V_{ADC}$ (V)")
ax[0].set_title("Pont diviseur : $R_f$ = 4,7 kΩ, 5 V")
ax[1].loglog(E, r_ldr(E) / 1e3, color="#D55E00"); ax[1].set_xlabel("éclairement (lux)")
ax[1].set_ylabel("$R_{LDR}$ (kΩ)"); ax[1].set_title("Loi de puissance ($\\gamma$ = 0,7)")
for a in ax: a.grid(alpha=.3)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(FIG_DIR, "fig23_diviseur_ldr." + ext), dpi=200)
print(json.dumps(res, indent=1))
