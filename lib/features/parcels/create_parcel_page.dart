
import 'package:flutter/material.dart';
import 'package:geocoding/geocoding.dart';

import '../../core/theme/app_theme.dart';
import '../../core/database/app_database.dart';
import '../../core/location/location_service.dart';
import 'models/parcelle.dart';
import 'models/parcel_map_result.dart';
import 'select_location_page.dart';

class CreateParcelPage extends StatefulWidget {
  const CreateParcelPage({super.key});

  @override
  State<CreateParcelPage> createState() => _CreateParcelPageState();
}

class _CreateParcelPageState extends State<CreateParcelPage> {
  final _formKey = GlobalKey<FormState>();

  final _nomController = TextEditingController();
  final _superficieController = TextEditingController();
  final _localiteController = TextEditingController();
  final _latitudeController = TextEditingController();
  final _longitudeController = TextEditingController();

  String sourceLocalisation = 'GPS';

  double? latitude;
  double? longitude;

  String? polygonGeoJson;

  bool isGettingLocation = false;
  bool isSaving = false;

  bool get hasPolygon =>
      polygonGeoJson != null && polygonGeoJson!.isNotEmpty;

  @override
  void dispose() {
    _nomController.dispose();
    _superficieController.dispose();
    _localiteController.dispose();
    _latitudeController.dispose();
    _longitudeController.dispose();
    super.dispose();
  }

  Future<void> _getLocation() async {
    setState(() => isGettingLocation = true);

    try {
      final position = await LocationService.getCurrentPosition();

      if (!mounted) return;

      setState(() {
        latitude = position.latitude;
        longitude = position.longitude;
        sourceLocalisation = 'GPS';

        _latitudeController.text = latitude.toString();
        _longitudeController.text = longitude.toString();
      });

      await _updateLocalityFromCoordinates();

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Position GPS récupérée avec succès.'),
        ),
      );
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            e.toString().replaceFirst('Exception: ', ''),
          ),
        ),
      );
    } finally {
      if (mounted) {
        setState(() => isGettingLocation = false);
      }
    }
  }

  Future<void> _selectOnMap() async {
    final result = await Navigator.push<ParcelMapResult>(
      context,
      MaterialPageRoute(
        builder: (_) => SelectLocationPage(
          initialLatitude: latitude,
          initialLongitude: longitude,
        ),
      ),
    );

    if (!mounted || result == null) return;

    setState(() {
      latitude = result.position.latitude;
      longitude = result.position.longitude;

      sourceLocalisation = 'CARTE';

      _latitudeController.text = latitude.toString();
      _longitudeController.text = longitude.toString();

      polygonGeoJson = result.polygonGeoJson;

      if (result.superficieHa != null) {
        _superficieController.text =
            result.superficieHa!.toStringAsFixed(4);
      }
    });

    await _updateLocalityFromCoordinates();

    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          hasPolygon
              ? 'Position et contour récupérés depuis la carte.'
              : 'Position sélectionnée sur la carte.',
        ),
      ),
    );
  }

  void _updateCoordinates() {
    final lat = double.tryParse(
      _latitudeController.text.trim().replaceAll(',', '.'),
    );

    final lon = double.tryParse(
      _longitudeController.text.trim().replaceAll(',', '.'),
    );

    if (lat == null ||
        lon == null ||
        lat < -90 ||
        lat > 90 ||
        lon < -180 ||
        lon > 180) {
      setState(() {
        latitude = null;
        longitude = null;
      });
      return;
    }

    setState(() {
      latitude = lat;
      longitude = lon;
      sourceLocalisation = 'MANUELLE';
    });
  }

  Future<void> _updateLocalityFromCoordinates() async {
    if (_localiteController.text.trim().isNotEmpty ||
        latitude == null ||
        longitude == null) {
      return;
    }

    try {
      final geocoding = Geocoding();

      final placemarks =
          await geocoding.placemarkFromCoordinates(
        latitude!,
        longitude!,
      );

      if (!mounted || placemarks.isEmpty) return;

      final place = placemarks.first;

      final String? locality = <String?>[
        place.locality,
        place.subAdministrativeArea,
        place.administrativeArea,
      ].firstWhere(
        (String? value) =>
            value != null && value.trim().isNotEmpty,
        orElse: () => null,
      );

      if (locality != null &&
          _localiteController.text.trim().isEmpty) {
        _localiteController.text = locality;
      }
    } catch (_) {
      // La géolocalisation inverse reste facultative.
    }
  }

  Future<void> _saveParcelle() async {
    if (!_formKey.currentState!.validate()) return;

    _updateCoordinates();

    if (latitude == null || longitude == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Sélectionne une position valide.'),
        ),
      );
      return;
    }

    setState(() => isSaving = true);

    try {
      final superficieText =
          _superficieController.text.trim();

      final superficie = superficieText.isEmpty
          ? null
          : double.parse(
              superficieText.replaceAll(',', '.'),
            );

      if (superficie != null && superficie <= 0) {
        throw Exception(
          'La superficie doit être supérieure à zéro.',
        );
      }

      final parcelle = Parcelle.nouvelle(
        nom: _nomController.text.trim(),
        latitude: latitude!,
        longitude: longitude!,
        superficieHa: superficie,
        localite: _localiteController.text.trim().isEmpty
            ? null
            : _localiteController.text.trim(),
        polygonGeoJson: polygonGeoJson,
        sourceLocalisation: sourceLocalisation,
      );

      await AppDatabase.instance.insertParcelle(parcelle);

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Parcelle enregistrée sur cet appareil.',
          ),
        ),
      );

      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            e.toString().replaceFirst('Exception: ', ''),
          ),
        ),
      );
    } finally {
      if (mounted) {
        setState(() => isSaving = false);
      }
    }
  }

  InputDecoration _inputDecoration(
    String label,
    IconData icon,
  ) {
    return InputDecoration(
      labelText: label,
      prefixIcon: Icon(
        icon,
        color: AppTheme.primary,
      ),
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide.none,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text('Nouvelle parcelle'),
        backgroundColor: AppTheme.background,
      ),
      body: SafeArea(
        child: Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              const Text(
                'Informations de la parcelle',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Renseigne les informations de ton terrain '
                'pour commencer son suivi agricole.',
                style: TextStyle(
                  fontSize: 13,
                  color: AppTheme.textSecondary,
                  height: 1.5,
                ),
              ),
              const SizedBox(height: 24),

              TextFormField(
                controller: _nomController,
                textCapitalization:
                    TextCapitalization.sentences,
                decoration: _inputDecoration(
                  'Nom de la parcelle *',
                  Icons.landscape_rounded,
                ),
                validator: (value) {
                  if (value == null ||
                      value.trim().isEmpty) {
                    return 'Le nom de la parcelle est obligatoire.';
                  }
                  return null;
                },
              ),

              const SizedBox(height: 16),

              TextFormField(
                controller: _superficieController,
                keyboardType:
                    const TextInputType.numberWithOptions(
                  decimal: true,
                ),
                decoration: _inputDecoration(
                  'Superficie en hectares (facultatif)',
                  Icons.square_foot_rounded,
                ),
                validator: (value) {
                  if (value == null ||
                      value.trim().isEmpty) {
                    return null;
                  }

                  final parsed = double.tryParse(
                    value.trim().replaceAll(',', '.'),
                  );

                  if (parsed == null || parsed <= 0) {
                    return 'Saisis une superficie valide supérieure à zéro.';
                  }

                  return null;
                },
              ),

              const SizedBox(height: 16),

              TextFormField(
                controller: _localiteController,
                textCapitalization: TextCapitalization.words,
                decoration: _inputDecoration(
                  'Localité (facultatif)',
                  Icons.location_city_rounded,
                ),
              ),

              const SizedBox(height: 28),

              const Text(
                'Localisation de la parcelle',
                style: TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                  color: AppTheme.textPrimary,
                ),
              ),

              const SizedBox(height: 12),

              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Column(
                  crossAxisAlignment:
                      CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Définis la position de ton terrain. '
                      'Tu peux aussi délimiter son contour sur la carte.',
                      style: TextStyle(
                        color: AppTheme.textSecondary,
                        fontSize: 13,
                      ),
                    ),

                    const SizedBox(height: 16),

                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton.icon(
                        onPressed: isGettingLocation
                            ? null
                            : _getLocation,
                        icon: isGettingLocation
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child:
                                    CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(
                                Icons.my_location_rounded,
                              ),
                        label: Text(
                          isGettingLocation
                              ? 'Récupération en cours...'
                              : 'Utiliser ma position GPS',
                        ),
                      ),
                    ),

                    const SizedBox(height: 8),

                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton.icon(
                        onPressed: isGettingLocation
                            ? null
                            : _selectOnMap,
                        icon: const Icon(Icons.map_outlined),
                        label: const Text(
                          'Choisir ou délimiter sur la carte',
                        ),
                      ),
                    ),

                    const SizedBox(height: 16),

                    if (hasPolygon) ...[
                      const Divider(),
                      const Row(
                        children: [
                          Icon(
                            Icons.check_circle,
                            color: AppTheme.primary,
                            size: 18,
                          ),
                          SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Contour de parcelle défini',
                              style: TextStyle(
                                color: AppTheme.primary,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      const Text(
                        'Le contour sera enregistré avec la parcelle.',
                        style: TextStyle(
                          color: AppTheme.textSecondary,
                          fontSize: 12,
                        ),
                      ),
                      TextButton.icon(
                        onPressed: () {
                          setState(() {
                            polygonGeoJson = null;
                          });
                        },
                        icon: const Icon(Icons.delete_outline),
                        label: const Text(
                          'Retirer le contour',
                        ),
                      ),
                    ],

                    const SizedBox(height: 20),

                    const Text(
                      'Ou saisir les coordonnées manuellement',
                      style: TextStyle(
                        fontWeight: FontWeight.w600,
                        color: AppTheme.textPrimary,
                      ),
                    ),

                    const SizedBox(height: 12),

                    TextFormField(
                      controller: _latitudeController,
                      keyboardType:
                          const TextInputType.numberWithOptions(
                        decimal: true,
                        signed: true,
                      ),
                      decoration: _inputDecoration(
                        'Latitude',
                        Icons.north_rounded,
                      ),
                      onChanged: (_) => _updateCoordinates(),
                    ),

                    const SizedBox(height: 12),

                    TextFormField(
                      controller: _longitudeController,
                      keyboardType:
                          const TextInputType.numberWithOptions(
                        decimal: true,
                        signed: true,
                      ),
                      decoration: _inputDecoration(
                        'Longitude',
                        Icons.east_rounded,
                      ),
                      onChanged: (_) => _updateCoordinates(),
                    ),

                    const SizedBox(height: 16),

                    if (latitude != null &&
                        longitude != null) ...[
                      const Divider(),
                      const Row(
                        children: [
                          Icon(
                            Icons.check_circle,
                            color: AppTheme.primary,
                            size: 18,
                          ),
                          SizedBox(width: 8),
                          Text(
                            'Position définie',
                            style: TextStyle(
                              color: AppTheme.primary,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text('Latitude : $latitude'),
                      Text('Longitude : $longitude'),
                      const SizedBox(height: 6),
                      Text(
                        'Source : $sourceLocalisation',
                        style: const TextStyle(
                          color: AppTheme.textSecondary,
                          fontSize: 12,
                        ),
                      ),
                    ] else
                      const Text(
                        'Aucune position valide définie.',
                        style: TextStyle(
                          color: Colors.orange,
                          fontSize: 13,
                        ),
                      ),
                  ],
                ),
              ),

              const SizedBox(height: 32),

              SizedBox(
                height: 52,
                child: ElevatedButton.icon(
                  onPressed:
                      isSaving ? null : _saveParcelle,
                  icon: isSaving
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Icon(Icons.save_rounded),
                  label: Text(
                    isSaving
                        ? 'Enregistrement...'
                        : 'Enregistrer la parcelle',
                  ),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.primary,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
