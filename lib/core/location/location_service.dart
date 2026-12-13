
import 'package:geolocator/geolocator.dart';

class LocationService {
  /// Récupère la position GPS actuelle du téléphone.
  static Future<Position> getCurrentPosition() async {
    // Vérifier si le service de localisation est activé.
    final serviceEnabled = await Geolocator.isLocationServiceEnabled();

    if (!serviceEnabled) {
      throw Exception(
        'La localisation est désactivée. Active le GPS du téléphone.',
      );
    }

    // Vérifier les autorisations.
    LocationPermission permission = await Geolocator.checkPermission();

    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }

    if (permission == LocationPermission.denied) {
      throw Exception(
        'L’autorisation de localisation a été refusée.',
      );
    }

    if (permission == LocationPermission.deniedForever) {
      throw Exception(
        'La localisation est refusée définitivement. '
        'Active-la dans les paramètres de VOLIKO.',
      );
    }

    // Récupérer les coordonnées GPS.
    return Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.high,
        timeLimit: Duration(seconds: 20),
      ),
    );
  }
}
