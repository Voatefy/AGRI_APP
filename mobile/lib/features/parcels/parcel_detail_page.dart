import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

import '../../core/theme/app_theme.dart';
import 'models/parcelle.dart';
import '../agronomy/pages/agronomy_diagnostic_page.dart';

enum ParcelDetailMapMode { plan, satellite, hybride }

class ParcelDetailPage extends StatefulWidget {
  final Parcelle parcelle;

  const ParcelDetailPage({super.key, required this.parcelle});

  @override
  State<ParcelDetailPage> createState() => _ParcelDetailPageState();
}

class _ParcelDetailPageState extends State<ParcelDetailPage> {
  ParcelDetailMapMode _mapMode = ParcelDetailMapMode.plan;

  static const String _osmUrl =
      'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

  static const String _satelliteUrl =
      'https://server.arcgisonline.com/ArcGIS/rest/services/'
      'World_Imagery/MapServer/tile/{z}/{y}/{x}';

  static const String _labelsUrl =
      'https://server.arcgisonline.com/ArcGIS/rest/services/'
      'Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}';

  List<LatLng> _readPolygonPoints() {
    if (widget.parcelle.polygonGeoJson == null) {
      return [];
    }

    try {
      final geoJson = jsonDecode(widget.parcelle.polygonGeoJson!);
      final coordinates = geoJson['coordinates'][0] as List;

      final points = coordinates.map<LatLng>((coordinate) {
        final longitude = (coordinate[0] as num).toDouble();
        final latitude = (coordinate[1] as num).toDouble();

        return LatLng(latitude, longitude);
      }).toList();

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
        iconTheme: const IconThemeData(color: AppTheme.textPrimary),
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
                widget.parcelle.nom,
              ),
              _buildInfoRow(
                Icons.straighten_rounded,
                'Superficie',
                widget.parcelle.superficieHa != null
                    ? '${widget.parcelle.superficieHa!.toStringAsFixed(4)} ha'
                    : 'Non renseignée',
              ),
              _buildInfoRow(
                Icons.location_city_rounded,
                'Localité',
                widget.parcelle.localite?.isNotEmpty == true
                    ? widget.parcelle.localite!
                    : 'Non renseignée',
              ),
              _buildInfoRow(
                Icons.calendar_today_rounded,
                'Date de création',
                _formatDate(widget.parcelle.createdAt),
              ),
            ]),

            const SizedBox(height: 24),

            _buildSectionTitle('Localisation'),
            const SizedBox(height: 12),

            _buildInfoCard([
              _buildInfoRow(
                Icons.gps_fixed_rounded,
                'Latitude',
                widget.parcelle.latitude.toStringAsFixed(6),
              ),
              _buildInfoRow(
                Icons.gps_fixed_rounded,
                'Longitude',
                widget.parcelle.longitude.toStringAsFixed(6),
              ),
              _buildInfoRow(
                Icons.my_location_rounded,
                'Source',
                _sourceLabel(widget.parcelle.sourceLocalisation),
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

            Card(
              child: ListTile(
                leading: const Icon(
                  Icons.eco_outlined,
                  color: AppTheme.primary,
                ),
                title: const Text('Diagnostic agronomique'),
                subtitle: const Text(
                  'Cultures adaptées et analyses enregistrées',
                ),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) =>
                        AgronomyDiagnosticPage(parcelle: widget.parcelle),
                  ),
                ),
              ),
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
          const Icon(Icons.landscape_rounded, color: Colors.white, size: 34),
          const SizedBox(height: 14),
          Text(
            widget.parcelle.nom,
            style: const TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.bold,
              color: Colors.white,
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'Informations enregistrées sur cette parcelle',
            style: TextStyle(fontSize: 12, color: Colors.white70),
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
      child: Column(children: children),
    );
  }

  Widget _buildInfoRow(IconData icon, String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 9),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: AppTheme.primary, size: 20),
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

  Widget _buildMapModeSelector() {
    return SizedBox(
      width: double.infinity,
      child: SegmentedButton<ParcelDetailMapMode>(
        showSelectedIcon: false,
        segments: const [
          ButtonSegment<ParcelDetailMapMode>(
            value: ParcelDetailMapMode.plan,
            icon: Icon(Icons.map_outlined),
            label: Text('Plan'),
          ),
          ButtonSegment<ParcelDetailMapMode>(
            value: ParcelDetailMapMode.satellite,
            icon: Icon(Icons.satellite_alt_outlined),
            label: Text('Satellite'),
          ),
          ButtonSegment<ParcelDetailMapMode>(
            value: ParcelDetailMapMode.hybride,
            icon: Icon(Icons.layers_outlined),
            label: Text('Hybride'),
          ),
        ],
        selected: {_mapMode},
        onSelectionChanged: (selection) {
          setState(() {
            _mapMode = selection.first;
          });
        },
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

    final layers = <Widget>[];

    if (_mapMode == ParcelDetailMapMode.plan) {
      layers.add(
        TileLayer(
          key: const ValueKey('detail-map-plan'),
          urlTemplate: _osmUrl,
          userAgentPackageName: 'com.voliko.app',
          maxZoom: 19,
        ),
      );
    } else {
      layers.add(
        TileLayer(
          key: const ValueKey('detail-map-satellite'),
          urlTemplate: _satelliteUrl,
          userAgentPackageName: 'com.voliko.app',
          maxZoom: 19,
        ),
      );

      if (_mapMode == ParcelDetailMapMode.hybride) {
        layers.add(
          TileLayer(
            key: const ValueKey('detail-map-hybrid-labels'),
            urlTemplate: _labelsUrl,
            userAgentPackageName: 'com.voliko.app',
            maxZoom: 19,
          ),
        );
      }
    }

    layers.add(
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
    );

    layers.add(
      MarkerLayer(
        markers: [
          Marker(
            point: LatLng(widget.parcelle.latitude, widget.parcelle.longitude),
            width: 36,
            height: 36,
            child: const Icon(Icons.location_on, color: Colors.red, size: 34),
          ),
        ],
      ),
    );

    layers.add(
      RichAttributionWidget(
        attributions: [
          if (_mapMode == ParcelDetailMapMode.plan)
            const TextSourceAttribution('© OpenStreetMap contributors')
          else
            const TextSourceAttribution(
              'Sources: Esri, Vantor, Earthstar Geographics',
            ),
        ],
      ),
    );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _buildMapModeSelector(),
        const SizedBox(height: 10),
        ClipRRect(
          borderRadius: BorderRadius.circular(18),
          child: SizedBox(
            height: 280,
            child: FlutterMap(
              options: MapOptions(initialCenter: center, initialZoom: 16),
              children: layers,
            ),
          ),
        ),
      ],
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

  Widget _buildComingSoonCard(IconData icon, String title, String description) {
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
          Icon(icon, color: AppTheme.primary, size: 25),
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
