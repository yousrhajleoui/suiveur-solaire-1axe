"""Diagramme de Gantt du projet (figure) + liste des taches GitHub Projects (CSV). Usage : python3 src/gantt.py"""
import csv, os, datetime as dt
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as md
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
D = lambda s: dt.date.fromisoformat(s)
# (tache, debut, fin, responsable, statut, preuve)
T = [
 ("S1 Cadrage, fiche projet", "2026-10-14", "2026-10-20", "A+B", "Fait", "01_Phases_1_2.pdf"),
 ("S2 Bibliographie / Zotero", "2026-10-21", "2026-10-27", "A", "Fait", "references/references.bib"),
 ("S3 Modèle et équations", "2026-10-28", "2026-11-03", "A", "Fait", "02_Phases_3_4.pdf §Modèle"),
 ("S4 Simulation BO/BF", "2026-11-04", "2026-11-10", "B", "Fait", "src/run_all.py, figures/"),
 ("S5 E1-E5, 3 réglages, essai original", "2026-11-11", "2026-11-17", "B", "Fait", "src/validation.py, results/metrics_validation.json"),
 ("S5 Modèle Simulink (.slx) à générer et exécuter", "2026-11-23", "2026-11-29", "A+B", "À faire", "simulink/run_tests.m, .slx"),
 ("S6 CAO, contrôle de collision, vidéo", "2026-11-18", "2026-11-24", "A", "Fait", "cad/, video/"),
 ("S6 Schéma électrique, BOM, netlist", "2026-11-18", "2026-11-24", "B", "Fait", "electronics/"),
 ("S7 Rapport final Overleaf", "2026-11-25", "2026-11-30", "A+B", "Fait (à relire)", "report/03_Rapport_final.pdf"),
 ("S7 Diaporama (8-10 diapositives)", "2026-11-25", "2026-11-30", "B", "Fait (à relire)", "slides/Diaporama_soutenance.pptx"),
 ("S7 Dépôt Drive / GitHub, tag final", "2026-11-28", "2026-11-29", "A+B", "À faire", "lien Drive, tag v1.0"),
 ("Préparation soutenance (≤ 12 déc.)", "2026-12-01", "2026-12-11", "A+B", "À faire", "répétition + manipulation en direct"),
]
cm = {"Fait": "#009E73", "Fait (à relire)": "#56B4E9", "À faire": "#E69F00"}
fig, ax = plt.subplots(figsize=(8.2, 3.9))
for i, (n, a, b, o, s, p) in enumerate(T):
    ax.barh(i, (D(b) - D(a)).days + 1, left=md.date2num(D(a)), color=cm[s], height=0.6)
    ax.text(md.date2num(D(b)) + 1.3, i, o, va="center", fontsize=7)
ax.set_yticks(range(len(T))); ax.set_yticklabels([t[0] for t in T], fontsize=7); ax.invert_yaxis()
ax.set_xlim(md.date2num(D("2026-10-12")), md.date2num(D("2026-12-14"))); ax.xaxis_date(); ax.xaxis.set_major_formatter(md.DateFormatter("%d/%m")); ax.xaxis.set_major_locator(md.WeekdayLocator(md.MONDAY))
ax.tick_params(axis="x", labelsize=7); ax.grid(axis="x", alpha=.3)
ax.axvline(md.date2num(D("2026-11-29")), color="#D55E00", ls="--"); ax.text(md.date2num(D("2026-11-29")) - 1, -0.8, "dépôt 29/11", color="#D55E00", fontsize=7, ha="right")
ax.axvline(md.date2num(D("2026-12-12")), color="#555", ls=":"); ax.text(md.date2num(D("2026-12-12")) - 0.5, -0.8, "soutenance ≤ 12/12", color="#555", fontsize=7, ha="right")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=c, label=k) for k, c in cm.items()], fontsize=7, loc="lower left", frameon=False); ax.spines[["top", "right"]].set_visible(False)
ax.set_title("Gantt du projet (A = Yousr HAJLEOUI, B = Rabeb LTAIF)", fontsize=9)
fig.tight_layout()
for e in ("png", "pdf"): fig.savefig(os.path.join(ROOT, "07_gestion_agile", "fig24_gantt." + e), dpi=200)

with open(os.path.join(ROOT, "07_gestion_agile", "taches_github_projects.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["Titre (Issue)", "Début", "Fin", "Responsable", "Statut", "Preuve / critère de fin"])
    for t in T: w.writerow([t[0], t[1], t[2], t[3], t[4], t[5]])
print(len(T), "taches")
