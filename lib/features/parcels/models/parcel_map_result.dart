
import 'package:latlong2/latlong.dart';

class ParcelMapResult {
  final LatLng position;
  final String? polygonGeoJson;
  final double? superficieHa;

  const ParcelMapResult({
    required this.position,
    this.polygonGeoJson,
    this.superficieHa,
  });
}
