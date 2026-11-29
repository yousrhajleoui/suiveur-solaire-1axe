"""Genere suiveur_solaire.slx (fichier Simulink) SANS MATLAB, a partir de la meme description que build_model.m,
et dessine le schema bloc (figure 26). Le .slx est un zip de fichiers XML.
ATTENTION : fichier genere sans MATLAB -> NON TESTE a l'ouverture. Si MATLAB le refuse : executer build_model.m
(meme modele, construit par MATLAB lui-meme). Usage : python3 make_slx.py
"""
import os, zipfile
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MODEL = "suiveur_solaire"

# (nom, BlockType, [x1,y1,x2,y2], {parametres})
B = []
def blk(n, t, pos, **p): B.append((n, t, pos, p))
blk("Source phi", "Step", [30, 60, 80, 90], Time="t_step", Before="phi0", After="phi1")
blk("Intensite I", "Step", [30, 140, 80, 170], Time="t_I", Before="I_nom", After="I_nom*I_drop")
blk("Horloge", "Clock", [30, 220, 60, 240])
blk("Ecart delta", "Sum", [130, 60, 160, 90], Inputs="+-")
blk("Mux optique", "Mux", [200, 110, 205, 200], Inputs="3")
blk("LDR gauche", "Fcn", [250, 90, 400, 120], Expr="((u(3)<t_fault)+(u(3)>=t_fault)*(1-fault_g))*(1+eta)*(L0+u(2)*0.5*(1+tanh(u(1)/delta_w)))+(u(3)>=t_fault)*fault_g*L0")
blk("LDR droite", "Fcn", [250, 170, 400, 200], Expr="((u(3)<t_fault)+(u(3)>=t_fault)*(1-fault_d))*(L0+u(2)*0.5*(1-tanh(u(1)/delta_w)))+(u(3)>=t_fault)*fault_d*L0")
CH = [("g", 90, "LDR gauche"), ("d", 170, "LDR droite")]
for c, y, _ in CH:
    blk("Bruit " + c, "RandomNumber", [420, y - 50, 450, y - 30], Mean="0", Variance="noise_pow", Seed="1234", SampleTime="Ts")
    blk("Somme bruit " + c, "Sum", [470, y - 5, 495, y + 20], Inputs="++")
    blk("ZOH " + c, "ZeroOrderHold", [515, y - 5, 545, y + 20], SampleTime="Ts")
    blk("Echelle " + c, "Gain", [565, y - 5, 595, y + 20], Gain="1/L_fs")
    blk("Sat CAN " + c, "Saturate", [615, y - 5, 645, y + 20], UpperLimit="1", LowerLimit="0")
    blk("Quantif " + c, "Quantizer", [665, y - 5, 695, y + 20], QuantizationInterval="1/(2^adc_bits-1)")
    blk("Pleine echelle " + c, "Gain", [715, y - 5, 745, y + 20], Gain="L_fs")
blk("Mux Lg Ld", "Mux", [770, 120, 775, 200], Inputs="2")
blk("Normalisation e_L", "Fcn", [800, 145, 950, 175], Expr="(u(1)-u(2))/(u(1)+u(2)+eps_n)")
blk("Filtre tau_f", "DiscreteTransferFcn", [980, 145, 1060, 175], Numerator="[alpha 0]", Denominator="[1 -(1-alpha)]", SampleTime="Ts")
blk("Zone morte", "DeadZone", [1080, 145, 1130, 175], LowerValue="-e_dz", UpperValue="e_dz")
blk("Gain Kp", "Gain", [1150, 145, 1190, 175], Gain="Kp")
blk("Memoire de consigne (integrateur)", "DiscreteIntegrator", [1210, 135, 1290, 185], IntegratorMethod="Integration: Backward Euler",
    gainval="1/Ts", SampleTime="Ts", InitialCondition="th0", LimitOutput="on", UpperSaturationLimit="th_max", LowerSaturationLimit="th_min")
blk("Moins th0", "Sum", [1310, 140, 1335, 170], Inputs="+-")
blk("Cste th0", "Constant", [1250, 215, 1290, 235], Value="th0")
blk("Servo 1er ordre", "TransferFcn", [1355, 140, 1435, 170], Numerator="1", Denominator="[tau_s 1]")
blk("Plus th0", "Sum", [1455, 140, 1480, 170], Inputs="++")
blk("Limiteur de vitesse", "RateLimiter", [1500, 140, 1560, 170], RisingSlewLimit="rate_max", FallingSlewLimit="-rate_max")
blk("Butees mecaniques", "Saturate", [1580, 140, 1630, 170], UpperLimit="th_max", LowerLimit="th_min")
for n, v, pos in (("theta_out", "theta_ts", [1700, 140, 1770, 170]), ("thetac_out", "thetac_ts", [1330, 60, 1400, 90]),
                  ("phi_out", "phi_ts", [130, 10, 200, 40]), ("e_out", "e_ts", [980, 60, 1050, 90])):
    blk(n, "ToWorkspace", pos, VariableName=v, SaveFormat="Timeseries")
L = [("Source phi", "Ecart delta", 1), ("Ecart delta", "Mux optique", 1), ("Intensite I", "Mux optique", 2), ("Horloge", "Mux optique", 3),
     ("Mux optique", "LDR gauche", 1), ("Mux optique", "LDR droite", 1)]
for c, y, src in CH:
    k = 1 if c == "g" else 2
    L += [(src, "Somme bruit " + c, 1), ("Bruit " + c, "Somme bruit " + c, 2), ("Somme bruit " + c, "ZOH " + c, 1), ("ZOH " + c, "Echelle " + c, 1),
          ("Echelle " + c, "Sat CAN " + c, 1), ("Sat CAN " + c, "Quantif " + c, 1), ("Quantif " + c, "Pleine echelle " + c, 1), ("Pleine echelle " + c, "Mux Lg Ld", k)]
L += [("Mux Lg Ld", "Normalisation e_L", 1), ("Normalisation e_L", "Filtre tau_f", 1), ("Normalisation e_L", "e_out", 1), ("Filtre tau_f", "Zone morte", 1),
      ("Zone morte", "Gain Kp", 1), ("Gain Kp", "Memoire de consigne (integrateur)", 1), ("Memoire de consigne (integrateur)", "Moins th0", 1),
      ("Cste th0", "Moins th0", 2), ("Memoire de consigne (integrateur)", "thetac_out", 1), ("Moins th0", "Servo 1er ordre", 1), ("Servo 1er ordre", "Plus th0", 1),
      ("Cste th0", "Plus th0", 2), ("Plus th0", "Limiteur de vitesse", 1), ("Limiteur de vitesse", "Butees mecaniques", 1), ("Butees mecaniques", "theta_out", 1),
      ("Butees mecaniques", "Ecart delta", 2), ("Source phi", "phi_out", 1)]

# ----------------------------------------------------------------- .slx (zip de XML)
sid = {b[0]: i + 1 for i, b in enumerate(B)}
def P(n, v): return f'<P Name="{n}">{escape(str(v))}</P>'
x = ['<?xml version="1.0" encoding="utf-8"?>', '<ModelInformation Version="1.0"><Model>', P("Name", MODEL),
     P("SolverType", "Fixed-step"), P("Solver", "ode4"), P("FixedStep", "dt"), P("StopTime", "10"),
     P("PreLoadFcn", "if ~exist('tau_s','var'), params; end"), '<System>', P("Name", MODEL), P("Location", "[100, 100, 1500, 700]"), P("Open", "off")]
for n, t, pos, p in B:
    x.append(f'<Block BlockType="{t}" Name="{escape(n)}" SID="{sid[n]}">' + P("Position", "[%d, %d, %d, %d]" % tuple(pos)) + "".join(P(k, v) for k, v in p.items()) + "</Block>")
groups = {}
for a, b, port in L: groups.setdefault(a, []).append((b, port))
for a, dst in groups.items():
    s = f'<Line>{P("ZOrder", 1)}{P("Src", f"{sid[a]}#out:1")}'
    if len(dst) == 1: s += P("Dst", f"{sid[dst[0][0]]}#in:{dst[0][1]}")
    else: s += "".join(f'<Branch>{P("Dst", f"{sid[b]}#in:{pt}")}</Branch>' for b, pt in dst)
    x.append(s + "</Line>")
x += ["</System></Model></ModelInformation>"]
CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/vnd.mathworks.simulink.model+xml"/>'
      '<Override PartName="/metadata/coreProperties.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
      '<Override PartName="/metadata/mwcoreProperties.xml" ContentType="application/vnd.mathworks.package.coreProperties+xml"/>'
      '<Override PartName="/simulink/blockdiagram.xml" ContentType="application/vnd.mathworks.simulink.blockDiagram+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.mathworks.com/simulink/2010/relationships/blockDiagram" Target="simulink/blockdiagram.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="metadata/coreProperties.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.mathworks.com/package/2012/relationships/coreProperties" Target="metadata/mwcoreProperties.xml"/></Relationships>')
CORE = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><coreProperties xmlns="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>suiveur_solaire</dc:title><dc:creator>Yousr Hajleoui, Rabeb Ltaif</dc:creator></coreProperties>')
MWCORE = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><mwcoreProperties xmlns="http://schemas.mathworks.com/package/2012/relationships">'
          '<contentType>application/vnd.mathworks.simulink.model</contentType><contentTypeIsMLInfo>false</contentTypeIsMLInfo>'
          '<matlabRelease>R2021a</matlabRelease></mwcoreProperties>')
out = os.path.join(HERE, MODEL + ".slx")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", CT); z.writestr("_rels/.rels", RELS)
    z.writestr("metadata/coreProperties.xml", CORE); z.writestr("metadata/mwcoreProperties.xml", MWCORE)
    z.writestr("simulink/blockdiagram.xml", "".join(x))
import xml.dom.minidom as md
with zipfile.ZipFile(out) as z:
    for n in z.namelist(): md.parseString(z.read(n))       # XML bien forme
print(out, os.path.getsize(out), "octets ;", len(B), "blocs,", len(groups), "liaisons")

# ----------------------------------------------------------------- schema bloc (figure 26)
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
FIG = os.path.join(ROOT, "05_Resultats_figures_csv", "figures")
col = {"Step": "#cfe3f7", "Clock": "#cfe3f7", "Sum": "#ffffff", "Mux": "#444444", "Fcn": "#ffe9b8", "Gain": "#e4f4dc", "Saturate": "#f6d5d5", "Quantizer": "#f6d5d5",
       "RandomNumber": "#cfe3f7", "ZeroOrderHold": "#e9e1f6", "DiscreteTransferFcn": "#e9e1f6", "DeadZone": "#f6d5d5", "DiscreteIntegrator": "#e9e1f6",
       "Constant": "#cfe3f7", "TransferFcn": "#e9e1f6", "RateLimiter": "#f6d5d5", "ToWorkspace": "#dddddd"}
fig, ax = plt.subplots(figsize=(15, 4.6)); ax.set_xlim(0, 1800); ax.set_ylim(260, 0); ax.axis("off")
cen = {}
SHORT = {"Somme bruit": "Σ bruit", "Pleine echelle": "×L_fs", "Quantif": "CAN", "Sat CAN": "Sat.", "Echelle": "÷L_fs", "Limiteur de vitesse": "Limiteur", "Butees mecaniques": "Butées",
         "Servo 1er ordre": "Servo", "Memoire de consigne (integrateur)": "Intégrateur\nécrêté", "Normalisation e_L": "Normalisation e_L", "Ecart delta": "δ = φ−θ"}
def short(n):
    for k, v in SHORT.items():
        if n.startswith(k): return v
    return n
for n, t, pos, p in B:
    x1, y1, x2, y2 = pos; w = max(x2 - x1, 8)
    ax.add_patch(Rectangle((x1, y1), w, y2 - y1, fc=col.get(t, "#fff"), ec="k", lw=0.8))
    cen[n] = (x1, x2, (y1 + y2) / 2)
    if t not in ("Mux",): ax.text((x1 + x2) / 2, y1 - 3 if t in ("Step", "ToWorkspace", "Clock", "Constant") else y2 + 11, short(n), ha="center", fontsize=6, va="bottom" if t in ("Step", "ToWorkspace", "Clock", "Constant") else "top")
for a, b, port in L:
    xa, ya = cen[a][1], cen[a][2]; xb, yb = cen[b][0], cen[b][2]
    if xb < xa: ax.plot([xa, xa + 8, xa + 8, xb - 8, xb - 8, xb], [ya, ya, 235, 235, yb, yb], color="#C0392B", lw=0.7)   # retour (theta)
    else: ax.plot([xa, (xa + xb) / 2, (xa + xb) / 2, xb], [ya, ya, yb, yb], color="#333", lw=0.7)
ax.set_title("Schéma bloc du modèle Simulink suiveur_solaire.slx (source → LDR → CAN → filtre → zone morte → Kp → intégrateur écrêté → servo → θ)", fontsize=9)
fig.tight_layout()
for e in ("png", "pdf"): fig.savefig(os.path.join(FIG, f"fig26_schema_bloc_simulink.{e}"), dpi=200)
print("fig26 ok")
