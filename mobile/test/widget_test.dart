
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:agri_app/app.dart';

void main() {
  testWidgets('VOLIKO démarre correctement', (tester) async {
    await tester.pumpWidget(const AgriApp());

    // Vérifier le nom de l'application
    final app = tester.widget<MaterialApp>(
      find.byType(MaterialApp),
    );

    expect(app.title, 'VOLIKO');

    // Vérifier la présence des cinq onglets
    expect(find.text('Accueil'), findsWidgets);
    expect(find.text('Parcelles'), findsWidgets);
    expect(find.text('Diagnostic'), findsWidgets);
    expect(find.text('Fiches'), findsWidgets);
    expect(find.text('Profil'), findsWidgets);
  });
}
