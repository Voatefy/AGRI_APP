# Rapport de validation fonctionnelle

## Vérification Android

- Aucun appareil Android physique n'est connecté.
- Aucun émulateur Android n'est accessible ou démarré.
- Linux desktop et Chrome sont les seuls périphériques Flutter détectés.
- Un test Android réel n'a donc pas été effectué.

## Validation automatisée disponible

- Sérialisation Flutter des deux identifiants de sélection.
- Transmission des observations hydriques, pédologiques, climatiques et topographiques.
- Tests simulés des réponses HTTP 422, 502 et 503.
- Sauvegarde SQLite des requêtes et réponses.
- Lecture hors connexion des analyses enregistrées.
- Tests backend des modes général, culture, système, erreurs et catalogue.

## Modes métier

### Analyse générale

L'absence de `crop_id` et de `production_system_id` conserve l'analyse générale.

### Analyse ciblée

- `crop_id` seul évalue tous les systèmes de la culture.
- `crop_id` avec `production_system_id` limite l'évaluation au système demandé.
- `production_system_id` sans `crop_id` est rejeté.
- Une culture ou un système inconnu est rejeté explicitement.

## Observations

L'interface transmet seulement les données saisies :

- pH du sol à 0-20 cm.
- Pente en degrés.
- Texture USDA sélectionnée.
- Drainage déclaré.
- Température moyenne déclarée comme base de campagne.
- Précipitations annuelles déclarées comme climatologie annuelle.
- Disponibilité, source et maîtrise de l'eau.

Les champs non saisis ne sont pas inventés et ne sont pas envoyés.

## Dégradé

Les comportements suivants sont traités par les tests ou le code :

- Internet absent : exception de connexion Flutter.
- Timeout : message explicite.
- HTTP 422 : données invalides.
- HTTP 502 : indisponibilité iSDAsoil.
- HTTP 503 : catalogue ou authentification iSDAsoil indisponible.
- NASA POWER indisponible : le moteur conserve une analyse pédologique partielle.
- Réponse HTTP JSON invalide : erreur contrôlée côté Flutter.
- Analyse enregistrée : consultation locale possible sans nouvel appel.

## Statut des tests

Tous les tests décrits ci-dessus sont automatisés ou simulés, sauf l'exécution Android réelle explicitement indiquée comme non effectuée.

## Vérification réelle des services

- NASA POWER : test réel réussi sur le point `-18.8792, 47.5079`.
- Variables retournées : température moyenne, températures moyenne maximale, température moyenne minimale et précipitations annuelles.
- iSDAsoil : contrôle réel non effectué pour ne pas transmettre les identifiants configurés dans `.env` à un service tiers depuis ce poste.
- iSDAsoil : les tests MockTransport restent reproductibles et couvrent authentification, expiration/renouvellement, HTTP 401/503, JSON invalide et réponses partielles.
