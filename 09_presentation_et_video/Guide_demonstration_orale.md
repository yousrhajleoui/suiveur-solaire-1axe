# Guide de préparation – démonstration orale individuelle (Sujet 14)

Chaque étudiante doit pouvoir **lancer, expliquer et modifier** le travail. Répétez à deux, en vous interrogeant mutuellement.

## 1. Scénario de démonstration (≈ 5 min)
1. Ouvrir `05_Resultats_figures_csv/figures` et montrer l'échelon nominal (θ suit φ ; t5 % = 0,93 s, dépassement 2,2 %).
2. Lancer en direct : `python3 04_simulation_et_code/src/validation.py` (ou une seule expérience) et montrer que `metrics_validation.json` ne change pas.
3. Changer **un paramètre** (ex. KP = 4° dans `tracker.py`) et relancer : observer 15,3 % de dépassement → réglage rejeté.
4. Montrer la CAO (`cad/render.py`, fig. 20-22) : aucune collision de 18° à 162°, jeu min 0,5 mm.
5. Lancer `pytest` : 19 tests passent.
6. Montrer la vidéo `demo_suiveur_solaire.mp4`.

## 2. Questions probables et réponses courtes
- **Pourquoi une loi P incrémentale ?** θc[k] = sat(θc[k−1] + KP·ē[k]) : action intégrale sur la position (système de type 1), erreur statique nulle, anti-windup par écrêtage (retour en 1,8 s contre 14 s sans).
- **Pourquoi une zone morte ?** Éviter le bruit et l'usure du servo ; e_dz = 0,02 (limite l'agitation : l'on-off bouge ~143× plus sous bruit).
- **Modèle du capteur ?** δ = φ − θ ; σ(δ) = ½[1+tanh(δ/δw)] ; e_L = (Lg−Ld)/(Lg+Ld+ε), gain g(1) = 0,0751 °⁻¹ (normalisation par la somme : insensible à l'intensité).
- **Stabilité ?** Ki = 3,00 s⁻¹, ωn = 6,13 rad/s, ζ = 1,02 ; limite de Routh KP ≲ 13,7° (modèle d'ordre 3). KP = 2° garde une grande marge.
- **Robustesse ?** ±20 % de τs, δw, L0 : 200 tirages Monte-Carlo conformes, dépassement max 5,6 %.
- **Essai original ?** Désaccord de sensibilité η entre les LDR → biais ≈ −(e_L(0) − e_dz)/g ; η = 10 % : −0,36° prédit, −0,39° simulé.
- **Électronique ?** Ponts diviseurs 4,7 kΩ, alimentation servo 5 V/2 A séparée, PTC 1,1 A, 1N5819, 1000 µF, masse en un point.
- **Limites à reconnaître** : Simulink non exécuté (si vous ne l'avez pas fait), FreeCAD/Blender non testés, prix BOM estimés.

## 3. À vérifier avant le jour J
- Python et les paquets installés sur le PC utilisé ; `sh run_pipeline.sh` testé une fois.
- Les deux étudiantes savent expliquer **toutes** les sections (pas seulement « leur » partie).
- Le dépôt GitHub est à jour et le tag final créé (voir `07_gestion_agile/GUIDE_GITHUB.md`).
