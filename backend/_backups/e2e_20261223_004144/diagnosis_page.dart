import 'dart:convert';

import 'package:flutter/material.dart';

import '../../core/api/agronomy_api_service.dart';
import '../../core/database/app_database.dart';
import '../../core/theme/app_theme.dart';
import '../parcels/models/parcelle.dart';

class AgronomicWarningsSection extends StatelessWidget {
  final List<String> warnings;

  const AgronomicWarningsSection({super.key, required this.warnings});

  @override
  Widget build(BuildContext context) {
    if (warnings.isEmpty) return const SizedBox.shrink();

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(top: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xFFFFF8E8),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFE0C983)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.info_outline_rounded, color: Color(0xFF8A6D00)),
              SizedBox(width: 8),
              Text(
                'Avertissements et limites',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
            ],
          ),
          const SizedBox(height: 8),
          ...warnings.map(
            (warning) => Padding(
              padding: const EdgeInsets.only(bottom: 5),
              child: Text('• $warning'),
            ),
          ),
        ],
      ),
    );
  }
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
  const DiagnosisPage({super.key});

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
        _selectedParcelle = parcelles.isEmpty ? null : parcelles.first;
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

    final observations = _buildObservations();
    final request = <String, dynamic>{
      'latitude': parcelle.latitude,
      'longitude': parcelle.longitude,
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
    final decoded = jsonDecode(saved['result_json'] as String);
    if (decoded is Map<String, dynamic>) {
      if (saved['status'] == 'error') {
        final message = decoded['error']?.toString() ??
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
                _buildParcelSelector(),
                const SizedBox(height: 14),
                _buildCropSelector(),
                if (_selectedCropId != null) ...[
                  const SizedBox(height: 12),
                  _buildSystemSelector(),
                ],
                const SizedBox(height: 14),
                _buildNumericField(
                  controller: _soilPhController,
                  label: 'pH du sol (0-20 cm)',
                  unit: 'pH',
                ),
                const SizedBox(height: 12),
                _buildNumericField(
                  controller: _slopeController,
                  label: 'Pente du terrain',
                  unit: 'degrés',
                ),
                const SizedBox(height: 12),
                _buildObservationSelector(
                  title: 'Texture du sol',
                  value: _soilTexture,
                  values: const [
                    'Clay',
                    'Silty Clay',
                    'Silty Clay Loam',
                    'Loam',
                    'Sandy Clay',
                    'Sandy Clay Loam',
                    'Silt Loam',
                    'Silt',
                    'Sandy Loam',
                    'Sand',
                    'Loamy Sand',
                  ],
                  onChanged: (value) => setState(() {
                    _soilTexture = value;
                  }),
                ),
                const SizedBox(height: 12),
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
                  onChanged: (value) => setState(() {
                    _soilDrainage = value;
                  }),
                ),
                const SizedBox(height: 12),
                _buildNumericField(
                  controller: _temperatureController,
                  label: 'Température moyenne de campagne',
                  unit: '°C',
                ),
                const SizedBox(height: 12),
                _buildNumericField(
                  controller: _rainfallController,
                  label: 'Précipitations annuelles déclarées',
                  unit: 'mm/an',
                ),
                const SizedBox(height: 14),
                _buildObservationSelector(
                  title: 'Disponibilité de l’eau',
                  value: _waterAvailability,
                  values: const [
                    'Disponible toute la saison',
                    'Disponible une partie de la saison',
                    'Indisponible',
                    'Inconnue',
                  ],
                  onChanged: (value) => setState(() {
                    _waterAvailability = value;
                  }),
                ),
                const SizedBox(height: 12),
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
                  onChanged: (value) => setState(() {
                    _waterSource = value;
                  }),
                ),
                const SizedBox(height: 12),
                _buildObservationSelector(
                  title: 'Maîtrise de l’eau',
                  value: _waterControl,
                  values: const [
                    'Maîtrisée',
                    'Partiellement maîtrisée',
                    'Non maîtrisée',
                    'Inconnue',
                  ],
                  onChanged: (value) => setState(() {
                    _waterControl = value;
                  }),
                ),
                const SizedBox(height: 18),
                SizedBox(
                  width: double.infinity,
                  height: 54,
                  child: ElevatedButton.icon(
                    onPressed: _selectedParcelle == null || _running
                        ? null
                        : _runAnalysis,
                    icon: _running
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              color: Colors.white,
                            ),
                          )
                        : const Icon(Icons.analytics_rounded),
                    label: Text(
                      _running ? 'Analyse en cours...' : 'Lancer l’analyse',
                    ),
                  ),
                ),
                if (_selectedParcelle == null)
                  const Padding(
                    padding: EdgeInsets.only(top: 10),
                    child: Text(
                      'Ajoutez une parcelle avant de lancer une analyse.',
                      style: TextStyle(color: AppTheme.textSecondary),
                    ),
                  ),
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
          onChanged: (value) => setState(() => _selectedParcelle = value),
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
    final result = _result!;
    final summary = result['summary'] as Map<String, dynamic>? ?? {};
    final recommendations = (result['recommendations'] as List<dynamic>? ?? [])
        .whereType<Map<String, dynamic>>();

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
          Text(
            summary['explanation'] is Map
                ? (summary['explanation'] as Map)['message'] as String? ?? ''
                : '${summary['total_systems_evaluated'] ?? 0} système(s) évalué(s)',
            style: const TextStyle(color: AppTheme.textSecondary),
          ),
          _buildWarnings(result['warnings']),
          const SizedBox(height: 12),
          ...recommendations.map(_buildRecommendationCard),
        ],
      ),
    );
  }

  Widget _buildWarnings(dynamic rawWarnings) {
    final warnings = rawWarnings is List
        ? rawWarnings.whereType<String>().toList()
        : const <String>[];

    return AgronomicWarningsSection(warnings: warnings);
  }

  Widget _buildRecommendationCard(Map<String, dynamic> system) {
    final status =
        system['recommendation_status']?.toString() ?? 'insufficient_data';
    final classification = system['suitability_class']?.toString() ?? 'UNKNOWN';
    final explanation =
        system['recommendation_explanation'] as Map<String, dynamic>?;
    final limitingFactors = (system['limiting_factors'] as List<dynamic>? ?? [])
        .whereType<Map>();
    final categories = (system['categories'] as List<dynamic>? ?? [])
        .whereType<Map>();

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(15),
      ),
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
          Text(
            'Classe $classification • Statut $status',
            style: const TextStyle(color: AppTheme.textSecondary),
          ),
          if (explanation != null) ...[
            const SizedBox(height: 8),
            Text(
              explanation['message']?.toString() ?? '',
              style: const TextStyle(height: 1.4),
            ),
          ],
          if (limitingFactors.isNotEmpty) ...[
            const SizedBox(height: 8),
            const Text(
              'Facteurs limitants',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            ...limitingFactors.map(
              (factor) => Text(
                '• ${factor['variable'] ?? 'Critère'} : '
                '${factor['status'] ?? 'unknown'}',
              ),
            ),
          ],
          if (categories.isNotEmpty) ...[
            const SizedBox(height: 8),
            const Text(
              'Critères incomplets ou inconnus',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            ...categories.expand((category) {
              final factors = (category['factors'] as List<dynamic>? ?? [])
                  .whereType<Map>()
                  .where((factor) => factor['status'] != 'classified');
              return factors.map(
                (factor) => Text(
                  '• ${factor['variable'] ?? 'Critère'} : '
                  '${factor['status'] ?? 'inconnu'}',
                ),
              );
            }),
          ],
        ],
      ),
    );
  }

  Widget _buildSavedCard(Map<String, dynamic> saved) {
    return SavedAnalysisTile(
      saved: saved,
      onTap: () => _openSavedAnalysis(saved),
    );
  }
}
