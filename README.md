# Sujet 14 : Suiveur solaire automatique à un axe — ENET'Com 1GII, groupe 1

Yousr HAJLEOUI, Rabeb LTAIF — encadrante : Ferdaws MASMOUDI.
Deux LDR séparées par une cloison, servo SG90, loi P incrémentale (KP = 2°, Ts = 0,05 s).

## Organisation (étapes 1 à 7)

| Dossier | Étape(s) | Contenu |
|---|---|---|
| `01_cahier_des_charges/` | 1-2 | rapport phases 1-2 (PDF), schéma du système (`schema_systeme.drawio`) |
| `02_bibliographie_Zotero/` | 1-2 | `references.bib` (export Zotero, 12 entrées) |
| `03_modelisation/` | 3-4 | rapport phases 3-4 (PDF) : modèle, commande, analyse |
| `04_simulation_et_code/` | 3-5 | `src/` (modèle + expériences), `tests/` (19 tests pytest), `simulink/` (**`suiveur_solaire.slx`** = modèle graphique Simulink, `build_model.m`, `run_tests.m`, `make_slx.py`) |
| `05_Resultats_figures_csv/` | 3-6 | `figures/` (fig01-fig24, PNG/PDF), `results/` (JSON + CSV) |
| `06_Rapport_Overleaf/` | 5 | `03_Rapport_final.pdf` (29 p.) et `overleaf_project/` (projet LaTeX complet à importer dans Overleaf) |
| `07_gestion_agile/` | 6-7 | diagramme de Gantt, `taches_github_projects.csv` (tableau GitHub Projects) |
| `08_CAO_schema_prefabrication/` | 6 | `cad/` (modèle paramétrique, collision, exports FreeCAD/Blender), `electronics/` (schéma .drawio, BOM, netlist), `04_Dossier_prefabrication.pdf` |
| `09_presentation_et_video/` | 7 | `Diaporama_soutenance.pptx` (10 diapositives), `demo_suiveur_solaire.mp4` (vue de côté), **`demo_3D_suiveur_solaire.mp4`** (vue 3D animée), **`vue_3D_interactive.html`** (scène 3D à tourner à la souris, internet requis) |
| `10_Archives_et_versions/` | — | anciens dépôts : `depot_Phases_1_2.zip`, `depot_Phases_3_4.zip`, `overleaf_LaTeX.zip` |

## Régénérer les résultats (Python ≥ 3.10)

```bash
pip install numpy scipy matplotlib pytest openpyxl python-pptx
sh run_pipeline.sh        # tout recalculer (≈ 6 min ; ffmpeg requis pour la vidéo)
```
Les tableaux LaTeX sont écrits dans `06_Rapport_Overleaf/overleaf_project/gen/` et les figures copiées dans `.../figures/`.
Compilation : `cd 06_Rapport_Overleaf/overleaf_project && pdflatex 03_Rapport_final && bibtex 03_Rapport_final && pdflatex 03_Rapport_final` (×2).

## Résultats principaux
- échelon de 20° : t5 % = 0,93 s, dépassement 2,2 %, erreur finale 0,26° ;
- E4 : 200 tirages Monte-Carlo (±20 % de τs, δw, L0) tous conformes ;
- CAO : aucune collision de 18° à 162°, jeu minimal 0,5 mm.

## Ce qui reste à faire par le groupe
1. **Simulink** : ouvrir `04_simulation_et_code/simulink/suiveur_solaire.slx` dans MATLAB (le `.slx` a été généré par programme, **sans MATLAB, donc non testé à l'ouverture**). S'il ne s'ouvre pas : `cd 04_simulation_et_code/simulink; params; build_model` le reconstruit. Puis `run_tests`, et compléter le paragraphe rouge de la section 5.1 du rapport (écart Simulink/Python + capture d'écran).
2. **FreeCAD / Blender** : macro et script dans `08_.../cad/out/` non testés.
3. **Zotero** : lire les articles, compléter les champs manquants (Racharla, pages de Lee, DOI de Mousazadeh).
4. **BOM** : prix estimés ; rouvrir les fiches techniques (Arduino Nano non ouvert).
5. Créer le dépôt GitHub privé, le tableau GitHub Projects (à partir du CSV), le tag final ; préparer la démonstration orale individuelle.
