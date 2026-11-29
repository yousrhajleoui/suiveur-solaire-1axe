"""Exports du modele : OBJ (Blender/FreeCAD), macro FreeCAD, script Blender, nomenclature des pieces.
Usage : python3 cad/export.py   -> cad/out/*
"""
from __future__ import annotations
import json, os, sys, csv
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import model as M

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
OUT = os.path.join(os.path.dirname(__file__), "out"); os.makedirs(OUT, exist_ok=True)
col = json.load(open(os.path.join(RES_DIR, "collision.json")))
PARTS = M.parts(col["alpha_butee_basse"], col["alpha_butee_haute"])


def write_obj(theta, path):
    lines = [f"# suiveur solaire 1 axe, theta = {theta} deg, unites mm"]; off = 1
    for p in PARTS:
        V, F = M.posed(p, theta)
        lines.append("o " + p.name.replace(" ", "_").replace("'", ""))
        lines += [f"v {x:.4f} {y:.4f} {z:.4f}" for x, y, z in V]
        lines += ["f " + " ".join(str(off + i) for i in f) for f in F]
        off += len(V)
    open(path, "w").write("\n".join(lines) + "\n")


for th in (20, 90, 160):
    write_obj(th, os.path.join(OUT, f"suiveur_theta{th}.obj"))

# ---- nomenclature des pieces (utilisee par la BOM mecanique) ----------------------
with open(os.path.join(OUT, "pieces_mecaniques.csv"), "w", newline="", encoding="utf8") as f:
    w = csv.writer(f); w.writerow(["no", "piece", "type", "mobile", "dimensions_mm", "materiau_ou_reference"])
    for i, p in enumerate(PARTS, 1):
        dims = "x".join(f"{v:g}" for v in p.size) if p.kind == "box" else f"Ø{2*p.size[0]:g} x {p.size[1]:g} (axe {p.axis})"
        w.writerow([i, p.name, p.kind, "oui" if p.moving else "non", dims, p.material])

# ---- macro FreeCAD (a executer dans FreeCAD : Macro > Macros... > Execute) --------------
fc = ['# -*- coding: utf-8 -*-',
      '# Macro FreeCAD generee par cad/export.py : assemble les 16 pieces du suiveur solaire (mm).',
      '# NON EXECUTEE par l\'auteur (FreeCAD absent de l\'environnement de generation) : a tester par le groupe.',
      'import FreeCAD as App, Part', 'from FreeCAD import Vector as V, Placement, Rotation',
      f'H = {M.H}', 'THETA = 90.0   # angle du panneau [deg] : modifier pour tester 20 ... 160',
      'doc = App.newDocument("SuiveurSolaire")', 'def box(n, c, s, mov):',
      '    o = doc.addObject("Part::Feature", n); o.Shape = Part.makeBox(s[0], s[1], s[2], V(c[0]-s[0]/2, c[1]-s[1]/2, c[2]-s[2]/2)); return o',
      'def cyl(n, c, r, L, axis, mov):',
      '    d = {"x": V(1,0,0), "y": V(0,1,0), "z": V(0,0,1)}[axis]',
      '    o = doc.addObject("Part::Feature", n); o.Shape = Part.makeCylinder(r, L, V(c[0],c[1],c[2]) - d*(L/2), d); return o',
      'moving = []']
for p in PARTS:
    name = p.name.replace(" ", "_").replace("'", "").replace("+", "p").replace("-", "m").replace("(", "").replace(")", "")
    if p.kind == "box":
        fc.append(f'o = box("{name}", {tuple(p.center)}, {tuple(p.size)}, {p.moving})')
    else:
        fc.append(f'o = cyl("{name}", {tuple(p.center)}, {p.size[0]}, {p.size[1]}, "{p.axis}", {p.moving})')
    if p.moving: fc.append("moving.append(o)")
fc += ['# rotation du groupe mobile autour de l\'axe y passant par (0, 0, H) : angle (THETA - 90) deg',
       'for o in moving:',
       '    o.Placement = Placement(V(0,0,0), Rotation(V(0,1,0), -(THETA - 90.0)), V(0,0,H))   # rotation autour du centre (0,0,H)',
       'doc.recompute()',
       '# export de l\'assemblage (a decommenter) :',
       '# import Mesh; Mesh.export([o for o in doc.Objects], "suiveur_solaire.stl")',
       '# Part.export([o for o in doc.Objects], "suiveur_solaire.step")']
open(os.path.join(OUT, "suiveur_freecad.FCMacro"), "w", encoding="utf8").write("\n".join(fc) + "\n")

# ---- script Blender : animation liee a theta(t) (CSV de la simulation) --------------------
bl = f'''# -*- coding: utf-8 -*-
"""Blender (Scripting > Run Script) : construit le suiveur a partir du modele parametrique et
anime l'angle theta(t) lu dans 05_Resultats_figures_csv/results/step_nominal.csv (colonnes t_s, theta_deg).
NON EXECUTE par l'auteur (Blender absent de l'environnement de generation) : a tester par le groupe.
Le rendu video peut aussi se faire avec cad/make_video.py (matplotlib + ffmpeg), deja fourni."""
import bpy, csv, math, os
H = {M.H}
try: HERE = os.path.dirname(os.path.abspath(__file__))
except NameError: HERE = os.path.dirname(bpy.data.filepath) or "."   # lancé depuis l'éditeur de texte : placer le .blend dans cad/out/
CSV = os.path.join(HERE, "..", "..", "..", "05_Resultats_figures_csv", "results", "step_nominal.csv")  # adapter si le script est déplacé
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete()
pivot = bpy.data.objects.new("pivot_axe", None); bpy.context.collection.objects.link(pivot); pivot.location = (0, 0, H)
def box(name, c, s, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.active_object; o.name = name
    o.scale = (s[0], s[1], s[2]); 
    if parent: o.parent = parent; o.location = (c[0], c[1], c[2] - H)
    return o
def cyl(name, c, r, L, axis, parent=None):
    rot = {{"x": (0, math.pi/2, 0), "y": (math.pi/2, 0, 0), "z": (0, 0, 0)}}[axis]
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=L, location=c, rotation=rot); o = bpy.context.active_object; o.name = name
    if parent: o.parent = pivot; o.location = (c[0], c[1], c[2] - H)
    return o
'''
for p in PARTS:
    nm = p.name.replace(" ", "_").replace("'", "")
    par = "pivot" if p.moving else "None"
    if p.kind == "box":
        bl += f'box("{nm}", {tuple(p.center)}, {tuple(p.size)}, {par})\n'
    else:
        bl += f'cyl("{nm}", {tuple(p.center)}, {p.size[0]}, {p.size[1]}, "{p.axis}", {par})\n'
bl += '''# animation : rotation du pivot autour de y (theta = 90 deg -> rotation nulle)
fps = 50
bpy.context.scene.render.fps = fps
rows = list(csv.DictReader(open(CSV)))
bpy.context.scene.frame_start = 1; bpy.context.scene.frame_end = len(rows)
for i, r in enumerate(rows, 1):
    pivot.rotation_euler = (0, -math.radians(float(r["theta_deg"]) - 90.0), 0)
    pivot.keyframe_insert("rotation_euler", frame=i)
# rendu : bpy.context.scene.render.filepath = "//demo.mp4"; bpy.context.scene.render.image_settings.file_format = "FFMPEG"; bpy.ops.render.render(animation=True)
'''
open(os.path.join(OUT, "suiveur_blender.py"), "w", encoding="utf8").write(bl)
compile(bl, "bl", "exec"); compile("\n".join(fc), "fc", "exec")
print("exports ok:", sorted(os.listdir(OUT)))
