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
    switch (value) {
      case 'recommended':
        return 'Recommandée';
      case 'provisional':
        return 'Provisoire';
      case 'unsuitable':
        return 'Inadaptée';
      case 'provisional_unsuitable':
        return 'Défavorable (provisoire)';
      case 'insufficient_data':
        return 'Données insuffisantes';
      case 'not_recommendable':
        return 'Non recommandable';
      default:
        return value?.toString() ?? 'Non renseigné';
    }
  }

  Widget _summaryRow(String label, int count) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Expanded(child: Text(label)),
          Text(
            count.toString(),
            style: const TextStyle(fontWeight: FontWeight.bold),
          ),
        ],
      ),
    );
  }

  int _summaryCount(Map<String, dynamic> summary, String key) {
    final value = summary[key];
    if (value is num) return value.toInt();
    return int.tryParse(value?.toString() ?? '') ?? 0;
  }

  List<Map<String, dynamic>> _maps(dynamic value) {
    if (value is! List) return [];
    return value
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  @override
  Widget build(BuildContext context) {
    final response = saved.response;
    final rawSummary = response['summary'];
    final summary = rawSummary is Map
        ? Map<String, dynamic>.from(rawSummary)
        : <String, dynamic>{};
    final systems = _maps(response['recommendations']);
    final grouped = <String, List<Map<String, dynamic>>>{};
    for (final s in systems) {
      final name = '${s['crop_name'] ?? s['crop_id'] ?? 'Culture'}';
      grouped.putIfAbsent(name, () => []).add(s);
    }
    final warnings = response['warnings'];
    return Scaffold(
      appBar: AppBar(title: const Text('Résultats du diagnostic')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            'Cultures évaluées',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 8),
          const Text(
            'Les résultats dépendent des données disponibles et des profils agronomiques en cours de validation.',
          ),
          if (summary.isNotEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Synthèse de l’analyse',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 12),
                    _summaryRow(
                      'Systèmes évalués',
                      _summaryCount(summary, 'total_systems_evaluated'),
                    ),
                    _summaryRow(
                      'Recommandations classées',
                      _summaryCount(summary, 'total_ranked_recommendations'),
                    ),
                    _summaryRow(
                      'Propositions positives provisoires',
                      _summaryCount(summary, 'total_provisional_proposals'),
                    ),
                    _summaryRow(
                      'Défavorables définitifs',
                      _summaryCount(summary, 'unsuitable_systems'),
                    ),
                    _summaryRow(
                      'Défavorables provisoires',
                      _summaryCount(summary, 'provisional_unsuitable_systems'),
                    ),
                    _summaryRow(
                      'Données insuffisantes',
                      _summaryCount(summary, 'insufficient_data_systems'),
                    ),
                    _summaryRow(
                      'Systèmes exclus',
                      _summaryCount(summary, 'excluded_from_recommendations'),
                    ),
                  ],
                ),
              ),
            ),
          if (warnings is List && warnings.isNotEmpty)
            ExpansionTile(
              title: const Text('Avertissements du diagnostic'),
              children: [
                for (final w in warnings)
                  Padding(padding: const EdgeInsets.all(8), child: Text('$w')),
              ],
            ),
          const SizedBox(height: 12),
          if (grouped.isEmpty)
            const Text('Aucun résultat de culture disponible.'),
          for (final entry in grouped.entries)
            Card(
              child: ExpansionTile(
                title: Text(
                  entry.key,
                  style: const TextStyle(fontWeight: FontWeight.bold),
                ),
                subtitle: Text(
                  entry.value
                      .map((s) => _status(s['recommendation_status']))
                      .toSet()
                      .join(' · '),
                ),
                children: [
                  for (final s in entry.value)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${s['production_system_name'] ?? s['production_system_id'] ?? ''}',
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                          Text(
                            '${_status(s['recommendation_status'])} — Classe : ${s['suitability_class'] ?? 'UNKNOWN'}',
                          ),
                          if (s['recommendation_explanation'] is Map)
                            Text(
                              '${(s['recommendation_explanation'] as Map)['message'] ?? ''}',
                            ),
                          if (s['explanation'] is Map)
                            Text(
                              '${(s['explanation'] as Map)['message'] ?? ''}',
                            ),
                          if (s['limiting_factors'] is List)
                            for (final factor in s['limiting_factors'] as List)
                              Text('• $factor'),
                        ],
                      ),
                    ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}
