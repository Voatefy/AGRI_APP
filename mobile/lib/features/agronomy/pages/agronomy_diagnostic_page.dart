import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

import '../../parcels/models/parcelle.dart';
import '../services/agronomy_api_service.dart';
import '../services/agronomy_analysis_store.dart';

class AgronomyDiagnosticPage extends StatefulWidget {
  final Parcelle parcelle;

  const AgronomyDiagnosticPage({super.key, required this.parcelle});

  @override
  State<AgronomyDiagnosticPage> createState() => _AgronomyDiagnosticPageState();
}

class _AgronomyDiagnosticPageState extends State<AgronomyDiagnosticPage> {
  final _api = AgronomyApiService();
  final _store = AgronomicAnalysisStore();
  bool _busy = false;
  bool _targeted = false;
  String? _cropId;
  String? _drainageClass;

  static const _drainageOptions = <String, String>{
    'well_drained': 'Bien drainé',
    'moderately_well_drained': 'Modérément bien drainé',
    'imperfectly_drained': 'Imparfaitement drainé',
    'poorly_drained': 'Mal drainé',
    'excessively_drained': 'Excessivement drainé',
  };
  String? _error;
  List<Map<String, dynamic>> _crops = [];
  List<AgronomicAnalysisSummary> _history = [];

  @override
  void initState() {
    super.initState();
    _loadHistory();
  }

  @override
  void dispose() {
    _api.close();
    super.dispose();
  }

  Future<void> _loadHistory() async {
    try {
      final rows = await _store.listForParcelle(widget.parcelle.id);
      if (mounted) setState(() => _history = rows);
    } catch (_) {
      if (mounted)
        setState(() => _error = 'Impossible de lire les analyses locales.');
    }
  }

  Future<void> _loadCrops() async {
    if (_crops.isNotEmpty) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final response = await http
          .get(Uri.parse('${AgronomyApiService.baseUrl}/api/v1/agronomy/crops'))
          .timeout(const Duration(seconds: 20));
      if (response.statusCode != 200)
        throw Exception('Catalogue indisponible.');
      final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map;
      final crops = (data['crops'] as List)
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
      crops.sort((a, b) => '${a['name']}'.compareTo('${b['name']}'));
      if (mounted) setState(() => _crops = crops);
    } catch (_) {
      if (mounted)
        setState(
          () => _error = 'Impossible de charger le catalogue. Vérifiez la connexion au serveur.',
        );
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _run() async {
    if (_busy || (_targeted && _cropId == null)) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final farmerObservations = _drainageClass == null
          ? null
          : <String, Map<String, dynamic>>{
              'soil': {'soil_drainage_class': _drainageClass},
            };

      final request = <String, dynamic>{
        'latitude': widget.parcelle.latitude,
        'longitude': widget.parcelle.longitude,
        if (_targeted) 'crop_id': _cropId,
        if (farmerObservations != null)
          'farmer_observations': farmerObservations,
      };
      final result = await _api.getRecommendations(
        latitude: widget.parcelle.latitude,
        longitude: widget.parcelle.longitude,
        cropId: _targeted ? _cropId : null,
        farmerObservations: farmerObservations,
      );
      final saved = await _store.save(
        parcelleId: widget.parcelle.id,
        request: request,
        response: result,
      );
      await _loadHistory();
      if (!mounted) return;
      await _open(saved);
    } on AgronomyApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } catch (_) {
      if (mounted)
        setState(
          () => _error = 'Le diagnostic ou son enregistrement a échoué.',
        );
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  String _date(DateTime date) {
    final d = date.toLocal();
    return '${d.day.toString().padLeft(2, '0')}/${d.month.toString().padLeft(2, '0')}/${d.year}';
  }

  Future<void> _openHistory(AgronomicAnalysisSummary item) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final saved = await _store.getById(
        id: item.id,
        parcelleId: widget.parcelle.id,
      );
      if (!mounted) return;
      if (saved == null) {
        setState(() => _error = 'Cette analyse est introuvable.');
        return;
      }
      await _open(saved);
    } catch (_) {
      if (mounted) {
        setState(() => _error = 'Impossible d’ouvrir cette analyse locale.');
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _open(SavedAgronomicAnalysis saved) async {
    await Navigator.of(
      context,
    ).push(MaterialPageRoute<void>(builder: (_) => _ResultPage(saved: saved)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Diagnostic agronomique')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            widget.parcelle.nom,
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 8),
          const Text(
            'Évaluez les cultures selon les données disponibles pour cette parcelle.',
          ),
          const SizedBox(height: 20),
          RadioListTile<bool>(
            title: const Text('Analyse générale'),
            subtitle: const Text('Comparer les cultures du catalogue'),
            value: false,
            groupValue: _targeted,
            onChanged: _busy
                ? null
                : (v) => setState(() => _targeted = v ?? false),
          ),
          RadioListTile<bool>(
            title: const Text('Analyse ciblée'),
            subtitle: const Text('Évaluer une culture choisie'),
            value: true,
            groupValue: _targeted,
            onChanged: _busy
                ? null
                : (v) {
                    setState(() => _targeted = v ?? false);
                    if (_targeted) _loadCrops();
                  },
          ),
          if (_targeted && _crops.isNotEmpty)
            DropdownButtonFormField<String>(
              isExpanded: true,
              initialValue: _cropId,
              decoration: const InputDecoration(labelText: 'Culture'),
              items: [
                for (final crop in _crops)
                  DropdownMenuItem<String>(
                    value: crop['id'] as String,
                    child: Text(
                      '${crop['name']}',
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
              ],
              onChanged: _busy ? null : (v) => setState(() => _cropId = v),
            ),
          if (_targeted && _crops.isEmpty && !_busy)
            TextButton(
              onPressed: _loadCrops,
              child: const Text('Charger le catalogue'),
            ),
          const SizedBox(height: 16),
          Card(
            child: ExpansionTile(
              leading: const Icon(Icons.water_drop_outlined),
              title: const Text('Observations de la parcelle'),
              subtitle: const Text('Facultatif'),
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Comment l’eau s’évacue-t-elle du sol '
                        'après une pluie ou un arrosage ?',
                      ),
                      const SizedBox(height: 12),
                      DropdownButtonFormField<String>(
                        isExpanded: true,
                        initialValue: _drainageClass ?? 'unknown',
                        decoration: const InputDecoration(
                          labelText: 'Drainage du sol',
                          border: OutlineInputBorder(),
                        ),
                        items: [
                          const DropdownMenuItem<String>(
                            value: 'unknown',
                            child: Text('Je ne sais pas'),
                          ),
                          for (final option in _drainageOptions.entries)
                            DropdownMenuItem<String>(
                              value: option.key,
                              child: Text(option.value),
                            ),
                        ],
                        onChanged: _busy
                            ? null
                            : (value) => setState(() {
                                _drainageClass = value == 'unknown'
                                    ? null
                                    : value;
                              }),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Cette observation complète les données du sol '
                        'utilisées pour le diagnostic.',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: _busy || (_targeted && _cropId == null) ? null : _run,
            icon: const Icon(Icons.eco_outlined),
            label: const Text('Lancer le diagnostic'),
          ),
          if (_busy) ...[
            const SizedBox(height: 12),
            const LinearProgressIndicator(),
          ],
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          ],
          const SizedBox(height: 24),
          Text(
            'Analyses enregistrées',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 8),
          if (_history.isEmpty)
            const Text('Aucune analyse enregistrée pour cette parcelle.'),
          for (final item in _history)
            Card(
              child: ListTile(
                leading: const Icon(Icons.history),
                title: Text(
                  item.cropId == null ? 'Analyse générale' : 'Analyse ciblée',
                ),
                subtitle: Text(_date(item.createdAt)),
                trailing: const Icon(Icons.chevron_right),
                onTap: _busy ? null : () => _openHistory(item),
              ),
            ),
        ],
      ),
    );
  }
}

class _ResultPage extends StatelessWidget {
  final SavedAgronomicAnalysis saved;

  const _ResultPage({required this.saved});

  String _status(dynamic value) {
    switch (value?.toString()) {
      case 'recommended':
        return 'Recommandée';
      case 'provisional':
        return 'Proposition provisoire';
      case 'unsuitable':
        return 'Inadaptée';
      case 'provisional_unsuitable':
        return 'Défavorable (provisoire)';
      case 'insufficient_data':
        return 'Données insuffisantes';
      case 'not_recommendable':
        return 'Non recommandable';
      default:
        return 'Statut non renseigné';
    }
  }

  String _categoryLabel(dynamic value) {
    switch (value?.toString().toLowerCase()) {
      case 'soil':
        return 'Sol';
      case 'water':
        return 'Eau';
      case 'climate':
        return 'Climat';
      case 'terrain':
        return 'Terrain';
      default:
        return value?.toString() ?? 'Catégorie non renseignée';
    }
  }

  String _variableLabel(dynamic value) {
    final variable = value?.toString() ?? '';

    const labels = {
      'soil_ph': 'pH du sol',
      'effective_soil_depth': 'Profondeur utile du sol',
      'electrical_conductivity_saturation_extract':
          'Conductivité électrique du sol',
      'texture_class': 'Texture du sol',
      'soil_drainage_class': 'Classe de drainage du sol',
      'seasonal_water_availability': 'Disponibilité saisonnière en eau',
      'dry_spell_exposure': 'Exposition aux périodes sèches',
      'flooding_risk': 'Risque d’inondation',
      'mean_temperature': 'Température moyenne',
      'annual_rainfall': 'Précipitations annuelles',
      'organic_carbon': 'Carbone organique',
      'total_nitrogen': 'Azote total',
      'extractable_phosphorus': 'Phosphore assimilable',
      'extractable_potassium': 'Potassium assimilable',
      'extractable_aluminium': 'Aluminium extractible',
      'effective_cation_exchange_capacity':
          'Capacité d’échange cationique effective',
      'bulk_density': 'Densité apparente du sol',
      'stone_content': 'Teneur en éléments grossiers',
      'growing_season_rainfall': 'Précipitations en période de culture',
      'altitude': 'Altitude',
      'slope_angle': 'Pente du terrain',
      'irrigation_water_availability': 'Disponibilité de l’eau d’irrigation',
    };

    if (labels.containsKey(variable)) {
      return labels[variable]!;
    }

    if (variable.isEmpty) {
      return 'Critère non renseigné';
    }

    final formatted = variable.replaceAll('_', ' ');
    return '${formatted[0].toUpperCase()}${formatted.substring(1)}';
  }

  String _classLabel(dynamic value) {
    switch (value?.toString()) {
      case 'S1':
        return 'Très favorable (S1)';
      case 'S2':
        return 'Modérément favorable (S2)';
      case 'S3':
        return 'Peu favorable (S3)';
      case 'N':
        return 'Inadaptée (N)';
      case 'UNKNOWN':
        return 'Indéterminée';
      default:
        return 'Non renseignée';
    }
  }

  String _evaluationLabel(dynamic value) {
    switch (value?.toString()) {
      case 'complete':
        return 'Évaluation complète';
      case 'partial':
        return 'Évaluation partielle';
      case 'not_evaluable':
        return 'Non évaluable';
      default:
        return 'État non renseigné';
    }
  }

  String _factorStatus(dynamic value) {
    switch (value?.toString()) {
      case 'pending_validation':
        return 'En attente de validation scientifique';
      case 'missing_observation':
      case 'missing_data':
        return 'Observation manquante';
      case 'unknown':
        return 'Résultat indéterminé';
      case 'not_applicable':
        return 'Non applicable';
      case 'classified':
        return 'Critère évalué';
      case 'insufficient_profile':
        return 'Profil agronomique incomplet';
      case 'depth_mismatch':
        return 'Profondeur de mesure incompatible';
      case 'unit_mismatch':
        return 'Unité de mesure incompatible';
      case 'unrecognized_value':
        return 'Valeur non reconnue';
      default:
        return value?.toString() ?? 'État non renseigné';
    }
  }

  String _roleLabel(dynamic value) {
    return value == 'informative'
        ? 'Critère informatif'
        : 'Critère décisionnel';
  }

  Map<String, dynamic> _map(dynamic value) {
    if (value is Map) {
      return Map<String, dynamic>.from(value);
    }
    return {};
  }

  List<Map<String, dynamic>> _maps(dynamic value) {
    if (value is! List) return [];

    return value
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  String _value(dynamic value, dynamic unit) {
    if (value == null) return 'Non renseignée';

    final formatted = value.toString();
    if (unit == null || unit.toString().isEmpty) {
      return formatted;
    }
    return '$formatted ${unit.toString()}';
  }

  Widget _sectionTitle(BuildContext context, String title) {
    return Padding(
      padding: const EdgeInsets.only(top: 18, bottom: 8),
      child: Text(
        title,
        style: Theme.of(context).textTheme.titleMedium
            ?.copyWith(fontWeight: FontWeight.bold),
      ),
    );
  }

  Widget _infoRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(child: Text(label)),
          const SizedBox(width: 12),
          Flexible(
            child: Text(
              value,
              textAlign: TextAlign.end,
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }

  
  Widget _factorCard(BuildContext context, Map<String, dynamic> factor) {
  final theme = Theme.of(context);
  final informative = factor['role'] == 'informative';

  final classification = factor['classification'] ?? factor['class'];
  final evidence = factor['evidence_status'];
  final explanation = _map(factor['explanation']);
  final metadata = _map(factor['observation_metadata']);
  final depth = _map(factor['depth_cm']);

  final statusLabel = _factorStatus(factor['status']);

  final evidenceLabel = evidence == 'to_validate'
      ? 'En attente de validation'
      : evidence == 'documented'
          ? 'Documenté (source référencée)'
          : evidence == 'not_applicable'
              ? 'Non applicable'
              : evidence?.toString();

  final showEvidence = evidenceLabel != null &&
      !(evidence == 'to_validate' &&
          statusLabel.toLowerCase().contains('validation'));

  final explanationMessage = explanation['message']?.toString().trim();
  final factorMessage = factor['message']?.toString().trim();

  final message = explanationMessage != null &&
          explanationMessage.isNotEmpty
      ? explanationMessage
      : factorMessage;

  final method = factor['measurement_method']?.toString().trim();
  final basis = factor['measurement_basis']?.toString().trim();

  final depthMin = depth['minimum'];
  final depthMax = depth['maximum'];

  final depthLabel = depthMin != null && depthMax != null
      ? '$depthMin à $depthMax cm'
      : null;

  final sourceIds = factor['source_ids'] is List
      ? (factor['source_ids'] as List)
          .map((item) => item.toString())
          .where((item) => item.isNotEmpty)
          .toList()
      : <String>[];

  final metadataEntries = metadata.entries
      .where((entry) => entry.value != null)
      .toList();

  final hasScientificMetadata =
      (method != null && method.isNotEmpty) ||
      (basis != null && basis.isNotEmpty) ||
      depthLabel != null ||
      sourceIds.isNotEmpty ||
      metadataEntries.isNotEmpty;

  return Card(
    margin: const EdgeInsets.only(bottom: 8),
    child: Padding(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            _variableLabel(factor['variable']),
            style: const TextStyle(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 6),

          _infoRow('Type', _roleLabel(factor['role'])),
          _infoRow(
            'Observation',
            _value(factor['value'], factor['unit']),
          ),
          _infoRow('État', statusLabel),

          if (showEvidence)
            _infoRow('Validation scientifique', evidenceLabel),

          if (!informative && classification != null)
            _infoRow('Classification', _classLabel(classification)),

          if (message != null && message.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(message, style: theme.textTheme.bodyMedium),
          ],

          if (informative)
            const Padding(
              padding: EdgeInsets.only(top: 8),
              child: Text(
                'Ce critère informe le diagnostic, mais ne détermine '
                'pas directement la classification.',
                style: TextStyle(fontSize: 12),
              ),
            ),

          if (hasScientificMetadata) ...[
            const Divider(height: 20),
            const Text(
              'Métadonnées scientifiques',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),

            if (method != null && method.isNotEmpty)
              _infoRow('Méthode de mesure', method),

            if (basis != null && basis.isNotEmpty)
              _infoRow('Base de mesure', basis),

            if (depthLabel != null)
              _infoRow('Profondeur', depthLabel),

            if (sourceIds.isNotEmpty)
              _infoRow('Références', sourceIds.join(', ')),

            for (final entry in metadataEntries)
              _infoRow(
                entry.key,
                entry.value is Map || entry.value is List
                    ? entry.value.toString()
                    : entry.value.toString(),
              ),
          ],
        ],
      ),
    ),
  );
}


  Widget _categoryCard(BuildContext context, Map<String, dynamic> category) {
    final factors = _maps(category['factors']);

    final ratio = category['coverage_ratio'];
    final percentage = ratio is num
        ? (ratio * 100).clamp(0, 100).toStringAsFixed(0)
        : '0';

    return Card(
      child: ExpansionTile(
        title: Text(
          _categoryLabel(category['category']),
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Text(
          '${_classLabel(category['classification'] ?? category['class'])}'
          ' · $percentage % de couverture',
        ),
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _infoRow(
                  'État',
                  _evaluationLabel(category['evaluation_status']),
                ),
                _infoRow(
                  'Critères décisionnels',
                  '${category['decision_criteria'] ?? 0}',
                ),
                _infoRow(
                  'Critères informatifs',
                  '${category['informative_criteria'] ?? 0}',
                ),
                _infoRow(
                  'Critères classés',
                  '${category['classified_criteria'] ?? 0}',
                ),
                _infoRow(
                  'Critères inconnus',
                  '${category['unknown_criteria'] ?? 0}',
                ),
                _infoRow(
                  'Non applicables',
                  '${category['not_applicable_criteria'] ?? 0}',
                ),
                if (category['explanation'] is Map) ...[
                  const SizedBox(height: 8),
                  Text('${_map(category['explanation'])['message'] ?? ''}'),
                ],
                if (factors.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'Détail des critères',
                    style: TextStyle(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 8),
                  for (final factor in factors) _factorCard(context, factor),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _systemCard(BuildContext context, Map<String, dynamic> system) {
    final coverage = _map(system['coverage']);
    final categories = _maps(system['categories']);
    final limitingFactors = _maps(system['limiting_factors']);

    final explanation = system['recommendation_explanation'] is Map
        ? _map(system['recommendation_explanation'])
        : _map(system['explanation']);

    final ratio = coverage['coverage_ratio'];
    final percentage = ratio is num
        ? (ratio * 100).clamp(0, 100).toStringAsFixed(0)
        : '0';

    final status = system['recommendation_status'];
    final suitability = system['suitability_class'];

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ExpansionTile(
        initiallyExpanded: false,
        title: Text(
          '${system['production_system_name'] ?? system['production_system_id'] ?? 'Système de production'}',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Text('${_status(status)} · ${_classLabel(suitability)}'),
        ),
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _infoRow(
                  'État de l’évaluation',
                  _evaluationLabel(system['evaluation_status']),
                ),
                _infoRow(
                  'Classe observée',
                  _classLabel(system['observed_class']),
                ),
                _infoRow('Couverture décisionnelle', '$percentage %'),
                _infoRow(
                  'Critères décisionnels',
                  '${coverage['total_criteria'] ?? 0}',
                ),
                _infoRow(
                  'Critères classés',
                  '${coverage['classified_criteria'] ?? 0}',
                ),
                _infoRow(
                  'Critères inconnus',
                  '${coverage['unknown_criteria'] ?? 0}',
                ),
                _infoRow(
                  'Critères informatifs',
                  '${coverage['informative_criteria'] ?? 0}',
                ),
                if (system['is_provisional'] == true)
                  const Padding(
                    padding: EdgeInsets.only(top: 10),
                    child: Text(
                      'Cette évaluation est provisoire. '
                      'Elle ne constitue pas une recommandation définitive.',
                      style: TextStyle(fontWeight: FontWeight.w600),
                    ),
                  ),
                if (explanation['message'] != null &&
                    explanation['message'].toString().isNotEmpty) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'Explication du résultat',
                    style: TextStyle(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 6),
                  Text('${explanation['message']}'),
                ],
                if (limitingFactors.isNotEmpty) ...[
                  const SizedBox(height: 16),
                  const Text(
                    'Facteurs limitants ou à examiner',
                    style: TextStyle(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 8),
                  for (final factor in limitingFactors)
                    _factorCard(context, factor),
                ],
                if (categories.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'Évaluation par catégorie',
                    style: TextStyle(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 8),
                  for (final category in categories)
                    _categoryCard(context, category),
                ],
                if (system['warnings'] is List &&
                    (system['warnings'] as List).isNotEmpty) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'Avertissements',
                    style: TextStyle(fontWeight: FontWeight.bold),
                  ),
                  for (final warning in system['warnings'] as List)
                    Padding(
                      padding: const EdgeInsets.only(top: 6),
                      child: Text('• $warning'),
                    ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }

  List<Map<String, dynamic>> _allSystems(Map<String, dynamic> response) {
    // La liste recommendations contient les statuts calculés
    // et les explications associés à chaque système.
    final recommendations = _maps(response['recommendations']);

    if (recommendations.isNotEmpty) {
      return recommendations;
    }

    // Solution de repli si aucune recommandation n'est disponible.
    final cropEvaluations = _maps(response['crop_evaluations']);
    final systems = <Map<String, dynamic>>[];

    for (final crop in cropEvaluations) {
      for (final system in _maps(crop['systems'])) {
        systems.add({
          ...system,
          'crop_name': system['crop_name'] ?? crop['crop_name'],
        });
      }
    }

    return systems;
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final response = saved.response;

    final summary = _map(response['summary']);
    final systems = _allSystems(response);
    final warnings = response['warnings'] is List
        ? response['warnings'] as List
        : [];

    final grouped = <String, List<Map<String, dynamic>>>{};

    for (final system in systems) {
      final name = '${system['crop_name'] ?? system['crop_id'] ?? 'Culture'}';
      grouped.putIfAbsent(name, () => []).add(system);
    }

    final summaryExplanation = _map(summary['explanation']);

    return Scaffold(
      appBar: AppBar(title: const Text('Résultats du diagnostic')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            saved.analysisType == 'targeted'
                ? 'Analyse ciblée'
                : 'Analyse générale',
            style: theme.textTheme.headlineSmall,
          ),
          const SizedBox(height: 8),
          const Text(
            'Les résultats sont établis à partir des observations '
            'disponibles et des profils agronomiques du catalogue. '
            'Certains critères restent en attente de validation.',
          ),
          if (summary.isNotEmpty) ...[
            _sectionTitle(context, 'Synthèse de l’analyse'),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _infoRow(
                      'Systèmes évalués',
                      '${summary['total_systems_evaluated'] ?? 0}',
                    ),
                    _infoRow(
                      'Recommandations classées',
                      '${summary['total_ranked_recommendations'] ?? 0}',
                    ),
                    _infoRow(
                      'Propositions provisoires',
                      '${summary['total_provisional_proposals'] ?? 0}',
                    ),
                    _infoRow(
                      'Systèmes défavorables',
                      '${summary['unsuitable_systems'] ?? 0}',
                    ),
                    _infoRow(
                      'Défavorables provisoires',
                      '${summary['provisional_unsuitable_systems'] ?? 0}',
                    ),
                    _infoRow(
                      'Données insuffisantes',
                      '${summary['insufficient_data_systems'] ?? 0}',
                    ),
                    _infoRow(
                      'Systèmes exclus',
                      '${summary['excluded_from_recommendations'] ?? 0}',
                    ),
                    if (summaryExplanation['message'] != null) ...[
                      const Divider(height: 24),
                      Text('${summaryExplanation['message']}'),
                    ],
                  ],
                ),
              ),
            ),
          ],
          if (warnings.isNotEmpty) ...[
            _sectionTitle(context, 'Avertissements du diagnostic'),
            Card(
              child: ExpansionTile(
                title: Text('${warnings.length} avertissement(s)'),
                children: [
                  for (final warning in warnings)
                    ListTile(
                      leading: const Icon(Icons.info_outline),
                      title: Text('$warning'),
                    ),
                ],
              ),
            ),
          ],
          _sectionTitle(context, 'Résultats par culture'),
          if (grouped.isEmpty)
            const Card(
              child: Padding(
                padding: EdgeInsets.all(16),
                child: Text(
                  'Aucun système de production disponible dans la réponse. '
                  'Cela ne signifie pas nécessairement que la culture '
                  'est inadaptée.',
                ),
              ),
            ),
          for (final entry in grouped.entries)
            Card(
              child: ExpansionTile(
                title: Text(
                  entry.key,
                  style: const TextStyle(fontWeight: FontWeight.bold),
                ),
                subtitle: Text(
                  '${entry.value.length} système(s) de production évalué(s)',
                ),
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
                    child: Column(
                      children: [
                        for (final system in entry.value)
                          _systemCard(context, system),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          const SizedBox(height: 20),
          Text('Informations importantes', style: theme.textTheme.titleMedium),
          const SizedBox(height: 8),
          const Text(
            'Une évaluation indéterminée ou provisoire ne signifie pas '
            'que la culture est inadaptée. Elle indique que les '
            'informations disponibles ne permettent pas encore '
            'de conclure de manière suffisamment fiable.',
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}
