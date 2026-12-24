import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:agri_app/app.dart';
import 'package:agri_app/features/diagnosis/diagnosis_page.dart';
import 'package:agri_app/features/diagnosis/technical_property_labels.dart';

Map<String, dynamic> _diagnosticResult() => {
  'summary': {
    'total_systems_evaluated': 20,
    'total_ranked_recommendations': 3,
    'total_provisional_proposals': 2,
    'unsuitable_systems': 4,
    'insufficient_data_systems': 5,
    'excluded_from_recommendations': 1,
  },
  'warnings': ['Les normales climatiques sont estimées.'],
  'recommendations': [
    {
      'production_system_name': 'Riz pluvial de bas-fond',
      'suitability_class': 'UNKNOWN',
      'recommendation_status': 'insufficient_data',
      'evaluation_status': 'partial',
      'recommendation_explanation': {
        'message': 'Explication fournie par le backend.',
      },
      'limiting_factors': [
        {
          'variable': 'annual_rainfall',
          'status': 'missing_data',
          'class': 'UNKNOWN',
        },
      ],
      'categories': [
        {
          'category': 'soil',
          'evaluation_status': 'partial',
          'factors': [
            {
              'variable': 'effective_soil_depth',
              'value': 60,
              'unit': 'cm',
              'class': 'S2',
              'status': 'classified',
            },
            {
              'variable': 'annual_rainfall',
              'value': null,
              'class': 'UNKNOWN',
              'status': 'missing_data',
            },
            {
              'variable': 'growing_season_rainfall',
              'value': 480.5,
              'unit': 'mm',
              'class': 'UNKNOWN',
              'status': 'pending_validation',
            },
          ],
        },
      ],
    },
  ],
};

void main() {
  test('traduit les identifiants agronomiques connus', () {
    expect(
      technicalPropertyLabel('effective_soil_depth'),
      'Profondeur utile du sol',
    );
    expect(
      technicalPropertyLabel('annual_rainfall'),
      'Précipitations annuelles',
    );
    expect(
      technicalPropertyLabel('soil_drainage_class'),
      'Classe de drainage du sol',
    );
    expect(
      technicalPropertyLabel('seasonal_water_availability'),
      'Disponibilité saisonnière de l’eau',
    );
    expect(
      technicalPropertyLabel('growing_season_rainfall'),
      'Précipitations de la saison culturale',
    );
  });

  testWidgets('les avertissements sont consultables à la demande', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: AgronomicWarningsSection(
            warnings: [
              'Les données iSDAsoil de surface 0 cm ne sont pas disponibles.',
              'Les normales climatiques sont estimées.',
            ],
          ),
        ),
      ),
    );

    expect(find.text('Avertissements et limites'), findsOneWidget);
    expect(find.textContaining('surface 0 cm'), findsNothing);
    expect(find.textContaining('estimées'), findsNothing);

    await tester.tap(find.text('Avertissements et limites'));
    await tester.pumpAndSettle();
    expect(find.textContaining('surface 0 cm'), findsOneWidget);
    expect(find.textContaining('estimées'), findsOneWidget);

    await tester.tap(find.text('Avertissements et limites'));
    await tester.pumpAndSettle();
    expect(find.textContaining('surface 0 cm'), findsNothing);
    expect(find.textContaining('estimées'), findsNothing);
  });

  testWidgets('n’affiche pas de section d’avertissements vide', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(body: AgronomicWarningsSection(warnings: [])),
      ),
    );

    expect(find.text('Avertissements et limites'), findsNothing);
  });

  testWidgets('affiche les six compteurs du résumé global', (tester) async {
    final result = _diagnosticResult();
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: AgronomicAnalysisResults(result: result),
          ),
        ),
      ),
    );

    expect(find.text('20 Systèmes évalués'), findsOneWidget);
    expect(find.text('3 Recommandations'), findsOneWidget);
    expect(find.text('2 Propositions provisoires'), findsOneWidget);
    expect(find.text('4 Systèmes défavorables'), findsOneWidget);
    expect(find.text('5 Systèmes avec données insuffisantes'), findsOneWidget);
    expect(find.text('1 Système exclu'), findsOneWidget);
    expect(find.text('Données insuffisantes'), findsOneWidget);
    expect(find.text('Classe : Indéterminée'), findsOneWidget);

    // Les facteurs et les informations de qualité sont volontairement
    // masqués dans la carte compacte et restent accessibles dans les détails.
    expect(find.text('Facteurs limitants'), findsNothing);
    expect(find.text('Informations manquantes ou non validées'), findsNothing);
  });

  testWidgets('les détails révèlent les critères et préservent leurs statuts', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: AgronomicAnalysisResults(result: _diagnosticResult()),
          ),
        ),
      ),
    );

    expect(find.text('Critères évalués'), findsNothing);
    await tester.tap(find.text('Voir les détails agronomiques'));
    await tester.pumpAndSettle();

    expect(find.text('Profondeur utile du sol'), findsOneWidget);
    expect(find.text('Précipitations annuelles'), findsWidgets);
    expect(find.text('Précipitations de la saison culturale'), findsWidgets);
    expect(find.text('Valeur : 60 cm'), findsOneWidget);
    expect(find.text('Valeur : 480.5 mm'), findsWidgets);
    expect(find.text('Statut technique : Évalué'), findsOneWidget);
    expect(find.text('Statut technique : Donnée manquante'), findsWidgets);
    expect(
      find.text('Statut technique : En attente de validation'),
      findsWidgets,
    );
    expect(find.text('Classe : UNKNOWN'), findsWidgets);
    expect(find.text('Statut d’évaluation : partial'), findsOneWidget);

    await tester.tap(find.text('Voir les détails agronomiques'));
    await tester.pumpAndSettle();
    expect(find.text('Critères évalués'), findsNothing);
    expect(find.text('Statut technique : pending_validation'), findsNothing);
  });

  testWidgets('identifie une analyse enregistrée en erreur', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SavedAnalysisTile(
            saved: {'status': 'error', 'created_at': '2026-12-23T10:00:00.000'},
            onTap: () {},
          ),
        ),
      ),
    );

    expect(find.text('Analyse en erreur'), findsOneWidget);
    expect(find.textContaining('Relancer l’analyse possible'), findsOneWidget);
  });

  testWidgets('identifie une analyse réussie enregistrée', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SavedAnalysisTile(
            saved: {
              'status': 'completed',
              'created_at': '2026-12-23T10:00:00.000',
            },
            onTap: () {},
          ),
        ),
      ),
    );

    expect(find.text('Diagnostic enregistré'), findsOneWidget);
  });

  testWidgets('VOLIKO démarre correctement', (tester) async {
    await tester.pumpWidget(const AgriApp());

    // Vérifier le nom de l'application
    final app = tester.widget<MaterialApp>(find.byType(MaterialApp));

    expect(app.title, 'VOLIKO');

    // Vérifier la présence des cinq onglets
    expect(find.text('Accueil'), findsWidgets);
    expect(find.text('Parcelles'), findsWidgets);
    expect(find.text('Diagnostic'), findsWidgets);
    expect(find.text('Fiches'), findsWidgets);
    expect(find.text('Profil'), findsWidgets);
  });
}
