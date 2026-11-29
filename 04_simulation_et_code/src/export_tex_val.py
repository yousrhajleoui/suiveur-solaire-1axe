"""Convertit results/metrics_validation.json, collision.json, electrique.json en tableaux/macros LaTeX (report/gen/val_*.tex)."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
R = lambda n: json.load(open(os.path.join(RES_DIR, n), encoding="utf8"))
V, COL, EL = R("metrics_validation.json"), R("collision.json"), R("electrique.json")
OUT = os.path.join(ROOT, "06_Rapport_Overleaf", "overleaf_project", "gen")
f = lambda x, nd=2: "--" if x is None else f"{x:.{nd}f}".replace(".", "{,}")
yn = lambda b: "oui" if b else "\\textbf{non}"
def tab(spec, hdr, rows):
    return "\\begin{tabular}{" + spec + "}\n\\toprule\n" + hdr + " \\\\\n\\midrule\n" + rows + "\\bottomrule\n\\end{tabular}\n"
def W(n, s): open(os.path.join(OUT, n), "w", encoding="utf8").write(s)
def num(n, v): return f"\\newcommand{{\\{n}}}{{{v}}}\n"

# E4 (+-20 %)
rows = ""
for e in V["E4"]:
    rows += f"{e['cas'].replace('_', '\\_').replace('x', '$\\times$')} & {f(e['t5'])} & {f(e['os'], 1)} & {f(e['err'])} & {yn(e['ok'])} \\\\\n"
W("val_tab_E4.tex", tab("@{}lcccc@{}", "Cas & $t_{5\\%}$ (s) & dépass. (\\%) & erreur finale ($\\dg$) & cahier des charges", rows))
rows = ""
for e in V["E4_stress30"]:
    rows += f"{e['cas'].replace('_', '\\_').replace('x', '$\\times$')} & {f(e['t5'])} & {f(e['os'], 1)} & {f(e['err'])} & {yn(e['ok'])} \\\\\n"
W("val_tab_E4_30.tex", tab("@{}lcccc@{}", "Cas & $t_{5\\%}$ (s) & dépass. (\\%) & erreur finale ($\\dg$) & cahier des charges", rows))

# trois reglages
rows = ""
for r in V["reglages"]:
    mark = "\\rowcolor{hl}" if r["Kp"] == 2.0 else ""
    rows += (f"{mark}{r['reglage']} & {f(r['Kp'], 1)} & {f(r['t5'])} & {f(r['os'], 1)} & {f(r['err'])} & {f(r['rate_c_max'], 0)} & "
             f"{f(r['bruit_course'], 3)} & {f(r['marge_gain'], 1)} & {yn(r['ok'])} \\\\\n")
W("val_tab_reglages.tex", tab("@{}lcccccccc@{}",
    "Réglage & $K_P$ ($\\dg$) & $t_{5\\%}$ (s) & dépass. (\\%) & err. ($\\dg$) & $\\dot\\theta_c^{max}$ ($\\dg$/s) & course bruit ($\\dg$/s) & marge $K_P^{crit}/K_P$ & CdC", rows))

# comparaison de lois
rows = ""
for r in V["comparaison"]:
    rows += (f"{r['loi']} & {f(r['t5'])} & {f(r['os'], 1)} & {f(r['err'])} & {f(r['rate_c_max'], 0)} & {f(r['day_err_max'])} & "
             f"{f(r['noise_err_rms'], 3)} & {f(r['noise_travel'], 3)} \\\\\n")
W("val_tab_lois.tex", tab("@{}lccccccc@{}",
    "Loi & $t_{5\\%}$ (s) & dépass. (\\%) & err. ($\\dg$) & $\\dot\\theta_c^{max}$ ($\\dg$/s) & err. max journée ($\\dg$) & err. rms bruit ($\\dg$) & course bruit ($\\dg$/s)", rows))
rows = "".join(f"{f(r['Ki_c'], 1)} & {f(r['t5'])} & {f(r['os'], 1)} & {f(r['err'])} \\\\\n" for r in V["pi_sweep"])
W("val_tab_pi.tex", tab("@{}cccc@{}", "$K_{ic}$ & $t_{5\\%}$ (s) & dépass. (\\%) & erreur finale ($\\dg$)", rows))

# essai original
rows = ""
for r in V["original"]:
    rows += f"{f(100*r['eta'], 0)} & {f(r['e0'], 3)} & {f(r['pred_naif'])} & {f(r['pred_zm'])} & {f(r['sim'])} \\\\\n"
W("val_tab_original.tex", tab("@{}ccccc@{}",
    "$\\eta$ (\\%) & $e_L(\\delta{=}0)$ & prédit sans zone morte ($\\dg$) & prédit avec zone morte ($\\dg$) & simulé ($\\dg$)", rows))

# defaut capteur
rows = ""
for r in V["E5_defaut"]:
    rows += (f"{r['defaut']} & {f(r['theta_final'], 1)} & {f(r['erreur_finale'], 1)} & {f(r['e_L_final'], 2)} & "
             f"{f(r['somme_avant'], 2)} & {f(r['somme_apres'], 2)} \\\\\n")
W("val_tab_defaut.tex", tab("@{}lccccc@{}",
    "Défaut à $t=5$\\,s & $\\theta$ final ($\\dg$) & $\\varphi-\\theta$ ($\\dg$) & $e_L$ final & $L_g{+}L_d$ avant & $L_g{+}L_d$ après", rows))

# macros
s = ""
mc = V["E4_mc20"]; mc3 = V["E4_mc30"]
s += num("mcOk", f(mc["ok_pct"], 0)) + num("mcOs", f(mc["os_max"], 1)) + num("mcTcinq", f(mc["t5_max"], 2)) + num("mcErr", f(mc["err_max"], 2)) + num("mcN", mc["n"])
s += num("mcOsT", f(mc3["os_max"], 1))
s += num("satTRetour", f(V["E5_sat"]["t_retour"], 1)) + num("satTRetourNo", f(V["E5_sat"]["t_retour_sans_antiwindup"], 1))
s += num("EdeuxRetourT", f(V["E2"]["retour"]["t5"], 2))
s += num("EtroisT", f(V["E3"]["echelon_apres_chute"]["t5"], 2)) + num("EtroisBruitOs", f(V["E3"]["chute_bruit"]["os"], 1))
s += num("jeuMin", f(COL["jeu_min_mm"], 1)) + num("zMinMobile", f(COL["z_min_mobile_mm"], 1))
s += num("alphaBasse", f(COL["alpha_butee_basse"], 1)) + num("alphaHaute", f(COL["alpha_butee_haute"], 1))
s += num("coupleBalourd", f(1000 * COL["couple_balourd_Nm"], 1)) + num("coupleServo", f(1000 * COL["couple_servo_Nm"], 0))
s += num("margeCouple", f(COL["couple_servo_Nm"] / COL["couple_balourd_Nm"], 0))
s += num("vDixLux", f(EL["V_10lux"], 2)) + num("vCentLux", f(EL["V_100lux"], 2)) + num("vMilleLux", f(EL["V_1000lux"], 2))
s += num("lsbmV", f(EL["LSB_mV"], 1)) + num("pLdrMax", f(EL["P_LDR_max_mW"], 1)) + num("cMinUF", f(EL["C_decouplage_min_uF"], 0))
L = {r["loi"].split()[0]: r for r in V["comparaison"]}
oo, pp, pi = L["Tout-ou-rien"], L["P"], L["PI"]
s += num("lawOnT", f(oo["t5"])) + num("lawOnOs", f(oo["os"], 1)) + num("lawOnTravel", f(oo["noise_travel"], 2)) + num("lawOnRms", f(oo["noise_err_rms"], 2))
s += num("lawPTravel", f(pp["noise_travel"], 3)) + num("lawRatio", f(oo["noise_travel"] / pp["noise_travel"], 0))
s += num("lawPiT", f(pi["t5"])) + num("lawPiOs", f(pi["os"], 1)) + num("lawPiErr", f(pi["err"])) + num("lawPErr", f(pp["err"]))
s += num("lawPiDay", f(pi["day_err_max"])) + num("lawPDay", f(pp["day_err_max"]))
rg = {r["reglage"][0]: r for r in V["reglages"]}
s += num("regAT", f(rg["A"]["t5"])) + num("regCOs", f(rg["C"]["os"], 1)) + num("regCMarge", f(rg["C"]["marge_gain"], 1)) + num("regBMarge", f(rg["B"]["marge_gain"], 1))
d = {r["defaut"][4:7]: r for r in V["E5_defaut"]}
s += num("defTheta", f(V["E5_defaut"][0]["theta_final"], 1)) + num("defErr", f(abs(V["E5_defaut"][0]["erreur_finale"]), 1))
s += num("defSumAv", f(V["E5_defaut"][0]["somme_avant"], 2)) + num("defSumAp", f(V["E5_defaut"][0]["somme_apres"], 2))
o10 = next(r for r in V["original"] if abs(r["eta"] - 0.10) < 1e-9); o20 = next(r for r in V["original"] if abs(r["eta"] - 0.20) < 1e-9)
s += num("origTen", f(o10["pred_zm"])) + num("origSen", f(o10["sim"])) + num("origTwenty", f(o20["sim"])) + num("origPTwenty", f(o20["pred_zm"]))
W("val_numbers.tex", s)
print("ok", len(s))

# ---- BOM complete pour le dossier de prefabrication
import csv
rows = list(csv.reader(open(os.path.join(ROOT, "08_CAO_schema_prefabrication", "electronics", "BOM.csv"), encoding="utf-8-sig"), delimiter=";"))[1:]
U = {"Ω": "$\\Omega$", "≤": "$\\le$", "≥": "$\\ge$", "θ": "$\\theta$", "µ": "\\textmu{}", "Ø": "$\\varnothing$", "±": "$\\pm$", "×": "$\\times$"}
def uni(t):
    for k, v in U.items(): t = t.replace(k, v)
    return t
esc = lambda t: uni(t.replace("&", "\\&").replace("_", "\\_").replace("#", "\\#").replace("%", "\\%").replace("~", "\\~{}"))
out = ""
for r in rows:
    if r[1] == "TOTAL":
        out += f"\\midrule\n & \\textbf{{Total indicatif}} & & & & & & \\textbf{{{r[7].replace('.', '{,}')}}} \\\\\n"
        continue
    out += f"{esc(r[0])} & {esc(r[1])} & {r[2]} & {esc(r[3])} & {esc(r[4])} & {esc(r[5])} & {r[6].replace('.', '{,}')} & {r[7].replace('.', '{,}')} \\\\\n"
W("val_tab_bom.tex", "\\begin{longtable}{@{}p{1.2cm}p{3.6cm}p{0.6cm}p{3.4cm}p{2.0cm}p{2.0cm}p{0.9cm}p{0.9cm}@{}}\n\\toprule\nRéf. & Désignation & Qté & Fonction & Tension & Interface & P.U. (\\texteuro) & Total \\\\\n\\midrule\n\\endhead\n" + out + "\\bottomrule\n\\end{longtable}\n")
