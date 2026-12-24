import 'dart:convert';

import 'package:flutter/material.dart';

import '../../core/api/agronomy_api_service.dart';
import '../../core/database/app_database.dart';
import '../../core/theme/app_theme.dart';
import '../parcels/models/parcelle.dart';
import 'technical_property_labels.dart';

class AgronomicWarningsSection extends StatelessWidget {
  final List<String> warnings;

  const AgronomicWarningsSection({super.key, required this.warnings});

  @override
  Widget build(BuildContext context) {
    if (warnings.isEmpty) return const SizedBox.shrink();

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(top: 12),
      padding: const EdgeInsets.symmetric(horizontal: 8),
      decoration: BoxDecoration(
        color: const Color(0xFFFFF8E8),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFE0C983)),
      ),
      child: Material(
        color: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        clipBehavior: Clip.antiAlias,
        child: Theme(
          data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
          child: ExpansionTile(
            tilePadding: const EdgeInsets.symmetric(horizontal: 4),
            childrenPadding: const EdgeInsets.fromLTRB(8, 0, 8, 8),
            leading: const Icon(
              Icons.info_outline_rounded,
              color: Color(0xFF8A6D00),
            ),
            title: const Text(
              'Avertissements et limites',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            children: warnings
                .map(
                  (warning) => Padding(
                    padding: const EdgeInsets.only(bottom: 5),
                    child: Align(
                      alignment: Alignment.centerLeft,
                      child: Text('• $warning'),
                    ),
                  ),
                )
                .toList(),
          ),
        ),
      ),
    );
  }
}

class AgronomicAnalysisResults extends StatelessWidget {
  final Map<String, dynamic> result;

  const AgronomicAnalysisResults({super.key, required this.result});

  @override
  Widget build(BuildContext context) {
    final summary = _stringMap(result['summary']) ?? const {};
    final recommendations = _mapList(result['recommendations']);
    final rawExplanation = _stringMap(summary['explanation']);
    final explanation = rawExplanation?['message']?.toString();

    return Container(
      margin: const EdgeInsets.only(top: 18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Résultat',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: AppTheme.textPrimary,
            ),
          ),
          const SizedBox(height: 10),
          if (explanation != null && explanation.isNotEmpty)
            Text(
              explanation,
              style: const TextStyle(color: AppTheme.textSecondary),
            ),
          AgronomicAnalysisSummary(summary: summary),
          AgronomicWarningsSection(
            warnings: result['warnings'] is List
                ? (result['warnings'] as List).whereType<String>().toList()
                : const [],
          ),
          const SizedBox(height: 12),
          if (recommendations.isEmpty &&
              (summary['total_ranked_recommendations'] is num) &&
              (summary['total_ranked_recommendations'] as num) == 0)
            const _NoRecommendationNotice(),
          ...recommendations.map(AgronomicRecommendationCard.new),
        ],
      ),
    );
  }
}

class _NoRecommendationNotice extends StatelessWidget {
  const _NoRecommendationNotice();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFF1F5F9),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFCBD5E1)),
      ),
      child: const Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Aucune recommandation suffisamment fiable pour le moment',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          SizedBox(height: 5),
          Text(
            'Les données actuellement disponibles ne permettent pas de '
            'classer un système de production parmi les recommandations. '
            'Cela ne signifie pas que toutes les cultures sont inadaptées '
            'à cette parcelle : certaines évaluations peuvent manquer de données.',
          ),
        ],
      ),
    );
  }
}

class AgronomicAnalysisSummary extends StatelessWidget {
  final Map<String, dynamic> summary;

  const AgronomicAnalysisSummary({super.key, required this.summary});

  static const _countLabels = <String, (String, String)>{
    'total_systems_evaluated': ('Système évalué', 'Systèmes évalués'),
    'total_ranked_recommendations': ('Recommandation', 'Recommandations'),
    'total_provisional_proposals': (
      'Proposition provisoire',
      'Propositions provisoires',
    ),
    'unsuitable_systems': ('Système défavorable', 'Systèmes défavorables'),
    'insufficient_data_systems': (
      'Système avec données insuffisantes',
      'Systèmes avec données insuffisantes',
    ),
    'excluded_from_recommendations': ('Système exclu', 'Systèmes exclus'),
  };

  @override
  Widget build(BuildContext context) {
    final counts = _countLabels.entries
        .where((entry) => summary[entry.key] is num)
        .map(
          (entry) => Chip(
            label: Text(
              '${summary[entry.key]} '
              '${summary[entry.key] == 1 ? entry.value.$1 : entry.value.$2}',
              style: const TextStyle(fontSize: 12),
            ),
            visualDensity: VisualDensity.compact,
            padding: EdgeInsets.zero,
          ),
        )
        .toList();

    if (counts.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Wrap(spacing: 6, runSpacing: 0, children: counts),
    );
  }
}

String _recommendationStatusLabel(String status) {
  switch (status.toLowerCase()) {
    case 'recommended':
    case 'ranked':
    case 'ranked_recommendation':
      return 'Recommandé';
    case 'provisional':
    case 'provisional_proposal':
    case 'provisional_recommendation':
      return 'Proposition provisoire';
    case 'unsuitable':
    case 'unfavorable':
      return 'Défavorable';
    case 'excluded':
    case 'excluded_from_recommendations':
      return 'Exclu';
    case 'insufficient_data':
    case 'insufficient':
      return 'Données insuffisantes';
    default:
      return status.replaceAll('_', ' ');
  }
}

String _suitabilityLabel(String classification) {
  switch (classification.toUpperCase()) {
    case 'SUITABLE':
    case 'HIGHLY_SUITABLE':
      return 'Favorable';
    case 'MODERATELY_SUITABLE':
      return 'Modérément favorable';
    case 'MARGINALLY_SUITABLE':
      return 'Marginalement favorable';
    case 'NOT_SUITABLE':
    case 'UNSUITABLE':
      return 'Non favorable';
    case 'UNKNOWN':
      return 'Indéterminée';
    default:
      return classification.replaceAll('_', ' ');
  }
}

String _technicalStatusLabel(String status) {
  switch (status.toLowerCase()) {
    case 'classified':
      return 'Évalué';
    case 'pending_validation':
      return 'En attente de validation';
    case 'missing_data':
      return 'Donnée manquante';
    case 'unknown':
      return 'Inconnu';
    case 'excluded':
      return 'Exclu';
    case 'not_applicable':
      return 'Non applicable';
    default:
      return status.replaceAll('_', ' ');
  }
}

class _StatusChip extends StatelessWidget {
  final String label;

  const _StatusChip({required this.label});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(
        color: const Color(0xFFF1F5F9),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(label, style: const TextStyle(fontSize: 12)),
    );
  }
}

class AgronomicRecommendationCard extends StatelessWidget {
  final Map<String, dynamic> system;

  const AgronomicRecommendationCard(this.system, {super.key});

  @override
  Widget build(BuildContext context) {
    final status =
        system['recommendation_status']?.toString() ?? 'insufficient_data';
    final classification = system['suitability_class']?.toString() ?? 'UNKNOWN';
    final explanation = _stringMap(system['recommendation_explanation']);
    final limitingFactors = _mapList(system['limiting_factors']);
    final categories = _mapList(system['categories']);
    final criteria = categories
        .expand((category) => _mapList(category['factors']))
        .toList();
    final factorsForSummary = criteria.isEmpty ? limitingFactors : criteria;
    final missingCount = factorsForSummary
        .where((factor) => factor['status'] == 'missing_data')
        .length;
    final pendingCount = factorsForSummary
        .where((factor) => factor['status'] == 'pending_validation')
        .length;
    final unknownCount = factorsForSummary
        .where(
          (factor) =>
              factor['class'] == 'UNKNOWN' ||
              factor['classification'] == 'UNKNOWN',
        )
        .length;

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(15),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 14, 14, 0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  system['production_system_name']?.toString() ??
                      'Système de production',
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    color: AppTheme.textPrimary,
                  ),
                ),
                const SizedBox(height: 5),
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  children: [
                    _StatusChip(label: _recommendationStatusLabel(status)),
                    _StatusChip(
                      label: 'Classe : ${_suitabilityLabel(classification)}',
                    ),
                  ],
                ),
                if (explanation?['message']?.toString().isNotEmpty == true) ...[
                  const SizedBox(height: 8),
                  Text(
                    explanation!['message'].toString(),
                    style: const TextStyle(height: 1.4),
                  ),
                ],
              ],
            ),
          ),
          Theme(
            data: Theme.of(context).copyWith(
              dividerColor: Colors.transparent,
              splashColor: Colors.transparent,
            ),
            child: Material(
              color: Colors.transparent,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(15),
              ),
              clipBehavior: Clip.antiAlias,
              child: ExpansionTile(
                tilePadding: const EdgeInsets.symmetric(horizontal: 14),
                childrenPadding: const EdgeInsets.fromLTRB(14, 0, 14, 14),
                title: const Text(
                  'Voir les détails agronomiques',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
                children: [
                  _DetailLine(
                    label: 'Statut de recommandation',
                    value: _recommendationStatusLabel(status),
                  ),
                  _DetailLine(
                    label: 'Classe d’aptitude',
                    value: _suitabilityLabel(classification),
                  ),
                  if (missingCount + pendingCount + unknownCount > 0) ...[
                    const _DetailHeading('Qualité des informations'),
                    if (missingCount > 0)
                      _DetailLine(
                        label: 'Données manquantes',
                        value: '$missingCount',
                      ),
                    if (pendingCount > 0)
                      _DetailLine(
                        label: 'En attente de validation',
                        value: '$pendingCount',
                      ),
                    if (unknownCount > 0)
                      _DetailLine(
                        label: 'Classifications inconnues',
                        value: '$unknownCount',
                      ),
                  ],
                  if (system['evaluation_status'] != null)
                    _DetailLine(
                      label: 'Statut d’évaluation',
                      value: _technicalStatusLabel(
                        system['evaluation_status'].toString(),
                      ),
                    ),
                  if (categories.isNotEmpty) ...[
                    const _DetailHeading('Critères évalués'),
                    ...categories.expand((category) {
                      final categoryName =
                          category['category']?.toString() ?? 'Catégorie';
                      final factors = _mapList(category['factors']);
                      return <Widget>[
                        Padding(
                          padding: const EdgeInsets.only(top: 8, bottom: 4),
                          child: Text(
                            technicalPropertyLabel(categoryName),
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                        ),
                        if (category['evaluation_status'] != null)
                          _DetailLine(
                            label: 'Statut de catégorie',
                            value: _technicalStatusLabel(
                              category['evaluation_status'].toString(),
                            ),
                          ),
                        ...factors.map(_buildFactorDetail),
                      ];
                    }),
                  ] else if (limitingFactors.isNotEmpty) ...[
                    const _DetailHeading('Critères évalués'),
                    ...limitingFactors.map(_buildFactorDetail),
                  ],
                  if (limitingFactors.isNotEmpty) ...[
                    const _DetailHeading('Facteurs limitants'),
                    ...limitingFactors.map(_buildFactorDetail),
                  ],
                  if (criteria.isNotEmpty) ...[
                    const _DetailHeading('Critères incomplets ou inconnus'),
                    ...criteria
                        .where(
                          (factor) =>
                              factor['status'] != 'classified' ||
                              factor['class'] == 'UNKNOWN' ||
                              factor['classification'] == 'UNKNOWN',
                        )
                        .map(_buildFactorDetail),
                  ],
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFactorDetail(Map<String, dynamic> factor) {
    final variable = technicalPropertyLabel(
      factor['variable']?.toString() ?? 'Critère',
    );
    final value = factor.containsKey('value')
        ? _displayValue(factor['value'])
        : null;
    final unit = factor['unit']?.toString();
    final classValue = factor['class'] ?? factor['classification'];

    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(variable, style: const TextStyle(fontWeight: FontWeight.w500)),
          if (value != null)
            _DetailLine(
              label: 'Valeur',
              value: '$value${unit == null || unit.isEmpty ? '' : ' $unit'}',
            ),
          if (classValue != null)
            _DetailLine(label: 'Classe', value: classValue.toString()),
          if (factor['status'] != null)
            _DetailLine(
              label: 'Statut technique',
              value: _technicalStatusLabel(factor['status'].toString()),
            ),
          if (factor['evidence_status'] != null)
            _DetailLine(
              label: 'Statut des données',
              value: _technicalStatusLabel(
                factor['evidence_status'].toString(),
              ),
            ),
        ],
      ),
    );
  }
}

class _DetailHeading extends StatelessWidget {
  final String label;

  const _DetailHeading(this.label);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 12, bottom: 4),
      child: Align(
        alignment: Alignment.centerLeft,
        child: Text(label, style: const TextStyle(fontWeight: FontWeight.bold)),
      ),
    );
  }
}

class _DetailLine extends StatelessWidget {
  final String label;
  final String value;

  const _DetailLine({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Text('$label : $value');
  }
}

Map<String, dynamic>? _stringMap(dynamic value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, value) => MapEntry(key.toString(), value));
  }
  return null;
}

List<Map<String, dynamic>> _mapList(dynamic value) {
  if (value is! List) return const [];
  return value.map(_stringMap).whereType<Map<String, dynamic>>().toList();
}

String _displayValue(dynamic value) {
  if (value == null) return '—';
  if (value is Map || value is List) return jsonEncode(value);
  return value.toString();
}

class SavedAnalysisTile extends StatelessWidget {
  final Map<String, dynamic> saved;
  final VoidCallback onTap;

  const SavedAnalysisTile({
    super.key,
    required this.saved,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final createdAt = saved['created_at']?.toString() ?? '';
    final isError = saved['status'] == 'error';

    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      child: ListTile(
        leading: Icon(
          isError ? Icons.error_outline_rounded : Icons.save_rounded,
          color: isError ? Colors.red : null,
        ),
        title: Text(isError ? 'Analyse en erreur' : 'Diagnostic enregistré'),
        subtitle: Text(
          isError ? '$createdAt • Relancer l’analyse possible' : createdAt,
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: onTap,
      ),
    );
  }
}

class _CropOption {
  final String id;
  final String name;
  final List<_SystemOption> systems;

  const _CropOption(this.id, this.name, this.systems);
}

class _SystemOption {
  final String id;
  final String name;

  const _SystemOption(this.id, this.name);
}

const _cropOptions = <_CropOption>[
  _CropOption('arabica_coffee', 'Café Arabica', [
    _SystemOption('arabica_plantation', 'Caféier arabica en plantation'),
  ]),
  _CropOption('beans', 'Haricot commun', [
    _SystemOption('common_bean_rainfed', 'Haricot commun pluvial'),
  ]),
  _CropOption('cassava', 'Manioc', [
    _SystemOption('cassava_rainfed', 'Manioc pluvial'),
  ]),
  _CropOption('clove', 'Girofle', [
    _SystemOption('clove_agroforestry', 'Giroflier en agroforêt'),
  ]),
  _CropOption('cocoa', 'Cacao', [
    _SystemOption('cocoa_agroforestry', 'Cacaoyer en agroforêt sous ombrage'),
  ]),
  _CropOption('groundnut', 'Arachide', [
    _SystemOption('groundnut_rainfed', 'Arachide pluviale'),
  ]),
  _CropOption('litchi', 'Litchi', [
    _SystemOption('litchi_orchard', 'Litchi en verger'),
  ]),
  _CropOption('maize', 'Maïs', [
    _SystemOption('maize_rainfed', 'Maïs pluvial'),
  ]),
  _CropOption('onion', 'Oignon', [
    _SystemOption('onion_open_field', 'Oignon de plein champ'),
  ]),
  _CropOption('pepper', 'Poivre', [
    _SystemOption('pepper_agroforestry', 'Poivrier sur tuteurs en association'),
  ]),
  _CropOption('potato', 'Pomme de terre', [
    _SystemOption(
      'potato_open_field',
      'Pomme de terre de plein champ des Hautes Terres',
    ),
  ]),
  _CropOption('rice', 'Riz', [
    _SystemOption('rice_irrigated_lowland', 'Riz irrigué de bas-fond'),
    _SystemOption('rice_rainfed_lowland', 'Riz pluvial de bas-fond'),
    _SystemOption('rice_rainfed_upland', 'Riz pluvial de hauteur (tanety)'),
    _SystemOption('rice_tavy', 'Riz de tavy'),
  ]),
  _CropOption('robusta_coffee', 'Café Robusta', [
    _SystemOption('robusta_plantation', 'Caféier robusta en plantation'),
  ]),
  _CropOption('sugarcane', 'Canne à sucre', [
    _SystemOption('sugarcane_plantation', 'Canne à sucre en plantation'),
  ]),
  _CropOption('sweet_potato', 'Patate douce', [
    _SystemOption('sweet_potato_rainfed', 'Patate douce pluviale'),
  ]),
  _CropOption('tomato', 'Tomate', [
    _SystemOption('tomato_open_field', 'Tomate de plein champ'),
  ]),
  _CropOption('vanilla', 'Vanille', [
    _SystemOption(
      'vanilla_agroforestry',
      'Vanille en agroforêt sur tuteurs vivants',
    ),
  ]),
];

class DiagnosisPage extends StatefulWidget {
  final Parcelle? initialParcelle;

  const DiagnosisPage({super.key, this.initialParcelle});

  @override
  State<DiagnosisPage> createState() => _DiagnosisPageState();
}

class _DiagnosisPageState extends State<DiagnosisPage> {
  final AgronomyApiService _api = AgronomyApiService();
  final TextEditingController _soilPhController = TextEditingController();
  final TextEditingController _slopeController = TextEditingController();
  final TextEditingController _temperatureController = TextEditingController();
  final TextEditingController _rainfallController = TextEditingController();

  List<Parcelle> _parcelles = [];
  Parcelle? _selectedParcelle;
  String? _waterAvailability;
  String? _waterSource;
  String? _waterControl;
  String? _selectedCropId;
  String? _selectedSystemId;
  String? _soilTexture;
  String? _soilDrainage;
  Map<String, dynamic>? _result;
  List<Map<String, dynamic>> _savedAnalyses = [];
  bool _loading = true;
  bool _running = false;
  bool _collecting = false;
  int _step = 0;
  Map<String, dynamic>? _collection;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadLocalData();
  }

  @override
  void dispose() {
    _soilPhController.dispose();
    _slopeController.dispose();
    _temperatureController.dispose();
    _rainfallController.dispose();
    _api.close();
    super.dispose();
  }

  Future<void> _loadLocalData() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final parcelles = await AppDatabase.instance.getParcelles();
      final saved = await AppDatabase.instance.getAnalyses();
      if (!mounted) return;
      setState(() {
        _parcelles = parcelles;
        final previousId = _selectedParcelle?.id ?? widget.initialParcelle?.id;
        _selectedParcelle = parcelles.isEmpty
            ? null
            : parcelles.firstWhere(
                (p) => p.id == previousId,
                orElse: () => parcelles.first,
              );
        if (_selectedParcelle?.id != previousId) {
          _collection = null;
        }
        _savedAnalyses = saved;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Impossible de charger les données locales.';
      });
    }
  }

  Future<void> _collectData() async {
    final parcelle = _selectedParcelle;
    if (parcelle == null || _collecting || _running) return;
    setState(() {
      _collecting = true;
      _error = null;
      _collection = null;
      _result = null;
    });
    try {
      final data = await _api.createCollection(
        latitude: parcelle.latitude,
        longitude: parcelle.longitude,
      );
      if (!mounted) return;
      setState(() {
        _collection = data;
        _collecting = false;
      });
    } on AgronomyApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.message;
        _collecting = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = 'Impossible de collecter les données.';
        _collecting = false;
      });
    }
  }

  Map<String, dynamic> _asMap(dynamic value) {
    return value is Map
        ? Map<String, dynamic>.from(value)
        : <String, dynamic>{};
  }

  Map<String, dynamic> _observationsFor(String source, String group) {
    final data = _asMap(_collection?[source]);
    return _asMap(_asMap(data['observations'])[group]);
  }

  String _displayValue(
    Map<String, dynamic> observations,
    String key, {
    String? unit,
  }) {
    final item = _asMap(observations[key]);
    final value = item['value'];
    if (value == null) return 'Non disponible';
    final formatted = value is num
        ? value
              .toString()
              .replaceFirst(RegExp(r'\.0$'), '')
              .replaceAll('.', ',')
        : value.toString();
    final suffix = unit ?? item['unit']?.toString() ?? '';
    return suffix.isEmpty ? formatted : '$formatted $suffix';
  }

  Widget _metric(String label, String value, IconData icon) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: AppTheme.textSecondary),
          const SizedBox(height: 6),
          Text(label, style: const TextStyle(fontSize: 12)),
          const SizedBox(height: 4),
          Text(
            value,
            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 17),
          ),
        ],
      ),
    );
  }

  Widget _buildCollection() {
    final soil = _observationsFor('soil', 'soil');
    final terrain = _observationsFor('soil', 'terrain');
    final climate = _observationsFor('climate', 'climate');
    final warnings = _collection?['warnings'];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_collection == null) ...[
          const Text(
            'VOLIKO récupère les estimations du sol et du climat '
            'à partir du point GPS de la parcelle.',
          ),
          const SizedBox(height: 12),
        ],
        if (_collection != null) ...[
          const Text(
            'Résumé du sol et du climat',
            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 18),
          ),
          const SizedBox(height: 12),
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 8,
            crossAxisSpacing: 8,
            childAspectRatio: 1.35,
            children: [
              _metric(
                'pH du sol',
                _displayValue(soil, 'soil_ph', unit: ''),
                Icons.science_outlined,
              ),
              _metric(
                'Pente',
                _displayValue(terrain, 'slope_angle'),
                Icons.terrain,
              ),
              _metric(
                'Température annuelle',
                _displayValue(climate, 'mean_temperature', unit: '°C'),
                Icons.thermostat,
              ),
              _metric(
                'Pluie annuelle',
                _displayValue(climate, 'annual_rainfall', unit: 'mm/an'),
                Icons.water_drop_outlined,
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text('Texture : ${_displayValue(soil, 'texture_class', unit: '')}'),
          const SizedBox(height: 8),
          const Text(
            'Estimations au point GPS, non mesures de laboratoire. '
            'Le climat correspond à des normales pluriannuelles, '
            'pas aux prévisions de la campagne.',
            style: TextStyle(fontSize: 12, color: AppTheme.textSecondary),
          ),
          if (warnings is List && warnings.isNotEmpty)
            ExpansionTile(
              title: const Text('Sources et avertissements'),
              children: [
                for (final warning in warnings.whereType<String>())
                  Padding(
                    padding: const EdgeInsets.all(8),
                    child: Text(warning),
                  ),
              ],
            ),
          const SizedBox(height: 10),
        ],
        OutlinedButton.icon(
          onPressed: _selectedParcelle == null || _collecting || _running
              ? null
              : _collectData,
          icon: _collecting
              ? const SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Icon(Icons.cloud_download_outlined),
          label: Text(
            _collecting
                ? 'Collecte du sol et du climat...'
                : _collection == null
                ? 'Collecter les données'
                : 'Actualiser les données',
          ),
        ),
      ],
    );
  }

  Map<String, Map<String, dynamic>>? _buildObservations() {
    final observations = <String, Map<String, dynamic>>{};

    final soilPh = double.tryParse(_soilPhController.text.trim());
    if (soilPh != null) {
      observations['soil'] = {
        'soil_ph': {
          'value': soilPh,
          'unit': 'pH',
          'depth': '0-20',
          'source': 'farmer',
        },
      };
    }

    final slope = double.tryParse(_slopeController.text.trim());
    if (slope != null) {
      observations['terrain'] = {
        'slope_angle': {
          'value': slope,
          'unit': 'degrees',
          'depth': '0',
          'source': 'farmer',
        },
      };
    }

    final soil = observations['soil'];
    if (_soilTexture != null || _soilDrainage != null) {
      final soilObservations = soil == null
          ? <String, dynamic>{}
          : Map<String, dynamic>.of(soil);
      if (_soilTexture != null) {
        soilObservations['texture_class'] = {
          'value': _soilTexture,
          'source': 'farmer',
        };
      }
      if (_soilDrainage != null) {
        soilObservations['soil_drainage_class'] = {
          'value': _soilDrainage,
          'source': 'farmer',
        };
      }
      observations['soil'] = soilObservations;
    }

    final climate = <String, dynamic>{};
    final temperature = double.tryParse(_temperatureController.text.trim());
    if (temperature != null) {
      climate['mean_temperature'] = {
        'value': temperature,
        'unit': 'C',
        'temporal_basis': 'campaign',
        'source': 'farmer',
      };
    }
    final rainfall = double.tryParse(_rainfallController.text.trim());
    if (rainfall != null) {
      climate['annual_rainfall'] = {
        'value': rainfall,
        'unit': 'mm/year',
        'temporal_basis': 'annual_climatology',
        'source': 'farmer',
      };
    }
    if (climate.isNotEmpty) {
      observations['climate'] = climate;
    }

    final water = <String, dynamic>{};
    if (_waterAvailability != null) {
      water['irrigation_water_availability'] = _waterAvailability;
    }
    if (_waterSource != null) {
      water['irrigation_water_source'] = _waterSource;
    }
    if (_waterControl != null) {
      water['irrigation_water_control'] = _waterControl;
    }
    if (water.isNotEmpty) {
      observations['water'] = water;
    }

    return observations.isEmpty ? null : observations;
  }

  Future<void> _runAnalysis() async {
    final parcelle = _selectedParcelle;
    if (parcelle == null) return;

    setState(() {
      _running = true;
      _error = null;
      _result = null;
    });

    final collectionId = _collection?['collection_id'] as String?;
    if (collectionId == null) {
      setState(() {
        _running = false;
        _error = 'Collectez les données de la parcelle avant le diagnostic.';
      });
      return;
    }
    final observations = _buildObservations();
    final request = <String, dynamic>{
      'latitude': parcelle.latitude,
      'longitude': parcelle.longitude,
      'collection_id': collectionId,
      ...observations == null
          ? const <String, dynamic>{}
          : <String, dynamic>{'farmer_observations': observations},
      if (_selectedCropId != null) 'crop_id': _selectedCropId,
      if (_selectedSystemId != null) 'production_system_id': _selectedSystemId,
    };

    try {
      final result = await _api.getRecommendations(
        latitude: parcelle.latitude,
        longitude: parcelle.longitude,
        collectionId: collectionId,
        farmerObservations: observations,
        cropId: _selectedCropId,
        productionSystemId: _selectedSystemId,
      );

      await AppDatabase.instance.insertAnalysis(
        parcelleId: parcelle.id,
        request: request,
        result: result,
        status: 'completed',
      );
      final saved = await AppDatabase.instance.getAnalyses();

      if (!mounted) return;
      setState(() {
        _result = result;
        _savedAnalyses = saved;
        _running = false;
      });
    } on AgronomyApiException catch (exception) {
      await AppDatabase.instance.insertAnalysis(
        parcelleId: parcelle.id,
        request: request,
        result: {
          'error': exception.message,
          'statusCode': exception.statusCode,
        },
        status: 'error',
      );
      final saved = await AppDatabase.instance.getAnalyses();
      if (!mounted) return;
      setState(() {
        _error = exception.message;
        _savedAnalyses = saved;
        _running = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = 'Une erreur inattendue empêche le diagnostic.';
        _running = false;
      });
    }
  }

  void _openSavedAnalysis(Map<String, dynamic> saved) {
    late final dynamic decoded;
    try {
      decoded = jsonDecode(saved['result_json'] as String);
    } on FormatException {
      setState(() {
        _result = null;
        _error = 'La réponse enregistrée est illisible. Relancez l’analyse.';
      });
      return;
    } catch (_) {
      setState(() {
        _result = null;
        _error = 'La réponse enregistrée est illisible. Relancez l’analyse.';
      });
      return;
    }

    if (decoded is Map<String, dynamic>) {
      if (saved['status'] == 'error') {
        final message =
            decoded['error']?.toString() ??
            'Cette analyse a échoué lors de son enregistrement.';
        setState(() {
          _result = null;
          _error = message;
        });
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Analyse en erreur ouverte hors connexion.'),
          ),
        );
        return;
      }

      setState(() {
        _result = decoded;
        _error = null;
      });
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Analyse enregistrée ouverte hors connexion.'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: _loadLocalData,
          child: ListView(
            padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
            children: [
              const Text(
                'Diagnostic agronomique',
                style: TextStyle(
                  fontSize: 25,
                  fontWeight: FontWeight.bold,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 7),
              const Text(
                'Évalue les cultures à partir des coordonnées de la parcelle '
                'et des données complémentaires disponibles.',
                style: TextStyle(
                  fontSize: 13,
                  height: 1.5,
                  color: AppTheme.textSecondary,
                ),
              ),
              const SizedBox(height: 24),
              if (_loading)
                const Center(
                  child: Padding(
                    padding: EdgeInsets.all(30),
                    child: CircularProgressIndicator(),
                  ),
                )
              else ...[
                _buildGuidedStep(),
                if (_error != null) _buildError(),
                if (_result != null) _buildResult(),
                if (_savedAnalyses.isNotEmpty) ...[
                  const SizedBox(height: 24),
                  const Text(
                    'Analyses enregistrées',
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 10),
                  ..._savedAnalyses.take(5).map(_buildSavedCard),
                ],
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildGuidedStep() {
    final titles = [
      'Parcelle et collecte',
      'Conditions de culture',
      'Objectif du diagnostic',
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'Étape ${_step + 1} sur 3',
          style: const TextStyle(color: AppTheme.textSecondary),
        ),
        const SizedBox(height: 8),
        Row(
          children: [
            for (int i = 0; i < 3; i++)
              Expanded(
                child: Container(
                  height: 5,
                  margin: const EdgeInsets.only(right: 4),
                  decoration: BoxDecoration(
                    color: i <= _step ? Colors.green : Colors.grey.shade300,
                    borderRadius: BorderRadius.circular(8),
                  ),
                ),
              ),
          ],
        ),
        const SizedBox(height: 14),
        Text(
          titles[_step],
          style: const TextStyle(
            fontSize: 20,
            fontWeight: FontWeight.bold,
            color: AppTheme.textPrimary,
          ),
        ),
        const SizedBox(height: 14),
        if (_step == 0) ...[
          _buildParcelSelector(),
          const SizedBox(height: 14),
          if (_selectedParcelle == null)
            const Text('Ajoutez une parcelle avant de commencer.')
          else
            _buildCollection(),
        ],
        if (_step == 1) ...[
          _buildCollection(),
          const SizedBox(height: 16),
          const Text(
            'Informations connues sur le terrain',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 8),
          const Text(
            'Complétez les informations que vous connaissez. '
            'Les autres peuvent rester non renseignées.',
          ),
          const SizedBox(height: 12),
          _buildObservationSelector(
            title: 'Disponibilité de l’eau',
            value: _waterAvailability,
            values: const [
              'Disponible toute la saison',
              'Disponible une partie de la saison',
              'Indisponible',
              'Inconnue',
            ],
            onChanged: (v) => setState(() => _waterAvailability = v),
          ),
          const SizedBox(height: 10),
          _buildObservationSelector(
            title: 'Source d’irrigation',
            value: _waterSource,
            values: const [
              'Canal',
              'Barrage',
              'Rivière',
              'Source',
              'Réservoir',
              'Eau souterraine',
              'Autre',
              'Inconnue',
            ],
            onChanged: (v) => setState(() => _waterSource = v),
          ),
          const SizedBox(height: 10),
          _buildObservationSelector(
            title: 'Maîtrise de l’eau',
            value: _waterControl,
            values: const [
              'Maîtrisée',
              'Partiellement maîtrisée',
              'Non maîtrisée',
              'Inconnue',
            ],
            onChanged: (v) => setState(() => _waterControl = v),
          ),
          const SizedBox(height: 10),
          _buildObservationSelector(
            title: 'Drainage du sol',
            value: _soilDrainage,
            values: const [
              'poorly_drained',
              'imperfectly_drained',
              'moderately_well_drained',
              'well_drained',
              'excessively_drained',
              'unknown',
            ],
            onChanged: (v) => setState(() => _soilDrainage = v),
          ),
        ],
        if (_step == 2) ...[
          const Text('Choisissez une analyse générale ou une culture précise.'),
          const SizedBox(height: 12),
          _buildCropSelector(),
          if (_selectedCropId != null) ...[
            const SizedBox(height: 12),
            _buildSystemSelector(),
          ],
        ],
        const SizedBox(height: 18),
        if (_step < 2)
          ElevatedButton.icon(
            onPressed: _collection == null || _collecting || _running
                ? null
                : () => setState(() => _step++),
            icon: const Icon(Icons.arrow_forward),
            label: const Text('Continuer'),
          )
        else
          ElevatedButton.icon(
            onPressed: _running || _collecting || _collection == null
                ? null
                : _runAnalysis,
            icon: _running
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.analytics_outlined),
            label: Text(
              _running ? 'Analyse en cours...' : 'Lancer le diagnostic',
            ),
          ),
        if (_step > 0)
          TextButton(
            onPressed: _running || _collecting
                ? null
                : () => setState(() => _step--),
            child: const Text('Retour'),
          ),
      ],
    );
  }

  Widget _buildParcelSelector() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(15),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<Parcelle>(
          isExpanded: true,
          value: _selectedParcelle,
          hint: const Text('Aucune parcelle disponible'),
          items: _parcelles
              .map(
                (parcelle) => DropdownMenuItem(
                  value: parcelle,
                  child: Text(
                    '${parcelle.nom} (${parcelle.latitude.toStringAsFixed(4)}, '
                    '${parcelle.longitude.toStringAsFixed(4)})',
                  ),
                ),
              )
              .toList(),
          onChanged: _collecting || _running
              ? null
              : (value) => setState(() {
                  _selectedParcelle = value;
                  _step = 0;
                  _waterAvailability = null;
                  _waterSource = null;
                  _waterControl = null;
                  _soilDrainage = null;
                  _soilTexture = null;
                  _collection = null;
                  _result = null;
                  _error = null;
                }),
        ),
      ),
    );
  }

  Widget _buildCropSelector() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(15),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          isExpanded: true,
          value: _selectedCropId,
          hint: const Text('Analyse générale : toutes les cultures'),
          items:
              _cropOptions
                  .map(
                    (crop) => DropdownMenuItem(
                      value: crop.id,
                      child: Text(crop.name),
                    ),
                  )
                  .toList()
                ..insert(
                  0,
                  const DropdownMenuItem(
                    value: '',
                    child: Text('Analyse générale : toutes les cultures'),
                  ),
                ),
          onChanged: (value) => setState(() {
            _selectedCropId = value == null || value.isEmpty ? null : value;
            _selectedSystemId = null;
          }),
        ),
      ),
    );
  }

  Widget _buildSystemSelector() {
    final crop = _cropOptions.firstWhere((item) => item.id == _selectedCropId);

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(15),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          isExpanded: true,
          value: _selectedSystemId,
          hint: const Text('Tous les systèmes de cette culture'),
          items: crop.systems
              .map(
                (system) => DropdownMenuItem(
                  value: system.id,
                  child: Text(system.name),
                ),
              )
              .toList(),
          onChanged: (value) => setState(() {
            _selectedSystemId = value;
          }),
        ),
      ),
    );
  }

  Widget _buildNumericField({
    required TextEditingController controller,
    required String label,
    required String unit,
  }) {
    return TextField(
      controller: controller,
      keyboardType: const TextInputType.numberWithOptions(
        decimal: true,
        signed: true,
      ),
      decoration: InputDecoration(
        labelText: label,
        suffixText: unit,
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(15),
          borderSide: BorderSide.none,
        ),
      ),
    );
  }

  Widget _buildObservationSelector({
    required String title,
    required String? value,
    required List<String> values,
    required ValueChanged<String?> onChanged,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(15),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          isExpanded: true,
          value: value,
          hint: Text(title),
          items: values
              .map((item) => DropdownMenuItem(value: item, child: Text(item)))
              .toList(),
          onChanged: onChanged,
        ),
      ),
    );
  }

  Widget _buildError() {
    return Container(
      margin: const EdgeInsets.only(top: 14),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFFFECEC),
        borderRadius: BorderRadius.circular(15),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.error_outline, color: Colors.red),
          const SizedBox(width: 10),
          Expanded(
            child: Text(_error!, style: const TextStyle(color: Colors.red)),
          ),
        ],
      ),
    );
  }

  Widget _buildResult() {
    return AgronomicAnalysisResults(result: _result!);
  }

  Widget _buildSavedCard(Map<String, dynamic> saved) {
    return SavedAnalysisTile(
      saved: saved,
      onTap: () => _openSavedAnalysis(saved),
    );
  }
}
