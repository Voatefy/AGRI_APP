
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

import '../../core/theme/app_theme.dart';
import 'models/parcelle.dart';

class ParcelDetailPage extends StatelessWidget {
  final Parcelle parcelle;

  const ParcelDetailPage({
    super.key,
    required this.parcelle,
  });

  List<LatLng> _readPolygonPoints() {
    if (parcelle.polygonGeoJson == null) {
      return [];
    }

    try {
      final geoJson = jsonDecode(parcelle.polygonGeoJson!);
      final coordinates = geoJson['coordinates'][0] as List;

      final points = coordinates.map<LatLng>((coordinate) {
        final longitude = (coordinate[0] as num).toDouble();
        final latitude = (coordinate[1] as num).toDouble();

        return LatLng(latitude, longitude);
      }).toList();

      // Le dernier point GeoJSON répète normalement le premier.
      if (points.length > 1 &&
          points.first.latitude == points.last.latitude &&
          points.first.longitude == points.last.longitude) {
        points.removeLast();
      }

      return points.length >= 3 ? points : [];
    } catch (_) {
      return [];
    }
  }

  String _formatDate(DateTime date) {
    final localDate = date.toLocal();

    return '${localDate.day.toString().padLeft(2, '0')}/'
        '${localDate.month.toString().padLeft(2, '0')}/'
        '${localDate.year}';
  }

  String _sourceLabel(String source) {
    switch (source.toUpperCase()) {
      case 'GPS':
        return 'Position GPS du téléphone';
      case 'CARTE':
        return 'Position sélectionnée sur la carte';
      case 'MANUELLE':
        return 'Coordonnées saisies manuellement';
      default:
        return source;
    }
  }

  @override
  Widget build(BuildContext context) {
    final polygonPoints = _readPolygonPoints();

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        backgroundColor: AppTheme.background,
        elevation: 0,
        title: const Text(
          'Détail de la parcelle',
          style: TextStyle(
            color: AppTheme.textPrimary,
            fontWeight: FontWeight.bold,
          ),
        ),
        iconTheme: const IconThemeData(
          color: AppTheme.textPrimary,
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 30),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildHeader(),
            const SizedBox(height: 20),

            _buildSectionTitle('Informations générales'),
            const SizedBox(height: 12),

            _buildInfoCard([
              _buildInfoRow(
                Icons.landscape_rounded,
                'Nom de la parcelle',
                parcelle.nom,
              ),
              _buildInfoRow(
                Icons.straighten_rounded,
                'Superficie',
                parcelle.superficieHa != null
                    ? '${parcelle.superficieHa!.toStringAsFixed(4)} ha'
                    : 'Non renseignée',
              ),
              _buildInfoRow(
                Icons.location_city_rounded,
                'Localité',
                parcelle.localite?.isNotEmpty == true
                    ? parcelle.localite!
                    : 'Non renseignée',
              ),
              _buildInfoRow(
                Icons.calendar_today_rounded,
                'Date de création',
                _formatDate(parcelle.createdAt),
              ),
            ]),

            const SizedBox(height: 24),

            _buildSectionTitle('Localisation'),
            const SizedBox(height: 12),

            _buildInfoCard([
              _buildInfoRow(
                Icons.gps_fixed_rounded,
                'Latitude',
                parcelle.latitude.toStringAsFixed(6),
              ),
              _buildInfoRow(
                Icons.gps_fixed_rounded,
                'Longitude',
                parcelle.longitude.toStringAsFixed(6),
              ),
              _buildInfoRow(
                Icons.my_location_rounded,
                'Source',
                _sourceLabel(parcelle.sourceLocalisation),
              ),
            ]),

            const SizedBox(height: 24),

            _buildSectionTitle('Contour de la parcelle'),
            const SizedBox(height: 12),

            if (polygonPoints.length >= 3) ...[
              _buildPolygonMap(polygonPoints),
              const SizedBox(height: 8),
              Text(
                '${polygonPoints.length} points définissent le contour '
                'de cette parcelle.',
                style: const TextStyle(
                  fontSize: 12,
                  color: AppTheme.textSecondary,
                ),
              ),
            ] else
              _buildNoPolygon(),

            const SizedBox(height: 24),

            _buildSectionTitle('Analyses agricoles'),
            const SizedBox(height: 12),

            _buildComingSoonCard(
              Icons.layers_rounded,
              'Analyse du sol',
              'Les caractéristiques du sol seront affichées ici '
                  'lorsque l’analyse sera disponible.',
            ),

            const SizedBox(height: 12),

            _buildComingSoonCard(
              Icons.agriculture_rounded,
              'Campagnes agricoles',
              'Les campagnes associées à cette parcelle '
                  'seront consultables ici.',
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildHeader() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppTheme.primary,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.landscape_rounded,
            color: Colors.white,
            size: 34,
          ),
          const SizedBox(height: 14),
          Text(
            parcelle.nom,
            style: const TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.bold,
              color: Colors.white,
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'Informations enregistrées sur cette parcelle',
            style: TextStyle(
              fontSize: 12,
              color: Colors.white70,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSectionTitle(String title) {
    return Text(
      title,
      style: const TextStyle(
        fontSize: 17,
        fontWeight: FontWeight.bold,
        color: AppTheme.textPrimary,
      ),
    );
  }

  Widget _buildInfoCard(List<Widget> children) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
      ),
      child: Column(
        children: children,
      ),
    );
  }

  Widget _buildInfoRow(
    IconData icon,
    String label,
    String value,
  ) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 9),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            icon,
            color: AppTheme.primary,
            size: 20,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label,
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppTheme.textSecondary,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  value,
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textPrimary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPolygonMap(List<LatLng> points) {
    final center = LatLng(
      points.map((point) => point.latitude).reduce((a, b) => a + b) /
          points.length,
      points.map((point) => point.longitude).reduce((a, b) => a + b) /
          points.length,
    );

    return ClipRRect(
      borderRadius: BorderRadius.circular(18),
      child: SizedBox(
        height: 260,
        child: FlutterMap(
          options: MapOptions(
            initialCenter: center,
            initialZoom: 16,
          ),
          children: [
            TileLayer(
                urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                userAgentPackageName: 'com.example.agri_app',
            ),
            PolygonLayer(
              polygons: [
                Polygon(
                  points: points,
                  color: AppTheme.primary.withValues(alpha: 0.20),
                  borderColor: AppTheme.primary,
                  borderStrokeWidth: 3,
                ),
              ],
            ),
            MarkerLayer(
              markers: [
                Marker(
                  point: LatLng(
                    parcelle.latitude,
                    parcelle.longitude,
                  ),
                  width: 36,
                  height: 36,
                  child: const Icon(
                    Icons.location_on,
                    color: Colors.red,
                    size: 34,
                  ),
                ),
              ],
            ),
            RichAttributionWidget(
              attributions: [
                TextSourceAttribution('OpenStreetMap contributors'),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildNoPolygon() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
      ),
      child: const Column(
        children: [
          Icon(
            Icons.location_searching_rounded,
            size: 35,
            color: AppTheme.textSecondary,
          ),
          SizedBox(height: 10),
          Text(
            'Aucun contour enregistré',
            style: TextStyle(
              fontWeight: FontWeight.w600,
              color: AppTheme.textPrimary,
            ),
          ),
          SizedBox(height: 5),
          Text(
            'Cette parcelle a été créée avec une position GPS '
            'sans délimitation polygonale.',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 12,
              height: 1.5,
              color: AppTheme.textSecondary,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildComingSoonCard(
    IconData icon,
    String title,
    String description,
  ) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            icon,
            color: AppTheme.primary,
            size: 25,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    color: AppTheme.textPrimary,
                  ),
                ),
                const SizedBox(height: 5),
                Text(
                  description,
                  style: const TextStyle(
                    fontSize: 12,
                    height: 1.5,
                    color: AppTheme.textSecondary,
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
