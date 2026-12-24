
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'dart:convert';

import 'package:agri_app/core/database/app_database.dart';
import 'package:agri_app/features/parcels/models/parcelle.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
  });

  test('Enregistrer, récupérer et archiver des parcelles', () async {
    // CAS 1 : parcelle sans contour.
    final parcelleSansContour = Parcelle.nouvelle(
      nom: 'Parcelle sans contour',
      latitude: -18.8792,
      longitude: 47.5079,
      superficieHa: 1.5,
      localite: 'Antananarivo',
    );

    await AppDatabase.instance.insertParcelle(parcelleSansContour);

    final resultatSansContour =
        await AppDatabase.instance.getParcelleById(
      parcelleSansContour.id,
    );

    expect(resultatSansContour, isNotNull);
    expect(resultatSansContour!.nom, 'Parcelle sans contour');
    expect(resultatSansContour.polygonGeoJson, isNull);

    // CAS 2 : parcelle avec contour GeoJSON.
    const polygon = '''
    {
      "type": "Polygon",
      "coordinates": [
        [
          [47.5079, -18.8792],
          [47.5085, -18.8792],
          [47.5085, -18.8798],
          [47.5079, -18.8798],
          [47.5079, -18.8792]
        ]
      ]
    }
    ''';

    final parcelleAvecContour = Parcelle.nouvelle(
      nom: 'Parcelle avec contour',
      latitude: -18.8792,
      longitude: 47.5079,
      superficieHa: 1.5,
      localite: 'Antananarivo',
      polygonGeoJson: polygon,
    );

    await AppDatabase.instance.insertParcelle(parcelleAvecContour);

    final resultatAvecContour =
        await AppDatabase.instance.getParcelleById(
      parcelleAvecContour.id,
    );

    expect(resultatAvecContour, isNotNull);
    expect(resultatAvecContour!.nom, 'Parcelle avec contour');
    expect(resultatAvecContour.polygonGeoJson, polygon);

    // CAS 3 : archivage d'une parcelle.
    final nombreModifications =
        await AppDatabase.instance.archiveParcelle(
      parcelleSansContour.id,
    );

    expect(nombreModifications, 1);

    final parcellesActives =
        await AppDatabase.instance.getParcelles();

    expect(
      parcellesActives.any(
        (p) => p.id == parcelleSansContour.id,
      ),
      false,
    );

    expect(
      parcellesActives.any(
        (p) => p.id == parcelleAvecContour.id,
      ),
      true,
    );

    await AppDatabase.instance.insertAnalysis(
      parcelleId: parcelleAvecContour.id,
      request: {
        'latitude': parcelleAvecContour.latitude,
        'longitude': parcelleAvecContour.longitude,
      },
      result: {
        'summary': {'total_systems_evaluated': 1},
      },
      status: 'completed',
    );

    final analyses = await AppDatabase.instance.getAnalyses();
    expect(analyses, isNotEmpty);
    expect(analyses.first['parcelle_id'], parcelleAvecContour.id);
    expect(
      jsonDecode(analyses.first['result_json'] as String)['summary']
          ['total_systems_evaluated'],
      1,
    );

    final base = await AppDatabase.instance.database;
    await base.close();
  });
}
