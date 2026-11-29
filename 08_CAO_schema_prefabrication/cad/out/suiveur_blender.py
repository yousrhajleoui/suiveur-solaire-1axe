# -*- coding: utf-8 -*-
"""Blender (Scripting > Run Script) : construit le suiveur a partir du modele parametrique et
anime l'angle theta(t) lu dans 05_Resultats_figures_csv/results/step_nominal.csv (colonnes t_s, theta_deg).
NON EXECUTE par l'auteur (Blender absent de l'environnement de generation) : a tester par le groupe.
Le rendu video peut aussi se faire avec cad/make_video.py (matplotlib + ffmpeg), deja fourni."""
import bpy, csv, math, os
H = 75.0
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
    rot = {"x": (0, math.pi/2, 0), "y": (math.pi/2, 0, 0), "z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=L, location=c, rotation=rot); o = bpy.context.active_object; o.name = name
    if parent: o.parent = pivot; o.location = (c[0], c[1], c[2] - H)
    return o
box("Socle", (0, 0, -3), (100, 150, 6), None)
box("Montant_+y_(servo)", (0, 45, 52.5), (56, 8, 105.0), None)
box("Montant_-y_(palier)", (0, -45, 52.5), (56, 8, 105.0), None)
box("Servo_SG90", (5.35, 60.35, 75.0), (22.5, 22.7, 12.2), None)
cyl("Palier_bronze", (0, -45, 75.0), 5.0, 8.0, "y", None)
cyl("Butee_basse", (np.float64(19.925407529858827), -52.0, np.float64(76.72572731595845)), 2.0, 6.0, "y", None)
cyl("Butee_haute", (np.float64(-19.923893961835), -52.0, np.float64(76.74311485495214)), 2.0, 6.0, "y", None)
box("Panneau", (0, 0, 80.0), (100, 70, 4), pivot)
box("Bloc_dextremite_+y", (0, 37, 75.5), (12, 4, 13), pivot)
box("Bloc_dextremite_-y", (0, -37, 75.5), (12, 4, 13), pivot)
box("Cloison", (0, 0, 94.5), (3, 40, 25), pivot)
cyl("LDR_droite", (7.0, 0, 83.5), 2.6, 3.0, "z", pivot)
cyl("LDR_gauche", (-7.0, 0, 83.5), 2.6, 3.0, "z", pivot)
cyl("Cor_de_servo", (0, 39.75, 75.0), 10.0, 1.5, "y", pivot)
cyl("Axe_passif", (0, -47.0, 75.0), 3.0, 16.0, "y", pivot)
box("Patte_de_butee", (0, -50.5, 85.0), (4, 2.0, 20), pivot)
# animation : rotation du pivot autour de y (theta = 90 deg -> rotation nulle)
fps = 50
bpy.context.scene.render.fps = fps
rows = list(csv.DictReader(open(CSV)))
bpy.context.scene.frame_start = 1; bpy.context.scene.frame_end = len(rows)
for i, r in enumerate(rows, 1):
    pivot.rotation_euler = (0, -math.radians(float(r["theta_deg"]) - 90.0), 0)
    pivot.keyframe_insert("rotation_euler", frame=i)
# rendu : bpy.context.scene.render.filepath = "//demo.mp4"; bpy.context.scene.render.image_settings.file_format = "FFMPEG"; bpy.ops.render.render(animation=True)
