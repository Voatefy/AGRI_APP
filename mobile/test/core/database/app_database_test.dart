
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'package:agri_app/core/database/app_database.dart';
import 'package:agri_app/features/parcels/models/parcelle.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
  });

  test('Enregistrer, récupérer et archiver une parcelle', () async {
    final parcelle = Parcelle.nouvelle(
      nom: 'Parcelle de test',
      latitude: -18.8792,
      longitude: 47.5079,
      superficieHa: 1.5,
      localite: 'Antananarivo',
    );

    await AppDatabase.instance.insertParcelle(parcelle);

    final resultat =
        await AppDatabase.instance.getParcelleById(parcelle.id);

    expect(resultat, isNotNull);
    expect(resultat!.nom, 'Parcelle de test');
    expect(resultat.latitude, -18.8792);
    expect(resultat.longitude, 47.5079);
    expect(resultat.superficieHa, 1.5);

    final nombreModifications =
        await AppDatabase.instance.archiveParcelle(parcelle.id);

    expect(nombreModifications, 1);

    final parcellesActives =
        await AppDatabase.instance.getParcelles();

    expect(
      parcellesActives.any((p) => p.id == parcelle.id),
      false,
    );

    final base = await AppDatabase.instance.database;
    await base.close();
  });
}
