"""Modele CAO parametrique du suiveur solaire a un axe (unites : mm, angles : deg).

Source unique de la geometrie : sert au controle de collision (check_collision.py),
aux rendus et plans (render.py), a la video (make_video.py) et a l'export
OBJ / macro FreeCAD / script Blender (export.py).

Repere : x horizontal (plan de rotation), y = direction de l'axe, z vertical.
theta = angle de la NORMALE du panneau depuis l'horizontale (comme dans le modele
de simulation) : theta = 90 deg -> panneau horizontal ; 20 / 160 deg -> panneau
presque vertical. Le groupe mobile est dessine a theta = 90 deg puis tourne de
(theta - 90) deg autour de l'axe y passant par (x=0, z=H).
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np

H = 75.0                 # hauteur de l'axe au-dessus du dessus du socle
TH_SOFT = (20.0, 160.0)  # butees logicielles (cahier des charges)
TH_MECH = (18.0, 162.0)  # butees mecaniques (2 deg au-dela : le servo ne cale pas dessus)


@dataclass
class Part:
    name: str
    kind: str                # 'box' | 'cyl'
    center: tuple            # (x, y, z) a theta = 90 deg
    size: tuple              # box : (sx, sy, sz) ; cyl : (r, length, 0)
    axis: str = "y"          # cyl : axe 'x' | 'y' | 'z'
    moving: bool = False
    material: str = ""
    note: str = ""
    color: str = "#999999"


def parts(alpha_low: float = 6.5, alpha_high: float = 173.5) -> list[Part]:
    """alpha_* : positions angulaires (deg) des deux butees sur le montant (-y)."""
    P: list[Part] = []
    # ---- statique -------------------------------------------------------
    P.append(Part("Socle", "box", (0, 0, -3), (100, 150, 6), material="Aluminium 6 mm", color="#8c8c8c"))
    for s, nm in ((+1, "Montant +y (servo)"), (-1, "Montant -y (palier)")):
        P.append(Part(nm, "box", (0, s * 45, (H + 30) / 2), (56, 8, H + 30),
                      material="Aluminium 3 mm plie / PLA 8 mm", color="#b0b0b0"))
    P.append(Part("Servo SG90", "box", (5.35, 60.35, H), (22.5, 22.7, 12.2),
                  material="Servo SG90 (axe de sortie selon -y)", color="#2a6fb0",
                  note="axe de sortie decale de 5,35 mm : le corps est decale pour aligner l'arbre sur l'axe"))
    P.append(Part("Palier bronze", "cyl", (0, -45, H), (5.0, 8.0, 0), axis="y",
                  material="Bague bronze fritte 6x10x8", color="#c08a3e"))
    for a, nm in ((alpha_low, "Butee basse"), (alpha_high, "Butee haute")):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        P.append(Part(nm, "cyl", (20 * c, -52.0, H + 20 * s), (2.0, 6.0, 0), axis="y",
                      material="Goujon acier Ø4", color="#d04a4a"))
    # ---- mobile (theta = 90 deg) -------------------------------------------
    P.append(Part("Panneau", "box", (0, 0, H + 5), (100, 70, 4), moving=True,
                  material="Cellule/plaque 100x70x4 (m <= 80 g)", color="#1f3b73"))
    for s, nm in ((+1, "Bloc d'extremite +y"), (-1, "Bloc d'extremite -y")):
        P.append(Part(nm, "box", (0, s * 37, H + 0.5), (12, 4, 13), moving=True,
                      material="Aluminium / PLA", color="#7a7a7a"))
    P.append(Part("Cloison", "box", (0, 0, H + 7 + 12.5), (3, 40, 25), moving=True,
                  material="PLA noir mat 3 mm", color="#222222"))
    for s, nm in ((+1, "LDR droite"), (-1, "LDR gauche")):
        P.append(Part(nm, "cyl", (s * 7.0, 0, H + 7 + 1.5), (2.6, 3.0, 0), axis="z", moving=True,
                      material="LDR GL5528 Ø5,2", color="#d9a441"))
    P.append(Part("Cor de servo", "cyl", (0, 39.75, H), (10.0, 1.5, 0), axis="y", moving=True,
                  material="Palonnier SG90", color="#e0e0e0"))
    P.append(Part("Axe passif", "cyl", (0, -47.0, H), (3.0, 16.0, 0), axis="y", moving=True,
                  material="Acier Ø6 h6, L=16", color="#555555"))
    P.append(Part("Patte de butee", "box", (0, -50.5, H + 10), (4, 2.0, 20), moving=True,
                  material="Acier 2 mm", color="#d04a4a"))
    return P


# ---------------------------------------------------------------- maillage
def _box_mesh(c, s):
    cx, cy, cz = c; hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    V = np.array([[cx + sx * hx, cy + sy * hy, cz + sz * hz]
                  for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    # index = 4*ix + 2*iy + iz
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return V, F


def _cyl_mesh(c, r, L, axis, n=20):
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.c_[r * np.cos(ang), r * np.sin(ang)]
    idx = {"x": (1, 2, 0), "y": (0, 2, 1), "z": (0, 1, 2)}[axis]   # (u, v, axe)
    V = []
    for h in (-L / 2, L / 2):
        for u, v in ring:
            p = np.zeros(3); p[idx[0]] = u; p[idx[1]] = v; p[idx[2]] = h
            V.append(p + np.array(c))
    V = np.array(V)
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    F.append(tuple(range(n))); F.append(tuple(range(2 * n - 1, n - 1, -1)))
    return V, F


def mesh(part: Part):
    if part.kind == "box":
        return _box_mesh(part.center, part.size)
    return _cyl_mesh(part.center, part.size[0], part.size[1], part.axis)


def rot_axle(V, theta):
    """Rotation de (theta - 90) deg autour de l'axe y passant par (0, *, H)."""
    a = np.radians(theta - 90.0)
    V = np.asarray(V, float).copy()
    x, z = V[:, 0], V[:, 2] - H
    V[:, 0] = np.cos(a) * x - np.sin(a) * z
    V[:, 2] = H + np.sin(a) * x + np.cos(a) * z
    return V


def posed(part: Part, theta: float):
    V, F = mesh(part)
    return (rot_axle(V, theta) if part.moving else V), F


# ---------------------------------------------------------------- masse / equilibre
def panel_unbalance(mass_g=80.0, offset_mm=5.0):
    """Couple de balourd sur l'axe [N.m] pour un panneau decale de offset_mm."""
    return mass_g * 1e-3 * 9.81 * offset_mm * 1e-3
