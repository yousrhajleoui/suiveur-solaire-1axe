function run_tests()
%RUN_TESTS  Essais E1 a E5, trois reglages, essai original sur le modele Simulink.
%   Compare chaque resultat aux valeurs de reference calculees par src/tracker.py
%   (fichier reference_python.json) et ecrit courbes (PNG) et CSV dans ../figures_simulink et ../results.
%   Usage : cd simulink ; build_model ; run_tests
root = fullfile(fileparts(fileparts(fileparts(mfilename('fullpath')))), '05_Resultats_figures_csv');
outF = fullfile(root, 'figures_simulink'); if ~exist(outF, 'dir'), mkdir(outF); end
ref = jsondecode(fileread(fullfile(fileparts(mfilename('fullpath')), 'reference_python.json')));
mdl = 'suiveur_solaire';
if ~bdIsLoaded(mdl), load_system(fullfile(fileparts(mfilename('fullpath')), [mdl '.slx'])); end
rows = {};  % nom, t5, depassement, erreur, ref_t5, ref_os, ref_err, ok

% ---- E1 : consigne nominale (3 directions, depart a 90 deg) -------------
for phi = [40 85 130]
    r = sim_case(mdl, struct('phi0', phi, 'phi1', phi, 'th0', 90), 10);
    err = mean(abs(r.phi(r.t >= 7) - r.theta(r.t >= 7)));
    rows(end+1,:) = {sprintf('E1 phi=%d', phi), NaN, 0, err, NaN, 0, ref.E1.(sprintf('phi%d', phi)), err <= 5}; %#ok<AGROW>
    plot_case(r, fullfile(outF, sprintf('E1_phi%d.png', phi)), sprintf('E1 : source a %d deg', phi));
end
% ---- E2 : deuxieme consigne (echelon de 20 deg) --------------------------
r = sim_case(mdl, struct('phi0', 60, 'phi1', 80, 'th0', 60, 't_step', 1), 10);
m = step_metrics(r, 1); rows(end+1,:) = {'E2 echelon 20', m.t5, m.os, m.err, ref.E2.t5, ref.E2.os, ref.E2.err, m.t5 <= 5};
plot_case(r, fullfile(outF, 'E2_echelon.png'), 'E2 : echelon de 20 deg');
% ---- E3 : perturbation (chute d''intensite 1 -> 0,2 a t = 4 s, echelon a 6 s) ---
r = sim_case(mdl, struct('phi0', 60, 'phi1', 80, 'th0', 60, 't_step', 6, 'I_drop', 0.2, 't_I', 4), 14);
m = step_metrics(r, 6); rows(end+1,:) = {'E3 chute I puis echelon', m.t5, m.os, m.err, ref.E3.echelon_apres_chute.t5, ref.E3.echelon_apres_chute.os, ref.E3.echelon_apres_chute.err, m.t5 <= 5};
plot_case(r, fullfile(outF, 'E3_perturbation.png'), 'E3 : chute d''intensite puis echelon');
% ---- E4 : parametres +-20 % -----------------------------------------------
names = {'tau_s', 'delta_w', 'L0'}; nom = [0.08 12 0.05];
for i = 1:3
    for f = [0.8 1.2]
        s = struct('phi0', 60, 'phi1', 80, 'th0', 60, 't_step', 1); s.(names{i}) = nom(i) * f;
        r = sim_case(mdl, s, 10); m = step_metrics(r, 1);
        key = sprintf('%s_x%.1f', names{i}, f); key = strrep(key, '.', '_');
        rows(end+1,:) = {['E4 ' key], m.t5, m.os, m.err, ref.E4.(key).t5, ref.E4.(key).os, ref.E4.(key).err, m.t5 <= 5 && m.os <= 10};
    end
end
% ---- E5 : saturation (source a 170 deg puis 110 deg) et defaut capteur -----
r = sim_case(mdl, struct('phi0', 170, 'phi1', 110, 'th0', 90, 't_step', 20), 40);
rows(end+1,:) = {'E5 saturation : max theta', max(r.theta), NaN, NaN, 160, NaN, NaN, max(r.theta) <= 160 + 1e-6};
plot_case(r, fullfile(outF, 'E5_saturation.png'), 'E5 : source hors plage (butees)');
r = sim_case(mdl, struct('phi0', 85, 'phi1', 85, 'th0', 85, 'fault_g', 1, 't_fault', 5), 30);
rows(end+1,:) = {'E5 defaut LDR gauche : theta final', r.theta(end), NaN, NaN, ref.E5_defaut(1).theta_final, NaN, NaN, abs(r.theta(end) - ref.E5_defaut(1).theta_final) < 1};
plot_case(r, fullfile(outF, 'E5_defaut_LDR.png'), 'E5 : LDR gauche coupee a 5 s');
% ---- trois reglages de K_P ---------------------------------------------------
for Kp = [1 2 4]
    r = sim_case(mdl, struct('phi0', 60, 'phi1', 80, 'th0', 60, 't_step', 1, 'Kp', Kp), 10); m = step_metrics(r, 1);
    k = ref.reglages(find([ref.reglages.Kp] == Kp, 1));
    rows(end+1,:) = {sprintf('Reglage Kp=%g', Kp), m.t5, m.os, m.err, k.t5, k.os, k.err, true}; %#ok<AGROW>
    plot_case(r, fullfile(outF, sprintf('Reglage_Kp%g.png', Kp)), sprintf('Reglage Kp = %g deg', Kp));
end
% ---- essai original : desaccord de sensibilite eta = 10 % -------------------
r = sim_case(mdl, struct('phi0', 85, 'phi1', 85, 'th0', 85, 'eta', 0.10), 25);
off = mean(r.phi(r.t > 15) - r.theta(r.t > 15));
o = ref.original(2);
rows(end+1,:) = {'Original eta=10 % : erreur statique (deg)', off, NaN, NaN, o.sim, NaN, NaN, abs(off - o.sim) < 0.15};
plot_case(r, fullfile(outF, 'Original_eta10.png'), 'Essai original : desaccord eta = 10 %');

% ---- tableau de synthese -----------------------------------------------------
T = cell2table(rows, 'VariableNames', {'essai','t5','depassement_pct','erreur_finale','ref_t5','ref_dep','ref_err','critere_ok'});
disp(T); writetable(T, fullfile(root, 'results', 'simulink_resultats.csv'));
end

% ===================== fonctions locales ==============================
function r = sim_case(mdl, s, T)
    % remet les parametres nominaux dans le workspace de base, applique les modifications, simule
    p = fullfile(fileparts(mfilename('fullpath')), 'params.m');
    evalin('base', sprintf('run(''%s'')', p));
    f = fieldnames(s);
    for i = 1:numel(f), assignin('base', f{i}, s.(f{i})); end
    evalin('base', 'alpha = Ts/(tau_f+Ts);');
    out = sim(mdl, 'StopTime', num2str(T));
    th = out.theta_ts; r.t = th.Time(:); r.theta = th.Data(:);
    r.phi = interp1(out.phi_ts.Time, squeeze(out.phi_ts.Data), r.t);
    r.thetac = interp1(out.thetac_ts.Time, squeeze(out.thetac_ts.Data), r.t);
end

function m = step_metrics(r, t_event)
    i0 = find(r.t >= t_event, 1); phi_f = r.phi(end); step = phi_f - r.phi(max(i0-1, 1));
    err = abs(r.theta(i0:end) - phi_f); tol = 0.05 * abs(step);
    out = find(err > tol);
    if isempty(out), m.t5 = 0; elseif out(end) == numel(err), m.t5 = NaN; else, m.t5 = r.t(i0 + out(end)) - t_event; end
    m.os = max(0, max((r.theta(i0:end) - phi_f) * sign(step))) / abs(step) * 100;
    msk = r.t >= r.t(end) - 3; m.err = mean(abs(r.phi(msk) - r.theta(msk)));
end

function plot_case(r, file, ttl)
    f = figure('Visible', 'off'); plot(r.t, r.phi, '--', r.t, r.thetac, ':', r.t, r.theta, 'LineWidth', 1.2); grid on;
    xlabel('temps (s)'); ylabel('angle (deg)'); title(ttl); legend('source \phi', 'consigne \theta_c', 'panneau \theta', 'Location', 'best');
    exportgraphics(f, file, 'Resolution', 200); close(f);
end
