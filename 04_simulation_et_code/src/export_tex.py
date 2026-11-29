"""Convertit results/metrics.json en macros et tableaux LaTeX (report/gen/)."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "results"); FIG_DIR = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
M = json.load(open(os.path.join(RES_DIR, "metrics.json")))
OUT = os.path.join(ROOT, "06_Rapport_Overleaf", "overleaf_project", "gen"); os.makedirs(OUT, exist_ok=True)


def f(x, nd=2):
    return f"{x:.{nd}f}".replace(".", "{,}")


def wrap(spec, header, rows, mid=""):
    return ("\\begin{tabular}{" + spec + "}\n\\toprule\n" + header + " \\\\\n" + mid + "\\midrule\n" + rows + "\\bottomrule\n\\end{tabular}\n")


def num(name, val):
    return f"\\newcommand{{\\{name}}}{{{val}}}\n"


s = ""
s += num("gZero", f(M["g0"], 4)) + num("KiZero", f(M["Ki0"], 2)) + num("zetaZero", f(M["zeta0"], 2)) + num("wnZero", f(M["wn0"], 2))
s += num("olServoT", f(M["ol_servo"]["t95"], 2))
s += num("olDayErr", f(M["ol_day_err_max"], 0))
c = M["step_cl"]
s += num("clT", f(c["t_band"], 2)) + num("clOS", f(c["overshoot_pct"], 1)) + num("clErr", f(c["final_err"], 2))
s += num("dayErrMax", f(M["day_cl_err_max"], 2)) + num("dayErrRms", f(M["day_cl_err_rms"], 2))
s += num("dayPhiDot", f(M["day_phidot_max"], 3)) + num("dayLag", f(M["day_lag_theory"], 3))
v = M["val"]
s += num("valTauF", f(v["tau_f_eq"], 3)) + num("valRmsTwo", f(100 * v["rms2"], 1)) + num("valRmsThree", f(100 * v["rms3"], 1))
s += num("valOsSim", f(v["os_sim"], 1)) + num("valOsThree", f(v["os3"], 1))
s += num("polesThreeReal", f(-v["poles3"][0][0], 1)) + num("polesThreeRe", f(-v["poles3"][1][0], 2)) + num("polesThreeIm", f(v["poles3"][1][1], 2))
s += num("tThreeAw", f(M["T3"]["aw"]["t_recov"], 1)) + num("tThreeNoAw", f(M["T3"]["noaw"]["t_recov"], 1))
open(os.path.join(OUT, "numbers.tex"), "w").write(s)

# tableau balayage K_P
rows = ""
for r in M["sweep"]:
    mark = "\\rowcolor{hl}" if r["Kp"] == 2 else ""
    rows += f"{mark}{f(r['Kp'], 2 if r['Kp'] < 1 else 1)} & {f(r['Ki'], 2)} & {f(r['wn'], 1)} & {f(r['zeta'], 2)} & {f(r['t5'], 2)} & {f(r['os_th'], 1)} & {f(r['os_sim'], 1)} \\\\\n"
hdr = "$K_P$ ($\\dg$) & $K_i$ (s$^{-1}$) & $\\omega_n$ (rad/s) & $\\zeta$ (2\\textsuperscript{e} ord.) & $t_{5\\%}$ (s) & dépass. théo. (\\%) & dépass. simul. (\\%)"
open(os.path.join(OUT, "tab_sweep.tex"), "w").write(wrap("@{}rrrrrrr@{}", hdr, rows))

rows = ""
for r in M["T1"]:
    rows += f"{r['phi']} & {f(r['theta'], 2)} & {f(r['final_err'], 2)} & {f(r['t_1deg'], 2)} \\\\\n"
hdr = "Source ($\\dg$) & $\\theta$ final ($\\dg$) & Erreur finale ($\\dg$) & Temps pour $|\\delta|\\le1\\dg$ (s)"
open(os.path.join(OUT, "tab_T1.tex"), "w").write(wrap("@{}cccc@{}", hdr, rows))

rows = ""
for r in M["T4"]:
    def cell(d):
        t5 = "non atteint" if d["t5"] is None else f(d["t5"], 2)
        return f"{t5} & {f(d['os'], 1)} & {f(d['err'], 2)}"
    rows += f"{f(r['I'], 2)} & {cell(r['norm'])} & {cell(r['raw'])} \\\\\n"
hdr = " & \\multicolumn{3}{c}{$e_L$ normalisée} & \\multicolumn{3}{c}{différence brute}"
mid = "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\n$I$ & $t_{5\\%}$ (s) & dépass. (\\%) & err. ($\\dg$) & $t_{5\\%}$ (s) & dépass. (\\%) & err. ($\\dg$) \\\\\n"
open(os.path.join(OUT, "tab_T4.tex"), "w").write(wrap("@{}c ccc ccc@{}", hdr, rows, mid))

rows = ""
names = {"incremental": "incrémental", "absolute": "absolu"}
for r in M["abs_vs_inc"]:
    rows += f"{names[r['mode']]} & {f(r['Kp'], 0)} & " + " & ".join(f(e, 2) for e in r["err"]) + " \\\\\n"
hdr = "Forme & $K_P$ ($\\dg$) & \\multicolumn{3}{c}{Erreur finale $\\varphi-\\theta$ ($\\dg$) pour $\\varphi=40,85,130\\dg$}"
open(os.path.join(OUT, "tab_abs.tex"), "w").write(wrap("@{}llccc@{}", hdr, rows))

rows = ""
for r in M["noise"]:
    rows += f"{f(r['dz'], 2)} & {f(r['rms'], 2)} & {f(r['dmax'], 2)} & {f(r['travel'], 3)} \\\\\n"
hdr = "$e_{dz}$ & Erreur rms ($\\dg$) & Erreur max ($\\dg$) & Mouvement du servo ($\\dg$/s)"
open(os.path.join(OUT, "tab_noise.tex"), "w").write(wrap("@{}cccc@{}", hdr, rows))
print("ok")
