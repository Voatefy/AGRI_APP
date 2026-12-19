VOLIKO - Correctifs intégration NASA POWER

Cette archive contient les fichiers complets corrigés. Depuis le dossier backend,
créez d'abord une sauvegarde, puis extrayez l'archive à la racine du backend :

  tar -czf sauvegarde_avant_nasa.tar.gz app/services/agronomy/recommendation_engine.py app/services/agronomy/nasa_power_service.py app/api/agronomy.py app/schemas/recommendation.py tests/test_recommendation_engine.py tests/test_agronomy_api.py tests/test_nasa_power_service.py
  unzip -o voliko_nasa_corrected.zip
  .venv/bin/python -m compileall -q app tests
  .venv/bin/pytest -q
  git diff --check

Correction incluse : FakeClimateService distingue maintenant result={} de result=None.
Une réponse climatique vide reste donc réellement vide et ne déclare pas NASA POWER
comme source utilisée.
