"""Controle de collision et de jeu du mecanisme sur la plage mecanique (SAT sur boites).

Les cylindres sont remplaces par leur boite englobante (conservatif).
Resultats : results/collision.json ; code retour 1 en cas de collision.
Usage : python3 cad/check_collision.py   (depuis la racine du depot)
"""
from __future__ import annotations
import itertools, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import model as M

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
EXCLUDE = {  # paires mobile/statique en contact voulu (traversee d'alesage, butee)
    ("Axe passif", "Montant -y (palier)"), ("Axe passif", "Palier bronze"),
    ("Patte de butee", "Butee basse"), ("Patte de butee", "Butee haute")}


def obb(part: M.Part, theta: float):
    """(centre, axes 3x3 (lignes), demi-dimensions) de la boite englobante."""
    if part.kind == "box":
        s = np.array(part.size, float)
    else:
        r, L = part.size[0], part.size[1]
        s = {"x": [L, 2 * r, 2 * r], "y": [2 * r, L, 2 * r], "z": [2 * r, 2 * r, L]}[part.axis]
        s = np.array(s, float)
    c = np.array(part.center, float)
    ax = np.eye(3)
    if part.moving:
        a = np.radians(theta - 90.0)
        Rm = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        c = np.array([0, 0, M.H]) + Rm @ (c - np.array([0, 0, M.H]))
        ax = Rm.T                       # lignes = axes locaux dans le repere monde
    return c, ax, s / 2


def overlap(A, B, margin=0.0):
    ca, Aa, ha = A; cb, Ab, hb = B
    ha = ha + margin
    d = cb - ca
    axes = [*Aa, *Ab, *[np.cross(u, v) for u in Aa for v in Ab]]
    for L in axes:
        n = np.linalg.norm(L)
        if n < 1e-9:
            continue
        L = L / n
        ra = np.sum(ha * np.abs(Aa @ L)); rb = np.sum(hb * np.abs(Ab @ L))
        if abs(d @ L) > ra + rb:
            return False
    return True


def min_clearance(P, thetas):
    """Plus grand jeu m tel qu'il n'y a aucune interference avec boites gonflees de m."""
    stat = [p for p in P if not p.moving]; mov = [p for p in P if p.moving]
    lo, hi = 0.0, 60.0
    def ok(m):
        for th in thetas:
            for a, b in itertools.product(mov, stat):
                if (a.name, b.name) in EXCLUDE:
                    continue
                if overlap(obb(b, th), obb(a, th), m):
                    return False
        return True
    if not ok(0.0):
        return None
    for _ in range(25):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo


def first_contact(P, name_peg, thetas):
    tab = next(p for p in P if p.name == "Patte de butee"); peg = next(p for p in P if p.name == name_peg)
    for th in thetas:
        if overlap(obb(peg, th), obb(tab, th), 0.0):
            return float(th)
    return None


def calibrate_pegs(target_low=M.TH_MECH[0], target_high=M.TH_MECH[1]):
    """Cherche par dichotomie les angles de montage des butees pour que le contact ait lieu a 18/162 deg."""
    out = []
    for target, sign, name in ((target_low, +1, "Butee basse"), (target_high, -1, "Butee haute")):
        lo, hi = (target - 25, target) if sign > 0 else (target, target + 25)   # alpha (deg)
        # on balaye alpha par pas fins et on garde celui dont le contact est le plus proche de la cible
        best = None
        for alpha in np.arange(lo, hi, 0.05):
            P = M.parts(alpha_low=alpha if sign > 0 else 6.5, alpha_high=alpha if sign < 0 else 173.5)
            sweep = np.arange(90, 5, -0.1) if sign > 0 else np.arange(90, 175, 0.1)
            c = first_contact(P, name, sweep)
            if c is not None and (best is None or abs(c - target) < best[0]):
                best = (abs(c - target), float(alpha), c)
        out.append(best)
    return out


if __name__ == "__main__":
    cal = calibrate_pegs()
    a_low, a_high = cal[0][1], cal[1][1]
    P = M.parts(a_low, a_high)
    sweep = np.arange(M.TH_MECH[0], M.TH_MECH[1] + 0.001, 0.5)
    clr = min_clearance(P, sweep)
    c_low = first_contact(P, "Butee basse", np.arange(90, 5, -0.05))
    c_high = first_contact(P, "Butee haute", np.arange(90, 175, 0.05))
    # jeu au socle seul (cas le plus critique), calcule point a point
    base = next(p for p in P if p.name == "Socle")
    zmin = 1e9
    for th in sweep:
        for p in (q for q in P if q.moving):
            V, _ = M.posed(p, th); zmin = min(zmin, V[:, 2].min())
    res = dict(H=M.H, alpha_butee_basse=a_low, alpha_butee_haute=a_high,
               contact_butee_basse=c_low, contact_butee_haute=c_high,
               butees_logicielles=M.TH_SOFT, butees_mecaniques=M.TH_MECH,
               jeu_min_mm=clr, z_min_mobile_mm=float(zmin),
               collision=clr is None,
               couple_balourd_Nm=M.panel_unbalance(),
               couple_servo_Nm=1.8 * 9.81e-2)
    os.makedirs(RES_DIR, exist_ok=True)
    json.dump(res, open(os.path.join(RES_DIR, "collision.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))
    sys.exit(1 if res["collision"] else 0)
