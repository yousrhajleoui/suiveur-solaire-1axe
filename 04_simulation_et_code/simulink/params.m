%% params.m -- parametres nominaux du suiveur solaire (identiques a src/tracker.py)
% A executer avant build_model / sim. Toutes les variables vont dans le workspace de base.
tau_s   = 0.08;   % constante de temps du servo [s]
rate_max= 400;    % vitesse max de l'axe [deg/s]
th_min  = 20;     % butee basse [deg]
th_max  = 160;    % butee haute [deg]
th0     = 90;     % angle initial du panneau [deg]
delta_w = 12;     % largeur de transition de la cloison [deg]
L0      = 0.05;   % lumiere diffuse commune (normalisee)
eps_n   = 0.01;   % terme anti-division par zero (eps de l'equation)
I_nom   = 1.0;    % intensite directe nominale
L_fs    = 4.0;    % pleine echelle du CAN [unites de L]
adc_bits= 10;
Ts      = 0.05;   % periode d'echantillonnage [s]
Kp      = 2.0;    % gain P [deg par unite de e_L]
e_dz    = 0.02;   % zone morte sur e_L
tau_f   = 0.10;   % filtre passe-bas sur e_L [s]
alpha   = Ts/(tau_f+Ts);
eta     = 0.0;    % desaccord de sensibilite LDR gauche (essai original)
fault_g = 0;      % 1 : LDR gauche coupee a t_fault
fault_d = 0;      % 1 : LDR droite coupee a t_fault
t_fault = 1e9;    % instant du defaut [s]
% scenario de la source et de l'intensite
phi0 = 60; phi1 = 80; t_step = 1.0;     % echelon de la source
I_drop = 1.0; t_I = 4.0;                % I passe de I_nom a I_nom*I_drop a t_I
noise_pow = 0;                          % puissance du bruit blanc sur L (0 = sans bruit)
dt = 0.005;                             % pas fixe du solveur [s]
