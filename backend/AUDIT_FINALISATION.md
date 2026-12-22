# Audit de finalisation du backend VOLIKO

## État vérifié

- 17 profils de culture actifs.
- 20 systèmes de production actifs.
- 19 systèmes éligibles aux recommandations.
- 1 système exclu des recommandations.
- Les 17 profils restent en statut `draft`.
- Aucun identifiant de culture dupliqué.
- Aucun identifiant de système dupliqué dans une même culture.

## Modifications réalisées

- Gestion HTTP de `CropCatalogError` dans l'API avec le statut 503.
- Chargement du fichier `.env` basé sur l'emplacement du module `config.py`.
- Vérification des identifiants dupliqués des systèmes de production.
- Ajout d'une configuration pytest qui limite la collecte à `backend/tests`.
- Ajout des réponses HTTP 422, 502 et 503 au contrat OpenAPI.
- Mise à jour du nombre réel de cultures et de systèmes dans la documentation.
- Ajout de tests sur les erreurs catalogue, les comptes du catalogue et les systèmes dupliqués.

## Validation

- Suite backend maintenue : 259 tests réussis.
- Suite backend maintenue après extension : 299 tests réussis.
- Suite vérifiée après ajout des routes catalogue : 329 tests réussis.
- Compilation Python : réussie.
- Tests agronomie, catalogue, moteur, iSDAsoil et NASA POWER : 122 tests réussis.
- Routes principales importées avec succès.
- OpenAPI vérifie les réponses 200, 422, 502 et 503.

## Limites restantes

- Aucun profil n'est passé à `in_review` ou `validated` sans revue scientifique.
- Les seuils et références nécessitent encore une validation agronomique malgache.
- Les données climatiques campagne et saison culturale ne sont pas fournies par NASA POWER ici.
- Les tests simulés externes restent nécessaires pour éviter toute dépendance aux services réels.
- Les sauvegardes dans `backups` ne font pas partie de la suite maintenue.

## État A, B, C, D et E

### A — Audit technique du moteur

- Partiellement terminé : observations numériques, catégorielles, unités, profondeurs et périodes sont couvertes par des tests.
- Restant : revue exhaustive des réponses iSDAsoil et NASA POWER par jeu de données réelles et validation des cas HTTP distants.

### B — Validation agronomique

- Partiellement terminé : les 17 profils et 20 systèmes sont comptés et chargés.
- 337 exigences sont comptées : 97 `documented` et 240 `to_validate`.
- Les 240 exigences `to_validate` ou sans ensembles de classement restent bloquées faute de preuves scientifiques suffisantes.
- Aucun profil n'est passé à `in_review` ou `validated`.

### C — API

- Terminé pour la stabilisation locale : coordonnées, observations, erreurs catalogue/iSDAsoil, contrat OpenAPI et sélection facultative culture/système.
- Restant : tests réseau HTTP réels et validation scientifique des seuils.

### D — Flutter

- Partiellement terminé : parcelles locales, observations hydriques/pédologiques/climatiques/topographiques disponibles, appel API, affichage des systèmes, facteurs inconnus/limitants et sauvegarde SQLite.
- Restant : test réel sur appareil Android, campagne/culture ciblée dans l'interface et couverture des autres champs métier.

### E — Bout en bout

- Partiellement terminé : scénarios synthétiques, compilation, tests backend, tests Flutter et test SQLite.
- Restant : exécution Android réelle, comparaison avec des références agronomiques validées et mesures réellement disponibles.

## Services externes

- NASA POWER : test réel public réussi avec quatre variables climatologiques sur un point malgache.
- iSDAsoil : aucun appel réel effectué afin de ne pas transmettre les identifiants depuis les fichiers locaux.
- iSDAsoil et NASA POWER : tests simulés maintenus pour les erreurs HTTP, données invalides, délais et valeurs partielles.
