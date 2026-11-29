> **`suiveur_solaire.slx`** (modèle graphique) est fourni ; il a été généré par `make_slx.py` sans MATLAB et n'a pas été ouvert dans Simulink. Si MATLAB le refuse, `build_model` le recrée.

# Modèle Simulink du suiveur solaire (phase 5)

> **Statut honnête.** Ces fichiers ont été écrits sans accès à MATLAB. Le script `build_model.m`
> construit le modèle, mais il n'a **pas été exécuté** par l'auteur du dépôt. Les valeurs de référence
> (`reference_python.json`) viennent de la simulation Python, qui, elle, est testée (19 tests `pytest`).
> À faire par le groupe : exécuter les 3 commandes ci-dessous (MATLAB Online suffit), corriger un éventuel
> message d'erreur, puis vérifier que `run_tests` annonce `critere_ok = true` et des écarts faibles avec Python.

## Utilisation

```matlab
cd simulink
params        % parametres nominaux dans le workspace
build_model   % cree et enregistre suiveur_solaire.slx
run_tests     % E1-E5, 3 reglages, essai original -> ../../05_Resultats_figures_csv/results/simulink_resultats.csv et .../figures_simulink/*.png
```

## Rôle de chaque bloc (lien avec les équations de la phase 3)

| Bloc | Équation / rôle |
|---|---|
| Source phi (Step) | direction de la source φ(t) |
| Intensité I (Step) | intensité directe I(t), perturbation de l'essai E3 |
| Écart delta (Sum) | δ = φ − θ (retour négatif) |
| LDR gauche / droite (Fcn) | L_g = L₀ + I·σ(δ), L_d = L₀ + I·(1−σ(δ)), σ = ½[1+tanh(δ/δ_w)] ; `eta` = désaccord de sensibilité, `fault_g/d` = défaut (LDR coupée) |
| Bruit + ZOH + Échelle + Sat + Quantif | acquisition : bruit de mesure, échantillonnage T_s, CAN 10 bits |
| Normalisation e_L (Fcn) | e_L = (L_g − L_d)/(L_g + L_d + ε) |
| Filtre tau_f | e_f[k] = e_f[k−1] + α(e_L[k] − e_f[k−1]), α = T_s/(τ_f+T_s) |
| Zone morte | e_dz = 0,02 |
| Gain Kp | K_P = 2° |
| Mémoire de consigne (Discrete-Time Integrator, Backward Euler, sortie limitée) | θ_c[k] = sat(θ_c[k−1] + K_P·ē[k]) : loi incrémentale + anti-emballement |
| Moins th0 / Servo 1er ordre / Plus th0 | τ_s θ̇ + θ = θ_c avec condition initiale θ(0)=θ₀ |
| Limiteur de vitesse | |θ̇| ≤ 400 °/s |
| Butées mécaniques (Saturation) | 20° ≤ θ ≤ 160° |

## Hypothèses et écarts connus avec le code Python

- Le bruit de mesure est ajouté à chaque éclairement comme en Python, mais le générateur aléatoire diffère : comparer les
  statistiques, pas les valeurs point à point.
- Le servo est un `Transfer Fcn` continu suivi d'un limiteur de vitesse (le code Python intègre un pas exact et limite l'incrément) ;
  l'écart est négligeable car la vitesse de consigne (≤ 40 °/s) reste très inférieure à 400 °/s.
- Solveur à pas fixe `ode4`, pas `dt = 5 ms`, loi échantillonnée à `T_s = 50 ms`.
