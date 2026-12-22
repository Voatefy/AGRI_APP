# Intégration Flutter de l'API agronomique

## Fonctionnalités intégrées

- Sélection d'une parcelle enregistrée localement.
- Transmission des coordonnées latitude/longitude.
- Transmission facultative des observations hydriques déclarées par l'agriculteur.
- Appel HTTP vers `POST /api/v1/agronomy/recommendations`.
- Configuration de l'adresse avec `--dart-define=API_BASE_URL=...`.
- Adresse Android émulateur par défaut : `http://10.0.2.2:8000`.
- Affichage du résumé, des classes, des statuts et des explications.
- Saisie optionnelle du pH, de la pente, de la température de campagne,
  des précipitations annuelles déclarées et des observations hydriques.
- Affichage des facteurs limitants et des critères inconnus ou incomplets.
- Sauvegarde locale de la requête, du résultat et de la date dans SQLite.
- Consultation de la dernière analyse enregistrée hors connexion.

## Gestion des erreurs

- Échec de connexion.
- Délais d'attente.
- Réponses HTTP 422, 502 et 503.
- Réponse JSON invalide.
- Absence de parcelle enregistrée.

## SQLite

La base `voliko.db` utilise une table `analyses` en plus des parcelles existantes.
Elle conserve la requête envoyée, la réponse reçue, le statut, la date et l'identifiant facultatif de parcelle.

## Validation

- La suite Flutter complète passe.
- Le test SQLite ciblé conserve et relit une analyse.
- `flutter analyze` ne signale qu'un avertissement de dépréciation déjà utilisé par le projet dans les écrans basés sur `material.dart`.

## Limites

- Aucun test réel sur un appareil ou émulateur Android n'est déclaré comme effectué.
- Le diagnostic mobile affiche les résultats de l'analyse distante, mais ne calcule pas l'aptitude hors ligne.
- Les observations hydriques restent déclaratives et ne remplacent pas une mesure locale.
- Aucun appareil Android physique ou émulateur n'a été disponible pendant cette validation.
- Les tests HTTP sont simulés tant qu'aucune intégration réelle iSDAsoil/NASA POWER n'est autorisée.
- NASA POWER a été testé une fois contre son point public avec succès sur des variables climatologiques normales.
