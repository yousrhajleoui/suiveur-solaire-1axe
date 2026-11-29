"""Genere la BOM (CSV + XLSX), la netlist et le schema electrique modifiable (diagrams.net).
Usage : python3 electronics/make_docs.py
Les prix sont des ESTIMATIONS (non verifiees aupres d'un fournisseur) ; liens = fiches techniques."""
import csv, os, sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
esc = lambda t: escape(t, {'"': '&quot;'})
OUT = os.path.dirname(os.path.abspath(__file__))

SG90 = "https://bit.nkust.edu.tw/~csshieh/teach/111A/mc/datasheet/SG90.pdf"
GL = "https://www.digikey.sg/htmldatasheets/production/2014143/0/0/1/gl5528.html"
NANO = "https://docs.arduino.cc/resources/datasheets/A000005-datasheet.pdf"
BOM = [  # ref, designation, qte, fonction, alimentation, interface, prix_unit_eur(estim.), source
 ("M1", "Servomoteur SG90 (TowerPro)", 1, "Actionneur : oriente l'axe", "4,8-6 V (blocage ~650 mA)", "PWM 50 Hz, 0,5-2,4 ms", 3.0, SG90),
 ("R_LDR1,2", "Photorésistance GL5528", 2, "Capteurs différentiels gauche/droite", "5 V via pont diviseur", "analogique", 0.3, GL),
 ("U1", "Carte Arduino Nano (ATmega328P)", 1, "Exécute l'algorithme (CAN 10 bits, PWM)", "5 V (USB ou Vin)", "A0, A1 (CAN) ; D9 (PWM)", 6.0, NANO),
 ("R1,R2", "Résistance 4,7 kΩ 1 % 0,25 W", 2, "Partie fixe des ponts diviseurs", "-", "-", 0.05, "catalogue distributeur"),
 ("R3", "Résistance 220 Ω 0,25 W", 1, "Limite le courant sur la broche PWM", "-", "-", 0.05, "catalogue distributeur"),
 ("C1,C2", "Condensateur céramique 100 nF", 2, "Filtrage du bruit sur A0 et A1", "16 V mini", "-", 0.10, "catalogue distributeur"),
 ("C3", "Condensateur électrolytique 1000 µF / 16 V", 1, "Découplage de l'alimentation du servo", "16 V mini", "-", 0.40, "catalogue distributeur"),
 ("F1", "Fusible réarmable PTC 1,1 A", 1, "Protection de l'alimentation du servo", "6 V", "-", 0.30, "catalogue distributeur"),
 ("D1", "Diode Schottky 1N5819", 1, "Protection contre l'inversion de polarité", "40 V / 1 A", "-", 0.15, "catalogue distributeur"),
 ("PS1", "Alimentation 5 V / 2 A stabilisée", 1, "Alimente le servo (distincte de la logique)", "5 V DC", "-", 5.0, "catalogue distributeur"),
 ("PS2", "Câble USB (alimentation logique 5 V)", 1, "Alimente la carte Arduino", "5 V / 0,5 A", "USB", 2.0, "catalogue distributeur"),
 ("RV1", "Potentiomètre 10 kΩ linéaire (facultatif)", 1, "Mesure indépendante de θ", "5 V", "analogique A2", 0.8, "catalogue distributeur"),
 ("ME1", "Socle aluminium 100x150x6 mm", 1, "Base du suiveur", "-", "-", 4.0, "découpe atelier"),
 ("ME2", "Montant aluminium 56x105x8 mm (ou PLA)", 2, "Support de l'axe et du servo", "-", "-", 3.0, "découpe / impression 3D"),
 ("ME3", "Panneau 100x70x4 mm (masse ≤ 80 g)", 1, "Plaque orientable portant les LDR", "-", "-", 4.0, "plaque / cellule 5 V"),
 ("ME4", "Bague bronze fritté 6x10x8 mm", 1, "Palier de l'axe passif", "-", "-", 1.0, "catalogue distributeur"),
 ("ME5", "Axe acier Ø6 h6, L = 16 mm", 1, "Axe passif côté -y", "-", "-", 0.5, "catalogue distributeur"),
 ("ME6", "Goujon acier Ø4 (butées)", 2, "Butées mécaniques à 18° et 162°", "-", "-", 0.2, "catalogue distributeur"),
 ("ME7", "Patte de butée acier 2 mm", 1, "Vient en butée sur les goujons", "-", "-", 0.3, "découpe atelier"),
 ("ME8", "Cloison PLA noir mat 3x40x25 mm", 1, "Sépare les deux LDR", "-", "-", 0.5, "impression 3D"),
 ("ME9", "Blocs d'extrémité 12x4x13 mm", 2, "Lient le panneau à l'axe et au servo", "-", "-", 0.5, "impression 3D"),
 ("ME10", "Vis M3 x 8 + écrous (lot de 12)", 1, "Fixations", "-", "-", 1.0, "catalogue distributeur"),
]
hdr = ["Réf.", "Désignation / référence", "Qté", "Fonction", "Alimentation / tension", "Interface", "Prix unitaire indicatif (€, estimation)", "Total (€)", "Source / fiche technique"]
rows = [[r[0], r[1], r[2], r[3], r[4], r[5], r[6], round(r[2] * r[6], 2), r[7]] for r in BOM]
total = round(sum(r[7] for r in rows), 2)
with open(os.path.join(OUT, "BOM.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(hdr); w.writerows(rows); w.writerow(["", "TOTAL", "", "", "", "", "", total, ""])
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook(); ws = wb.active; ws.title = "BOM"
    ws.append(hdr)
    for i, r in enumerate(rows, start=2):
        ws.append(r[:7] + [f"=C{i}*G{i}", r[8]])
    n = len(rows) + 1
    ws.append(["", "TOTAL", "", "", "", "", "", f"=SUM(H2:H{n})", ""])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="005C96")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for col, wd in zip("ABCDEFGHI", (10, 42, 6, 40, 24, 24, 18, 10, 60)):
        ws.column_dimensions[col].width = wd
    ws.freeze_panes = "A2"
    ws.append([]); ws.append(["Prix = estimations non vérifiées auprès d'un fournisseur ; à confirmer avant tout achat."])
    wb.save(os.path.join(OUT, "BOM.xlsx"))
except Exception as e:                                           # pragma: no cover
    print("xlsx non genere :", e, file=sys.stderr)

NET = [  # net, broche, composant
 ("+5V_LOGIQUE", "U1.5V", "Nano"), ("+5V_LOGIQUE", "R_LDR1.1", "LDR gauche"), ("+5V_LOGIQUE", "R_LDR2.1", "LDR droite"),
 ("+5V_LOGIQUE", "RV1.1", "potentiomètre"),
 ("A0", "R_LDR1.2", "LDR gauche"), ("A0", "R1.1", "4,7 kΩ"), ("A0", "C1.1", "100 nF"), ("A0", "U1.A0", "Nano"),
 ("A1", "R_LDR2.2", "LDR droite"), ("A1", "R2.1", "4,7 kΩ"), ("A1", "C2.1", "100 nF"), ("A1", "U1.A1", "Nano"),
 ("A2", "RV1.W", "potentiomètre"), ("A2", "U1.A2", "Nano"),
 ("PWM", "U1.D9", "Nano"), ("PWM", "R3.1", "220 Ω"), ("PWM_SERVO", "R3.2", "220 Ω"), ("PWM_SERVO", "M1.SIG", "SG90"),
 ("+5V_SERVO_BRUT", "PS1.+", "alim 5 V/2 A"), ("+5V_SERVO_BRUT", "D1.A", "1N5819"),
 ("+5V_SERVO_PROT", "D1.K", "1N5819"), ("+5V_SERVO_PROT", "F1.1", "PTC"),
 ("+5V_SERVO", "F1.2", "PTC"), ("+5V_SERVO", "C3.+", "1000 µF"), ("+5V_SERVO", "M1.VCC", "SG90"),
 ("GND", "U1.GND", "Nano"), ("GND", "R1.2", "4,7 kΩ"), ("GND", "R2.2", "4,7 kΩ"), ("GND", "C1.2", "100 nF"), ("GND", "C2.2", "100 nF"),
 ("GND", "RV1.3", "potentiomètre"), ("GND", "PS1.-", "alim 5 V/2 A"), ("GND", "C3.-", "1000 µF"), ("GND", "M1.GND", "SG90"),
]
with open(os.path.join(OUT, "netlist.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["Net", "Broche", "Composant"]); w.writerows(NET)

# --------------------------- schema diagrams.net (mxGraph) ----------------------------------
cells = []; nid = [2]
def box(label, x, y, w=130, h=50, fill="#dae8fc", stroke="#6c8ebf"):
    nid[0] += 1; i = f"n{nid[0]}"
    cells.append(f'<mxCell id="{i}" value="{esc(label)}" style="rounded=1;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    return i
def link(a, b, label="", color="#000000", dashed=False):
    nid[0] += 1
    st = f"endArrow=classic;html=1;strokeColor={color};" + ("dashed=1;" if dashed else "")
    cells.append(f'<mxCell id="e{nid[0]}" value="{esc(label)}" style="{st}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')
ps1 = box("Alim 5 V / 2 A (servo)", 20, 40, 150, 50, "#f8cecc", "#b85450")
d1 = box("D1 1N5819<br>inversion polarité", 210, 40, 130, 50, "#fff2cc", "#d6b656")
f1 = box("F1 PTC 1,1 A", 380, 40, 110, 50, "#fff2cc", "#d6b656")
c3 = box("C3 1000 µF", 530, 140, 110, 40, "#fff2cc", "#d6b656")
m1 = box("M1 Servo SG90<br>4,8-6 V", 530, 40, 130, 50, "#d5e8d4", "#82b366")
usb = box("USB 5 V (logique)", 20, 240, 150, 50, "#f8cecc", "#b85450")
u1 = box("U1 Arduino Nano<br>CAN 10 bits, PWM D9", 260, 230, 170, 70, "#dae8fc", "#6c8ebf")
ldr1 = box("LDR gauche (GL5528)<br>+ R1 4,7 kΩ + C1 100 nF", 20, 360, 190, 55, "#e1d5e7", "#9673a6")
ldr2 = box("LDR droite (GL5528)<br>+ R2 4,7 kΩ + C2 100 nF", 260, 360, 190, 55, "#e1d5e7", "#9673a6")
rv1 = box("RV1 potentiomètre (facultatif)", 500, 360, 190, 55, "#e1d5e7", "#9673a6")
r3 = box("R3 220 Ω", 480, 240, 90, 40, "#fff2cc", "#d6b656")
gnd = box("Masse commune (point unique)", 260, 470, 220, 40, "#f5f5f5", "#666666")
link(ps1, d1, "+5 V"); link(d1, f1); link(f1, m1, "+5 V servo"); link(f1, c3, "", dashed=True)
link(usb, u1, "+5 V logique"); link(ldr1, u1, "A0"); link(ldr2, u1, "A1"); link(rv1, u1, "A2")
link(u1, r3, "D9 (PWM)"); link(r3, m1, "signal")
link(ps1, gnd, "GND", "#666666", True); link(u1, gnd, "GND", "#666666", True); link(m1, gnd, "GND", "#666666", True)
NOTE = ("Schéma d'architecture électrique modifiable (diagrams.net). Alimentation du servo distincte de la "
        "logique, masses reliées en un seul point. Valeurs vérifiées par electronics/check_electrical.py. "
        "A vérifier sur les fiches avant toute fabrication.")
note = ('<mxCell id="note" value="' + esc(NOTE) + '" style="text;html=1;whiteSpace=wrap;" vertex="1" parent="1">'
        '<mxGeometry x="20" y="540" width="640" height="50" as="geometry"/></mxCell>')
xml = ('<mxfile host="app.diagrams.net"><diagram name="Architecture electrique" id="elec"><mxGraphModel dx="900" dy="600" grid="1" '
       'gridSize="10" page="1" pageWidth="827" pageHeight="1169"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
       + "".join(cells) + note + '</root></mxGraphModel></diagram></mxfile>')
ET.fromstring(xml)                                              # validation XML
open(os.path.join(OUT, "schema_electrique.drawio"), "w", encoding="utf8").write(xml)
print("BOM total estimé :", total, "EUR ;", len(BOM), "lignes ;", len(NET), "connexions")
