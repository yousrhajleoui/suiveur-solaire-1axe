# Dépôt GitHub, GitHub Projects et tag final (à faire depuis VOTRE compte)

Le dépôt local est déjà initialisé (commit « Version finale étapes 1-7 », tag `v1.0-final`) si vous avez reçu le zip avec le dossier `.git`.
Sinon, depuis la racine du dossier :
```bash
git init -b main && git add -A && git commit -m "Version finale etapes 1-7" && git tag -a v1.0-final -m "Remise finale"
```
1. Créer sur github.com un dépôt **privé** `suiveur-solaire-1axe` (sans README), inviter Ferdaws Masmoudi.
2. `git remote add origin https://github.com/<votre-compte>/suiveur-solaire-1axe.git && git push -u origin main --tags`
3. Onglet *Projects* → New project (Board) → importer les lignes de `taches_github_projects.csv` (colonnes : titre, description, phase, statut, échéance), les deux étudiantes se répartissant les tâches.
4. Release : Releases → Draft → choisir le tag `v1.0-final`.
