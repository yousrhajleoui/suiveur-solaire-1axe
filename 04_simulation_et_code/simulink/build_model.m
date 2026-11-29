function build_model()
%BUILD_MODEL  Construit et enregistre le modele Simulink suiveur_solaire.slx
%   Modele par blocs du suiveur solaire a un axe (phase 3 : equations ; phase 5 : Simulink).
%   Chaine : source phi -> ecart delta = phi - theta -> LDR gauche / droite (optique, cloison)
%            -> echantillonneur ZOH(Ts) -> CAN 10 bits -> normalisation e_L -> filtre passe-bas
%            -> zone morte -> gain Kp -> integrateur discret ecrete [th_min, th_max] (loi
%            incrementale + anti-emballement) -> servo 1er ordre + limiteur de vitesse + butees -> theta.
%   Execute params.m avant (variables dans le workspace de base).
mdl = 'suiveur_solaire';
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl); open_system(mdl);
set_param(mdl, 'SolverType','Fixed-step', 'Solver','ode4', 'FixedStep','dt', 'StopTime','10');

% ---------------- entrees -------------------------------------------------
blk(mdl, 'Source phi', 'simulink/Sources/Step', [30 60 80 90], 'Time','t_step', 'Before','phi0', 'After','phi1');
blk(mdl, 'Intensite I', 'simulink/Sources/Step', [30 140 80 170], 'Time','t_I', 'Before','I_nom', 'After','I_nom*I_drop');
blk(mdl, 'Horloge', 'simulink/Sources/Clock', [30 220 60 240]);
% ---------------- ecart et optique ----------------------------------------
blk(mdl, 'Ecart delta', 'simulink/Math Operations/Sum', [130 60 160 90], 'Inputs','+-');
blk(mdl, 'Mux optique', 'simulink/Signal Routing/Mux', [200 110 205 200], 'Inputs','3');
blk(mdl, 'LDR gauche', 'simulink/User-Defined Functions/Fcn', [250 90 400 120], 'Expr', ...
  '((u(3)<t_fault)+(u(3)>=t_fault)*(1-fault_g))*(1+eta)*(L0+u(2)*0.5*(1+tanh(u(1)/delta_w)))+(u(3)>=t_fault)*fault_g*L0');
blk(mdl, 'LDR droite', 'simulink/User-Defined Functions/Fcn', [250 170 400 200], 'Expr', ...
  '((u(3)<t_fault)+(u(3)>=t_fault)*(1-fault_d))*(L0+u(2)*0.5*(1-tanh(u(1)/delta_w)))+(u(3)>=t_fault)*fault_d*L0');
% bruit de mesure + chaine d'acquisition (ZOH, mise a l'echelle, saturation, quantification)
chan = {'g', 90; 'd', 170};
for k = 1:2
    c = chan{k,1}; y = chan{k,2};
    blk(mdl, ['Bruit ' c], 'simulink/Sources/Random Number', [420 y-50 450 y-30], ...
        'Mean','0', 'Variance','noise_pow', 'Seed','1234', 'SampleTime','Ts');
    blk(mdl, ['Somme bruit ' c], 'simulink/Math Operations/Sum', [470 y-5 495 y+20], 'Inputs','++');
    blk(mdl, ['ZOH ' c], 'simulink/Discrete/Zero-Order Hold', [515 y-5 545 y+20], 'SampleTime','Ts');
    blk(mdl, ['Echelle ' c], 'simulink/Math Operations/Gain', [565 y-5 595 y+20], 'Gain','1/L_fs');
    blk(mdl, ['Sat CAN ' c], 'simulink/Discontinuities/Saturation', [615 y-5 645 y+20], 'UpperLimit','1', 'LowerLimit','0');
    blk(mdl, ['Quantif ' c], 'simulink/Discontinuities/Quantizer', [665 y-5 695 y+20], 'QuantizationInterval','1/(2^adc_bits-1)');
    blk(mdl, ['Pleine echelle ' c], 'simulink/Math Operations/Gain', [715 y-5 745 y+20], 'Gain','L_fs');
end
blk(mdl, 'Mux Lg Ld', 'simulink/Signal Routing/Mux', [770 120 775 200], 'Inputs','2');
blk(mdl, 'Normalisation e_L', 'simulink/User-Defined Functions/Fcn', [800 145 950 175], 'Expr','(u(1)-u(2))/(u(1)+u(2)+eps_n)');
% ---------------- loi de commande ----------------------------------------
blk(mdl, 'Filtre tau_f', 'simulink/Discrete/Discrete Transfer Fcn', [980 145 1060 175], ...
    'Numerator','[alpha 0]', 'Denominator','[1 -(1-alpha)]', 'SampleTime','Ts');
blk(mdl, 'Zone morte', 'simulink/Discontinuities/Dead Zone', [1080 145 1130 175], 'LowerValue','-e_dz', 'UpperValue','e_dz');
blk(mdl, 'Gain Kp', 'simulink/Math Operations/Gain', [1150 145 1190 175], 'Gain','Kp');
blk(mdl, 'Memoire de consigne (integrateur)', 'simulink/Discrete/Discrete-Time Integrator', [1210 135 1290 185], ...
    'IntegratorMethod','Integration: Backward Euler', 'gainval','1/Ts', 'SampleTime','Ts', ...
    'InitialCondition','th0', 'LimitOutput','on', 'UpperSaturationLimit','th_max', 'LowerSaturationLimit','th_min');
% ---------------- servomoteur --------------------------------------------
blk(mdl, 'Moins th0', 'simulink/Math Operations/Sum', [1310 140 1335 170], 'Inputs','+-');
blk(mdl, 'Cste th0', 'simulink/Sources/Constant', [1250 215 1290 235], 'Value','th0');
blk(mdl, 'Servo 1er ordre', 'simulink/Continuous/Transfer Fcn', [1355 140 1435 170], 'Numerator','1', 'Denominator','[tau_s 1]');
blk(mdl, 'Plus th0', 'simulink/Math Operations/Sum', [1455 140 1480 170], 'Inputs','++');
blk(mdl, 'Limiteur de vitesse', 'simulink/Discontinuities/Rate Limiter', [1500 140 1560 170], 'RisingSlewLimit','rate_max', 'FallingSlewLimit','-rate_max');
blk(mdl, 'Butees mecaniques', 'simulink/Discontinuities/Saturation', [1580 140 1630 170], 'UpperLimit','th_max', 'LowerLimit','th_min');
% ---------------- sorties ---------------------------------------------------
blk(mdl, 'theta_out', 'simulink/Sinks/To Workspace', [1700 140 1770 170], 'VariableName','theta_ts', 'SaveFormat','Timeseries');
blk(mdl, 'thetac_out', 'simulink/Sinks/To Workspace', [1330 60 1400 90], 'VariableName','thetac_ts', 'SaveFormat','Timeseries');
blk(mdl, 'phi_out', 'simulink/Sinks/To Workspace', [130 10 200 40], 'VariableName','phi_ts', 'SaveFormat','Timeseries');
blk(mdl, 'e_out', 'simulink/Sinks/To Workspace', [980 60 1050 90], 'VariableName','e_ts', 'SaveFormat','Timeseries');
blk(mdl, 'Scope theta', 'simulink/Sinks/Scope', [1700 220 1730 250]);

% ---------------- liaisons ----------------------------------------------------
ln(mdl, 'Source phi/1','Ecart delta/1');
ln(mdl, 'Ecart delta/1','Mux optique/1'); ln(mdl, 'Intensite I/1','Mux optique/2'); ln(mdl, 'Horloge/1','Mux optique/3');
ln(mdl, 'Mux optique/1','LDR gauche/1'); ln(mdl, 'Mux optique/1','LDR droite/1');
for k = 1:2
    c = chan{k,1}; src = {'LDR gauche','LDR droite'}; src = src{k};
    ln(mdl, [src '/1'], ['Somme bruit ' c '/1']); ln(mdl, ['Bruit ' c '/1'], ['Somme bruit ' c '/2']);
    ln(mdl, ['Somme bruit ' c '/1'], ['ZOH ' c '/1']); ln(mdl, ['ZOH ' c '/1'], ['Echelle ' c '/1']);
    ln(mdl, ['Echelle ' c '/1'], ['Sat CAN ' c '/1']); ln(mdl, ['Sat CAN ' c '/1'], ['Quantif ' c '/1']);
    ln(mdl, ['Quantif ' c '/1'], ['Pleine echelle ' c '/1']);
    ln(mdl, ['Pleine echelle ' c '/1'], ['Mux Lg Ld/' num2str(k)]);
end
ln(mdl, 'Mux Lg Ld/1','Normalisation e_L/1');
ln(mdl, 'Normalisation e_L/1','Filtre tau_f/1'); ln(mdl, 'Normalisation e_L/1','e_out/1');
ln(mdl, 'Filtre tau_f/1','Zone morte/1'); ln(mdl, 'Zone morte/1','Gain Kp/1'); ln(mdl, 'Gain Kp/1','Memoire de consigne (integrateur)/1');
ln(mdl, 'Memoire de consigne (integrateur)/1','Moins th0/1'); ln(mdl, 'Cste th0/1','Moins th0/2');
ln(mdl, 'Memoire de consigne (integrateur)/1','thetac_out/1');
ln(mdl, 'Moins th0/1','Servo 1er ordre/1'); ln(mdl, 'Servo 1er ordre/1','Plus th0/1');
ln(mdl, 'Cste th0/1', 'Plus th0/2');
ln(mdl, 'Plus th0/1','Limiteur de vitesse/1'); ln(mdl, 'Limiteur de vitesse/1','Butees mecaniques/1');
ln(mdl, 'Butees mecaniques/1','theta_out/1'); ln(mdl, 'Butees mecaniques/1','Scope theta/1');
ln(mdl, 'Butees mecaniques/1','Ecart delta/2'); ln(mdl, 'Source phi/1','phi_out/1');

save_system(mdl, fullfile(fileparts(mfilename('fullpath')), [mdl '.slx']));
disp('Modele suiveur_solaire.slx cree.');
end

function b = blk(mdl, name, type, pos, varargin)
    b = [mdl '/' name];
    add_block(type, b, 'Position', pos, varargin{:});
end

function ln(mdl, a, b)
    add_line(mdl, a, b, 'autorouting', 'on');
end
