"""Tests de non-régression des critères du cahier des charges (sujet 14)."""
import os, sys
import numpy as np
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tracker import Params, simulate, step_metrics, phi_const, phi_step, small_signal_gain

P = Params()


@pytest.mark.parametrize("phi", [40, 85, 130])
def test_T1_erreur_finale_inferieure_5_deg(phi):
    r = simulate(P, phi_const(phi), 25.0)
    assert abs(r["delta"][-1]) <= 5.0


def test_T2_echelon_20_deg_temps_et_depassement():
    r = simulate(P.with_(th0=60), phi_step(60, 80, 1.0), 10.0)
    m = step_metrics(r, 1.0)
    assert m["t_band"] <= 5.0          # cible : repositionnement <= 5 s
    assert m["overshoot_pct"] <= 10.0  # critere propre au groupe
    assert m["final_err"] <= 5.0


@pytest.mark.parametrize("phi", [5, 10, 170, 175])
def test_T3_butees_jamais_depassees(phi):
    r = simulate(P, phi_const(phi), 40.0)
    assert r["theta"].min() >= P.th_min - 1e-9 and r["theta"].max() <= P.th_max + 1e-9
    assert r["theta_c"].min() >= P.th_min - 1e-9 and r["theta_c"].max() <= P.th_max + 1e-9


def test_T3_antiemballement_accelere_le_retour():
    f = lambda t: 90 + 80 * min(t / 4, 1) if t < 25 else 110.0
    t_rec = {}
    for aw in (True, False):
        r = simulate(P.with_(antiwindup=aw), f, 45.0)
        i = int(25 / P.dt); k = np.where(np.abs(r["delta"][i:]) > 1.0)[0]
        t_rec[aw] = r["t"][i + k[-1] + 1] - 25
    assert t_rec[True] < t_rec[False] / 3


def test_T4_normalisation_rend_le_gain_quasi_independant_de_I():
    gn = [small_signal_gain(I, P) for I in (0.5, 1.0, 3.0)]
    gb = [small_signal_gain(I, P.with_(normalize=False)) for I in (0.5, 1.0, 3.0)]
    assert max(gn) / min(gn) < 1.3
    assert max(gb) / min(gb) > 5.0


def test_boucle_ouverte_ne_corrige_pas():
    r = simulate(P.with_(mode="open", th0=60), phi_const(80), 5.0)
    assert abs(r["delta"][-1] - 20.0) < 1e-6


def test_P_absolu_a_une_erreur_statique_inacceptable():
    r = simulate(P.with_(mode="absolute", Kp=2), phi_const(130), 40.0)
    assert abs(r["delta"][-1]) > 5.0


def test_zone_morte_reduit_le_mouvement_du_servo():
    mv = []
    for dz in (0.0, 0.02):
        r = simulate(P.with_(e_dz=dz, noise_std=0.02), phi_const(85), 40.0)
        mv.append(np.sum(np.abs(np.diff(r["theta_c"][int(10 / P.dt):]))))  # hors transitoire
    assert mv[1] < mv[0] / 5


# ---------------- phase 5 : validation, commandes alternatives ----------------
def test_E4_parametres_30pct_respectent_cdc():
    from tracker import Params, simulate, step_metrics, phi_step
    p0 = Params()
    for name in ("tau_s", "delta_w", "L0"):
        for f in (0.7, 1.3):
            p = p0.with_(th0=60, **{name: getattr(p0, name) * f})
            r = simulate(p, phi_step(60, 80, 1.0), 10.0)
            m = step_metrics(r, 1.0)
            assert m["t_band"] <= 5.0 and m["final_err"] <= 5.0 and m["overshoot_pct"] <= 10.0
            assert r["theta"].min() >= 20 - 1e-9 and r["theta"].max() <= 160 + 1e-9


def test_onoff_bouge_plus_que_P_sous_bruit():
    from tracker import Params, simulate, phi_const
    import numpy as np
    def course(p):
        r = simulate(p.with_(th0=85, noise_std=0.02), phi_const(85), 40.0)
        return np.sum(np.abs(np.diff(r["theta"][r["t"] > 10])))
    p0 = Params()
    assert course(p0.with_(ctrl="onoff")) > 20 * course(p0)


def test_PI_stable_et_butees():
    from tracker import Params, simulate, step_metrics, phi_step, phi_const
    p = Params().with_(ctrl="PI", Ki_c=1.0, th0=60)
    m = step_metrics(simulate(p, phi_step(60, 80, 1.0), 12.0), 1.0)
    assert m["t_band"] <= 5.0 and m["overshoot_pct"] <= 10.0
    r = simulate(p.with_(th0=90), phi_const(170), 20.0)      # source hors plage
    assert r["theta"].max() <= 160 + 1e-9


def test_E4_20pct_et_E5_defaut_silencieux():
    from tracker import Params, simulate, phi_const
    import numpy as np
    p = Params()
    # E5 : LDR gauche coupee -> le panneau derive de ~35 deg avec e_L ~ 0 (defaut silencieux),
    # mais la somme Lg+Ld s'effondre : c'est elle qui permet la detection.
    r = simulate(p.with_(th0=85, fault="g_dark", t_fault=5.0), phi_const(85.0), 30.0)
    assert abs(r["delta"][-1]) > 30 and abs(r["e"][-1]) < 0.05
    assert 20 <= r["theta"].min() and r["theta"].max() <= 160


def test_essai_original_desaccord_LDR_prediction():
    from tracker import Params, simulate, phi_const
    import numpy as np
    p = Params(); g0 = (1.0 / (2 * p.L0 + 1.0 + p.eps)) / p.delta_w
    eta = 0.10; Lg = p.L0 + 0.5
    e0 = eta * Lg / ((2 + eta) * Lg + p.eps)
    pred = -(e0 - p.e_dz) / g0                       # avec zone morte
    r = simulate(p.with_(th0=85, eta=eta), phi_const(85.0), 25.0)
    assert abs(np.mean(r["delta"][r["t"] > 15]) - pred) < 0.1


def test_trois_reglages_ordre():
    from tracker import Params, simulate, step_metrics, phi_step
    m = {kp: step_metrics(simulate(Params().with_(Kp=kp, th0=60), phi_step(60, 80, 1.0), 10.0), 1.0)
         for kp in (1.0, 2.0, 4.0)}
    assert m[1.0]["t_band"] > m[2.0]["t_band"]           # K_P=1 plus lent
    assert m[4.0]["overshoot_pct"] > 10 > m[2.0]["overshoot_pct"]   # K_P=4 hors cahier des charges
