
import 'package:flutter/material.dart';
import 'package:internet_connection_checker_plus/internet_connection_checker_plus.dart';

import '../../core/theme/app_theme.dart';
import '../../core/database/app_database.dart';
import '../../core/location/location_service.dart';
import 'models/parcelle.dart';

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

  double? latitude;
  double? longitude;

  bool isGettingLocation = false;
  bool isSaving = false;

  @override
  void dispose() {
    _nomController.dispose();
    _superficieController.dispose();
    _localiteController.dispose();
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
        isGettingLocation = false;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Position GPS récupérée avec succès.'),
        ),
      );
    } catch (e) {
      if (!mounted) return;

      setState(() => isGettingLocation = false);

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString().replaceFirst('Exception: ', '')),
        ),
      );
    }
  }

  Future<void> _saveParcelle() async {
    if (!_formKey.currentState!.validate()) return;

    if (latitude == null || longitude == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Récupère d’abord la position GPS de la parcelle.'),
        ),
      );
      return;
    }

    setState(() => isSaving = true);

    try {
      final hasInternet = await InternetConnection().hasInternetAccess;

      if (!hasInternet) {
        throw Exception(
          'Une connexion Internet est nécessaire pour créer une parcelle.',
        );
      }

      final superficieText = _superficieController.text.trim();
      final superficie = superficieText.isEmpty
          ? null
          : double.parse(superficieText.replaceAll(',', '.'));

      if (superficie != null && superficie <= 0) {
        throw Exception('La superficie doit être supérieure à zéro.');
      }

      final parcelle = Parcelle.nouvelle(
        nom: _nomController.text.trim(),
        latitude: latitude!,
        longitude: longitude!,
        superficieHa: superficie,
        localite: _localiteController.text.trim().isEmpty
            ? null
            : _localiteController.text.trim(),
      );

      await AppDatabase.instance.insertParcelle(parcelle);

      if (!mounted) return;

      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString().replaceFirst('Exception: ', '')),
        ),
      );
    } finally {
      if (mounted) {
        setState(() => isSaving = false);
      }
    }
  }

  InputDecoration _inputDecoration(String label, IconData icon) {
    return InputDecoration(
      labelText: label,
      prefixIcon: Icon(icon, color: AppTheme.primary),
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
                textCapitalization: TextCapitalization.sentences,
                decoration: _inputDecoration(
                  'Nom de la parcelle *',
                  Icons.landscape_rounded,
                ),
                validator: (value) {
                  if (value == null || value.trim().isEmpty) {
                    return 'Le nom de la parcelle est obligatoire.';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 16),

              TextFormField(
                controller: _superficieController,
                keyboardType: const TextInputType.numberWithOptions(
                  decimal: true,
                ),
                decoration: _inputDecoration(
                  'Superficie en hectares (facultatif)',
                  Icons.square_foot_rounded,
                ),
                validator: (value) {
                  if (value == null || value.trim().isEmpty) return null;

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
                'Localisation GPS',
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
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (latitude == null || longitude == null)
                      const Text(
                        'Aucune position GPS récupérée.',
                        style: TextStyle(
                          color: AppTheme.textSecondary,
                          fontSize: 13,
                        ),
                      )
                    else ...[
                      const Row(
                        children: [
                          Icon(
                            Icons.check_circle,
                            color: AppTheme.primary,
                            size: 18,
                          ),
                          SizedBox(width: 8),
                          Text(
                            'Position récupérée',
                            style: TextStyle(
                              color: AppTheme.primary,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      Text('Latitude : $latitude'),
                      const SizedBox(height: 6),
                      Text('Longitude : $longitude'),
                    ],
                    const SizedBox(height: 16),
                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton.icon(
                        onPressed: isGettingLocation ? null : _getLocation,
                        icon: isGettingLocation
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.my_location_rounded),
                        label: Text(
                          isGettingLocation
                              ? 'Récupération en cours...'
                              : 'Récupérer ma position GPS',
                        ),
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 32),

              SizedBox(
                height: 52,
                child: ElevatedButton.icon(
                  onPressed: isSaving ? null : _saveParcelle,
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
                    isSaving ? 'Enregistrement...' : 'Enregistrer la parcelle',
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
