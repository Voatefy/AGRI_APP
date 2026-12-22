# Moteur agronomique VOLIKO

## Méthode et statut du catalogue

Le moteur applique des règles déterministes de comparaison entre observations
et exigences de profils. Il n'utilise aucun modèle ML entraîné. Les classes
S1, S2, S3 et N suivent le principe du facteur limitant ; une valeur absente,
invalide ou incompatible reste inconnue et ne devient pas favorable.

Le catalogue actif contient actuellement 17 cultures et 20 systèmes de production.
Les 17 profils sont en statut `draft`. Dix-neuf systèmes sont éligibles aux
recommandations et un système est exclu par son profil. Les identifiants de
référence des critères sont résolus dans `app/data/agronomy/references.json`,
mais cette cohérence de liens ne constitue pas une validation scientifique des
seuils ni de leur applicabilité à toutes les régions de Madagascar.

Un système complet issu d'un profil non validé peut apparaître comme
proposition provisoire, jamais comme recommandation validée. Un profil ou
critère `to_validate` ne peut pas produire une classe favorable à lui seul.
Ne modifier ces statuts qu'après revue agronomique et traçabilité suffisante.

## Données actuellement disponibles

- **iSDAsoil** fournit des propriétés pédologiques modélisées, notamment la
  couche 0-20 cm, et la pente de surface. Ces estimations spatialisées ne sont
  pas des analyses de laboratoire ; une mesure absente du service ne doit pas
  être assimilée à une valeur mesurée.
- **NASA POWER** fournit ici des normales climatologiques annuelles pour
  2001-2025. Les précipitations annuelles sont calculées à partir des normales
  mensuelles PRECTOTCORR exprimées en mm/jour et pondérées par la durée moyenne
  des mois. Cette normale annuelle n'est ni une observation de campagne, ni
  une prévision, ni un cumul de saison culturale.
- Les données complémentaires de l'agriculteur peuvent renseigner notamment
  l'eau, le terrain et le climat. Elles restent identifiées séparément et ne
  remplacent pas automatiquement une observation iSDAsoil portant la même
  variable.

Le pipeline ne fournit pas encore de séries climatiques spécifiques à une
campagne ou à une période de croissance. Les critères exigeant une température
de campagne ou des précipitations de saison restent donc non évalués lorsque
seule une normale annuelle est disponible. L'eau disponible, la fiabilité de
l'irrigation, le drainage, les pratiques culturales et d'autres variables
locales peuvent aussi nécessiter des observations complémentaires.

## Contrat pour de futurs fournisseurs climatiques

ERA5-Land et CHIRPS ne sont pas encore intégrés. Tout nouvel adaptateur devra
conserver pour chaque observation sa source, variable source, unité, statut
d'estimation, méthode de calcul et période exacte. La base temporelle déclarée
doit correspondre aux données réellement agrégées :

- ne pas convertir une climatologie annuelle en donnée de campagne ;
- ne calculer un cumul de saison qu'avec des dates de saison explicites et
  justifiées pour le système évalué ;
- garder les séries, normales mensuelles, cumul annuel et cumul de saison
  distincts ;
- ne pas fusionner silencieusement deux sources ou deux périodes différentes.

L'aptitude à une campagne donnée nécessitera aussi de définir les dates
pertinentes par système de production et de valider les variables, unités,
méthodes et sources avec une expertise agronomique. Aucune intégration
temporelle ne doit être activée avant que ces hypothèses soient documentées.

## Vérifications backend

Depuis `backend/`, installer les dépendances de développement puis lancer :

```text
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

`test_database.py` est un diagnostic manuel exécutable avec
`python test_database.py`. Son code de connexion est protégé par le point
d'entrée du script et ne s'exécute pas pendant la collecte pytest.
