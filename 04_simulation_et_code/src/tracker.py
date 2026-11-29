"""Suiveur solaire à un axe (sujet 14) -- modèle et simulation.

Modèle (voir rapport 02_Phases_3_4) :
  - optique : deux LDR séparées par une cloison, erreur normalisée
        e_L = (Lg - Ld) / (Lg + Ld + eps),   delta = phi - theta
  - servo   : tau_s * dtheta/dt + theta = theta_c, avec limitation de vitesse
              et butées mécaniques [th_min, th_max]
  - loi de commande échantillonnée (période Ts), P externe avec filtre,
    zone morte et saturation.
Les angles sont en degrés, le temps en secondes.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import numpy as np


@dataclass(frozen=True)
class Params:
    # --- servo (hypothèses issues de la fiche SG90 : 0,1 s / 60 deg a 4,8 V) ---
    tau_s: float = 0.08      # constante de temps equivalente du servo [s]
    rate_max: float = 400.0  # vitesse max de l'axe en charge [deg/s]
    th_min: float = 20.0     # butee basse [deg]
    th_max: float = 160.0    # butee haute [deg]
    th0: float = 90.0        # position initiale du panneau [deg]
    # --- optique ---
    delta_w: float = 12.0    # largeur de la zone de transition de la cloison [deg]
    L0: float = 0.05         # lumiere diffuse commune aux 2 LDR (normalisee)
    eps: float = 0.01        # terme anti-division par zero
    I_nom: float = 1.0       # intensite nominale (normalisee)
    # --- convertisseur / bruit ---
    L_fs: float = 4.0        # pleine echelle du CAN (en unites de L)
    adc_bits: int = 10
    noise_std: float = 0.0   # bruit de mesure sur chaque L (unites de L)
    seed: int = 0
    # --- commande ---
    Ts: float = 0.05         # periode d'echantillonnage [s]
    Kp: float = 2.0          # gain P [deg par unite de e_L]
    e_dz: float = 0.02       # zone morte sur e_L
    tau_f: float = 0.10      # filtre passe-bas sur e_L [s] (0 = pas de filtre)
    mode: str = "incremental"  # 'incremental' | 'meas' | 'absolute' | 'open'
    ctrl: str = "P"          # loi sur l'increment : 'P' (retenue) | 'PI' | 'onoff' (hysteresis)
    Ki_c: float = 0.0        # PI : gain integral supplementaire [deg/s par unite de e_L]
    h_step: float = 0.5      # tout-ou-rien : pas de consigne par periode [deg]
    # --- defauts capteurs (phase 5) ---
    eta: float = 0.0         # desaccord de sensibilite : Lg lue (1+eta) fois trop forte
    fault: str = ""          # '' | 'g_dark' (LDR gauche coupee) | 'd_dark' (LDR droite coupee)
    t_fault: float = 1e9     # instant d'apparition du defaut [s]
    normalize: bool = True   # True : e_L normalisee ; False : difference brute
    antiwindup: bool = True  # True : la memoire de consigne est ecretee aux butees
    theta_abs_ref: float = 90.0  # centre pour le mode 'absolute'
    dt: float = 0.005        # pas de simulation [s] (Ts/dt doit etre entier)

    def with_(self, **kw) -> "Params":
        return replace(self, **kw)


def optical(delta, I, p: Params):
    """Eclairements (Lg, Ld) des deux LDR pour un desalignement delta=phi-theta."""
    s = 0.5 * (1.0 + np.tanh(delta / p.delta_w))
    return p.L0 + I * s, p.L0 + I * (1.0 - s)


def e_static(delta, I, p: Params):
    """Caractéristique statique e_L(delta) sans bruit ni quantification."""
    Lg, Ld = optical(delta, I, p)
    if p.normalize:
        return (Lg - Ld) / (Lg + Ld + p.eps)
    return (Lg - Ld) / p.I_nom


def small_signal_gain(I, p: Params):
    """Pente g = de_L/ddelta en delta=0 [1/deg]."""
    if p.normalize:
        return (I / (2 * p.L0 + I + p.eps)) / p.delta_w
    return (I / p.I_nom) / p.delta_w


def simulate(p: Params, phi_fn, t_end, I_fn=None, theta_c_fn=None):
    """Simulation temporelle. phi_fn(t) : angle de la source ; I_fn(t) : intensite.

    mode 'open' : pas de retour optique, theta_c = theta_c_fn(t) (ou th0).
    """
    rng = np.random.default_rng(p.seed)
    n_sub = int(round(p.Ts / p.dt))
    assert abs(n_sub * p.dt - p.Ts) < 1e-12, "Ts doit etre multiple de dt"
    N = int(round(t_end / p.dt)) + 1
    t = np.arange(N) * p.dt
    th = np.empty(N); thc = np.empty(N); e_raw = np.empty(N); e_f_arr = np.empty(N)
    I_arr = np.empty(N); phi = np.array([phi_fn(x) for x in t])
    th_k = float(np.clip(p.th0, p.th_min, p.th_max))
    thc_k = th_k
    thc_mem = th_k           # memoire non ecretee (utile si antiwindup=False)
    e_f = 0.0
    e_int = 0.0              # etat integral (ctrl='PI')
    alpha = 1.0 if p.tau_f <= 0 else p.Ts / (p.tau_f + p.Ts)
    q = 2 ** p.adc_bits - 1
    a_servo = np.exp(-p.dt / p.tau_s)
    for i in range(N):
        I = p.I_nom if I_fn is None else I_fn(t[i])
        I_arr[i] = I
        if i % n_sub == 0:                       # instant d'echantillonnage
            if p.mode == "open":
                thc_k = float(np.clip(theta_c_fn(t[i]) if theta_c_fn else p.th0,
                                      p.th_min, p.th_max))
                e = 0.0
            else:
                Lg, Ld = optical(phi[i] - th_k, I, p)
                Lg *= (1.0 + p.eta)
                if t[i] >= p.t_fault:
                    if p.fault == "g_dark": Lg = p.L0
                    elif p.fault == "d_dark": Ld = p.L0
                if p.noise_std > 0:
                    Lg += rng.normal(0, p.noise_std); Ld += rng.normal(0, p.noise_std)
                # quantification CAN
                Lg = np.round(np.clip(Lg / p.L_fs, 0, 1) * q) / q * p.L_fs
                Ld = np.round(np.clip(Ld / p.L_fs, 0, 1) * q) / q * p.L_fs
                e = (Lg - Ld) / (Lg + Ld + p.eps) if p.normalize else (Lg - Ld) / p.I_nom
                e_f += alpha * (e - e_f)
                ec = 0.0 if abs(e_f) <= p.e_dz else e_f - np.sign(e_f) * p.e_dz
                if p.mode == "incremental":
                    base = thc_k if p.antiwindup else thc_mem  # memoire de consigne
                elif p.mode == "meas":
                    base = th_k                  # angle mesure (potentiometre)
                elif p.mode == "absolute":
                    base = p.theta_abs_ref
                else:
                    raise ValueError(p.mode)
                if p.ctrl == "P":
                    inc = p.Kp * ec
                elif p.ctrl == "PI":
                    # l'ecretage de la consigne sert aussi d'anti-emballement de l'integrateur
                    e_int += ec * p.Ts
                    inc = p.Kp * ec + p.Ki_c * e_int * p.Ts
                elif p.ctrl == "onoff":
                    inc = p.h_step * np.sign(ec)
                else:
                    raise ValueError(p.ctrl)
                thc_mem = base + inc
                thc_k = float(np.clip(thc_mem, p.th_min, p.th_max))
                if p.ctrl == "PI" and thc_mem != thc_k:
                    e_int -= (thc_mem - thc_k) / max(p.Ki_c * p.Ts, 1e-12) if p.Ki_c > 0 else 0.0
            e_cur = e
        th[i] = th_k; thc[i] = thc_k; e_raw[i] = e_cur; e_f_arr[i] = e_f
        # servo : premier ordre + limite de vitesse + butees
        d = (thc_k - th_k) * (1 - a_servo)
        lim = p.rate_max * p.dt
        th_k = float(np.clip(th_k + np.clip(d, -lim, lim), p.th_min, p.th_max))
    return dict(t=t, phi=phi, theta=th, theta_c=thc, e=e_raw, e_f=e_f_arr,
                delta=phi - th, I=I_arr)


def step_metrics(res, t_event, band=0.05, tail=3.0):
    """Metriques sur un echelon de la source a t_event.

    t_band : instant (apres t_event) a partir duquel |theta - phi_final| reste
             dans +-band*|echelon| ; depassement en % de l'echelon ;
             erreur finale = moyenne de |delta| sur les `tail` dernieres secondes.
    """
    t, th, phi = res["t"], res["theta"], res["phi"]
    i0 = int(np.searchsorted(t, t_event))
    phi_f = phi[-1]
    phi_i = phi[max(i0 - 1, 0)]
    step = phi_f - phi_i
    th_i = th[max(i0 - 1, 0)]
    err = np.abs(th[i0:] - phi_f)
    tol = band * abs(step)
    out_of_band = np.where(err > tol)[0]
    t_band = np.nan if (len(out_of_band) and out_of_band[-1] == len(err) - 1) \
        else (0.0 if len(out_of_band) == 0 else t[i0 + out_of_band[-1] + 1] - t_event)
    sgn = np.sign(step)
    over = max(0.0, np.max((th[i0:] - phi_f) * sgn)) / abs(step) * 100.0 if step else 0.0
    mask = t >= t[-1] - tail
    e_fin = float(np.mean(np.abs(phi[mask] - th[mask])))
    return dict(step=step, t_band=t_band, overshoot_pct=over, final_err=e_fin,
                theta_final=float(th[-1]), th_start=th_i)


# ---------------- scenarios de reference ---------------------------------
def phi_const(v):
    return lambda t: v


def phi_step(v0, v1, t0):
    return lambda t: v0 if t < t0 else v1


def phi_day(T, a=40.0, b=130.0):
    """Journee accelérée : l'angle lumineux va de a à b en T secondes (loi en cosinus)."""
    mid, amp = 0.5 * (a + b), 0.5 * (b - a)
    return lambda t: mid - amp * np.cos(np.pi * min(max(t / T, 0.0), 1.0))
