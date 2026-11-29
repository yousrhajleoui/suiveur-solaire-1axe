"""Genere slides/Diaporama_soutenance.pptx (10 diapositives) a partir des figures et de results/*.json."""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
V = json.load(open(os.path.join(RES_DIR, "metrics_validation.json"), encoding="utf8"))
M = json.load(open(os.path.join(RES_DIR, "metrics.json"), encoding="utf8"))
C = json.load(open(os.path.join(RES_DIR, "collision.json"), encoding="utf8"))
fig = lambda n: os.path.join(FIG_DIR, n + ".png")
ACC, DK, GR = RGBColor(0, 92, 150), RGBColor(34, 34, 34), RGBColor(110, 110, 110)
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]
f1 = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")

def text(sl, x, y, w, h, lines, size=18, bold=False, color=DK, bullet=False):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = ("• " if bullet else "") + ln; p.font.size = Pt(size); p.font.bold = bold; p.font.color.rgb = color
        p.space_after = Pt(6)
    return tb

def slide(title, notes=""):
    sl = prs.slides.add_slide(blank)
    bar = sl.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.12)); bar.fill.solid(); bar.fill.fore_color.rgb = ACC; bar.line.fill.background()
    text(sl, 0.6, 0.3, 12, 0.9, [title], 30, True, ACC)
    text(sl, 0.6, 7.05, 12, 0.35, ["ENET'Com – 1GII Groupe 1 – Sujet 14 : suiveur solaire à un axe"], 10, False, GR)
    sl.notes_slide.notes_text_frame.text = notes
    return sl

def pic(sl, name, x, y, w=None, h=None):
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    sl.shapes.add_picture(fig(name), Inches(x), Inches(y), **kw)

# 1 titre
sl = prs.slides.add_slide(blank)
bg = sl.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height); bg.fill.solid(); bg.fill.fore_color.rgb = ACC; bg.line.fill.background()
text(sl, 0.8, 2.0, 11.5, 1.6, ["Suiveur solaire automatique à un axe"], 44, True, RGBColor(255, 255, 255))
text(sl, 0.8, 3.5, 11.5, 1, ["Modélisation, commande, validation et préfabrication virtuelle"], 24, False, RGBColor(220, 235, 250))
text(sl, 0.8, 5.2, 11.5, 1.4, ["Yousr HAJLEOUI et Rabeb LTAIF – ENET'Com 1GII, groupe 1", "Encadrante : Ferdaws MASMOUDI – Mini-projet d'automatique, 2026/2027"], 18, False, RGBColor(255, 255, 255))
sl.notes_slide.notes_text_frame.text = "Présentation : 5 à 10 minutes, chacune des deux étudiantes prend la parole."

# 2 probleme
sl = slide("Problème et cahier des charges", "Un panneau doit suivre une source mobile avec un seul degré de liberté. Exigences du catalogue : plage 20-160°, erreur ≤ 5° sur trois positions, 20° en ≤ 5 s, butées respectées.")
text(sl, 0.6, 1.4, 6.3, 5, ["Deux LDR séparées par une cloison donnent une erreur optique normalisée e_L.",
     "Une loi P externe fournit la consigne d'un servomoteur SG90.", "Projet théorique : modèle, simulation, conception virtuelle.", "Exigences du catalogue :"], 18, bullet=True)
text(sl, 1.0, 4.2, 6, 2.7, ["θ ∈ [20°, 160°], source de 40° à 130°", "Erreur finale ≤ 5° (3 positions)", "Repositionnement de 20° en ≤ 5 s", "Butées respectées, pas de collision en CAO"], 16, bullet=True)
pic(sl, "fig20_cao_ensemble", 6.9, 1.8, w=6.1)
text(sl, 6.9, 4.1, 6.1, 0.5, ["Vue 3D du modèle paramétrique (θ = 20°, 90°, 160°)"], 11, False, GR)

# 3 modele
sl = slide("Modèle mathématique", "Hypothèses : source lointaine, LDR identiques, servo du premier ordre, pas de frottement ni de vent. L'erreur normalisée rend la mesure peu sensible à l'intensité.")
text(sl, 0.6, 1.4, 6.4, 5.4, ["δ = φ − θ ; σ(δ) = ½[1 + tanh(δ/δw)]", "Lg = L0 + I·σ ; Ld = L0 + I·(1 − σ)", "e_L = (Lg − Ld)/(Lg + Ld + ε) = I/(2L0+I+ε) · tanh(δ/δw)",
     "Servo : τs·θ̇ + θ = θc, |θ̇| ≤ 400°/s, 20° ≤ θ ≤ 160°", f"Loi incrémentale : θc[k] = sat(θc[k−1] + KP·ē[k])",
     f"Boucle de type 1 : Ki = KP·g/Ts = {f1(M['Ki0'],2)} s⁻¹ ; ωn = {f1(M['wn0'])} rad/s ; ζ = {f1(M['zeta0'],2)}"], 17, bullet=True)
pic(sl, "fig01_caracteristique_optique", 7.1, 1.6, w=5.9)
text(sl, 7.1, 4.1, 5.9, 1.2, ["La normalisation limite la variation du gain avec l'intensité I."], 14, False, GR)

# 4 commande
sl = slide("Commande : pourquoi une loi proportionnelle incrémentale ?", "La loi du catalogue θc = sat(θ + KP e_L) est incrémentale : elle équivaut à une action intégrale sur la position, d'où une erreur statique nulle. La forme absolue ne respecte pas le cahier des charges.")
text(sl, 0.6, 1.4, 6, 5.4, ["Filtre passe-bas, zone morte, gain KP, saturation.", "L'écrêtage de la consigne sert d'anti-emballement aux butées.", "P absolu : erreurs −48°, −4°, +38° (40°, 85°, 130°) : refusé.",
     "P incrémental : erreurs 0,25°, 0,05°, −0,25°.", "La zone morte réduit le mouvement parasite du servo d'un facteur 20 sous bruit."], 17, bullet=True)
pic(sl, "fig10_P_absolu_vs_incremental", 6.8, 1.6, w=6.2)

# 5 simulation
sl = slide("Simulation : boucle ouverte et boucle fermée", "Boucle ouverte : le panneau ne bouge pas, l'erreur atteint 90° sur la journée. Boucle fermée : 0,93 s, 2,2 %, erreur 0,26° limitée par la zone morte.")
cl = M["step_cl"]
text(sl, 0.6, 1.4, 5.0, 5.4, [f"Échelon de 20° : t5% = {f1(cl['t_band'],2)} s, dépassement {f1(cl['overshoot_pct'])} %, erreur {f1(cl['final_err'],2)}°", "Boucle ouverte : l'erreur reste de 20° (90° sur une journée)",
     "Journée accélérée : erreur max 0,36° en boucle fermée", "KP = 2° : meilleur compromis rapidité/dépassement"], 17, bullet=True)
pic(sl, "fig03_echelon_BO_BF", 5.8, 1.5, w=7.2)

# 6 validation E1-E5
sl = slide("Validation : essais E1 à E5", "E1 à E5 : consigne nominale, deuxième consigne, perturbation, paramètres ±20 %, saturation et défaut. Chacune doit savoir modifier un paramètre, relancer la simulation et interpréter.")
mc = V["E4_mc20"]
text(sl, 0.6, 1.4, 6.0, 5.4, ["E1 consigne nominale : erreur ≤ 0,26°", f"E2 deuxième consigne : t5% = {f1(V['E2']['t5'],2)} s, aller-retour symétrique",
     f"E3 perturbation (I : 1→0,2) : t5% = {f1(V['E3']['echelon_apres_chute']['t5'],2)} s, sans dépassement",
     f"E4 paramètres ±20 % : {mc['ok_pct']:.0f} % conformes sur {mc['n']} tirages, dépassement max {f1(mc['os_max'])} %",
     f"E5 saturation : retour en {f1(V['E5_sat']['t_retour'])} s (sans écrêtage : {f1(V['E5_sat']['t_retour_sans_antiwindup'])} s)",
     "E5 défaut LDR : dérive de 35° détectable par la somme Lg+Ld"], 16, bullet=True)
pic(sl, "fig14_E4_parametres", 6.7, 1.7, w=6.4)

# 7 reglages et lois
sl = slide("Choix du réglage et de la loi de commande", "Trois réglages de KP : 1°, 2° et 4°. KP = 4° dépasse de 15 %. Le tout-ou-rien est agité, le PI n'apporte presque rien.")
R = {r["reglage"][0]: r for r in V["reglages"]}; L = {r["loi"].split()[0]: r for r in V["comparaison"]}
text(sl, 0.6, 1.4, 6.0, 5.4, [f"KP = 1° : t5% = {f1(R['A']['t5'],2)} s, 0 % (trop lent)", f"KP = 2° : t5% = {f1(R['B']['t5'],2)} s, {f1(R['B']['os'])} % (retenu)", f"KP = 4° : {f1(R['C']['os'])} % de dépassement : refusé (> 10 %)",
     f"Tout-ou-rien : servo {L['Tout-ou-rien']['noise_travel']/L['P']['noise_travel']:.0f} fois plus agité sous bruit", f"PI : erreur journée {f1(L['PI']['day_err_max'],2)}° contre {f1(L['P']['day_err_max'],2)}° : gain trop faible"], 16, bullet=True)
pic(sl, "fig18_trois_reglages", 6.7, 1.5, w=6.4)
pic(sl, "fig15_comparaison_lois", 6.7, 4.3, w=6.4)

# 8 essai original
sl = slide("Essai original : désaccord de sensibilité des deux LDR", "Hypothèse : un désaccord η crée un biais statique −e_L(0)/g, réduit par la zone morte. La simulation confirme à 0,03° près pour η = 10 %.")
text(sl, 0.6, 1.4, 5.8, 5.4, ["Hypothèse : Lg → (1+η)Lg (vieillissement, salissure)", "Prédiction : biais ≈ −(e_L(0) − e_dz)/g",
     "η = 10 % : prédit −0,36°, simulé −0,39°", "η = 20 % : prédit −0,93°, simulé −1,00°", "Écart : CAN, filtre, tanh non linéaire", "Conclusion : l'appariement des LDR ne limite pas la précision (≪ 5°)"], 17, bullet=True)
pic(sl, "fig19_essai_original", 6.7, 1.7, w=6.2)

# 9 CAO
sl = slide("Préfabrication virtuelle : CAO et mécanique", "Le modèle est paramétrique (cad/model.py). Collision testée de 18° à 162° par SAT sur boîtes englobantes ; jeu minimal 0,5 mm. Butées mécaniques à 18° et 162°, 2° au-delà des butées logicielles.")
pic(sl, "fig22_plans_cotes", 0.5, 1.4, w=8.0)
text(sl, 8.7, 1.5, 4.3, 5.4, [f"Aucune collision de 18° à 162° ; jeu min {f1(C['jeu_min_mm'])} mm", f"Butées mécaniques à 18° et 162° (logicielles 20° et 160°)", f"Couple de balourd {f1(1000*C['couple_balourd_Nm'])} mN·m pour {1000*C['couple_servo_Nm']:.0f} mN·m disponibles",
     "Animation liée à θ(t) : video/demo_suiveur_solaire.mp4", "FreeCAD : macro fournie (non testée)"], 14, bullet=True)

# 10 electrique et conclusion
sl = slide("Électronique, BOM, limites et conclusion", "Servo alimenté séparément avec PTC, diode, découplage 1000 µF ; masse commune en un point. BOM de 22 lignes, prix indicatifs non vérifiés. Simulink : scripts fournis, .slx à générer.")
text(sl, 0.6, 1.4, 6.2, 5.5, ["Pont diviseur 4,7 kΩ par LDR, CAN 10 bits ; alim. servo 5 V/2 A séparée", "Protections : diode 1N5819, PTC 1,1 A, 1000 µF, 220 Ω sur la PWM",
     "BOM : 22 lignes, environ 37 € (estimation)", "Limites : paramètres non mesurés, pas de vent ni de frottement, prix non vérifiés", "À faire : exécuter le modèle Simulink et comparer à Python"], 16, bullet=True)
text(sl, 7.1, 1.6, 5.9, 4.5, ["Conclusion", "Cahier des charges respecté : 0,26°, 0,93 s, butées.", "Conforme sur ±20 % de variation des paramètres.", "Risque identifié : défaut de LDR, détectable par Lg+Ld."], 18, False, ACC)
prs.save(os.path.join(ROOT, "09_presentation_et_video", "Diaporama_soutenance.pptx"))
print("ok", len(prs.slides))
