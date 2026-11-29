#!/bin/sh
# Régénère tous les résultats depuis la racine du dossier : sh run_pipeline.sh
set -e
cd "$(dirname "$0")"
python3 04_simulation_et_code/src/run_all.py
python3 04_simulation_et_code/src/validation.py
python3 08_CAO_schema_prefabrication/cad/check_collision.py
python3 08_CAO_schema_prefabrication/cad/render.py
python3 08_CAO_schema_prefabrication/cad/export.py
python3 08_CAO_schema_prefabrication/electronics/check_electrical.py
python3 08_CAO_schema_prefabrication/electronics/make_docs.py
python3 04_simulation_et_code/src/gantt.py
python3 04_simulation_et_code/src/export_tex.py
python3 04_simulation_et_code/src/export_tex_val.py
python3 08_CAO_schema_prefabrication/cad/make_video.py
python3 08_CAO_schema_prefabrication/cad/export_3d.py
python3 04_simulation_et_code/simulink/make_slx.py
python3 09_presentation_et_video/make_slides.py
python3 -m pytest -q 04_simulation_et_code/tests
# figures -> projet Overleaf
cp 05_Resultats_figures_csv/figures/* 06_Rapport_Overleaf/overleaf_project/figures/
cp 07_gestion_agile/fig24_gantt.* 06_Rapport_Overleaf/overleaf_project/figures/ 2>/dev/null || true
echo PIPELINE_OK
