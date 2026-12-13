
import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

import '../../core/theme/app_theme.dart';

class SelectLocationPage extends StatefulWidget {
  final double? initialLatitude;
  final double? initialLongitude;

  const SelectLocationPage({
    super.key,
    this.initialLatitude,
    this.initialLongitude,
  });

  @override
  State<SelectLocationPage> createState() => _SelectLocationPageState();
}

class _SelectLocationPageState extends State<SelectLocationPage> {
  late LatLng selectedPosition;
  bool isSatellite = false;

  static const String osmUrl =
      'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

  static const String satelliteUrl =
      'https://server.arcgisonline.com/ArcGIS/rest/services/'
      'World_Imagery/MapServer/tile/{z}/{y}/{x}';

  @override
  void initState() {
    super.initState();

    selectedPosition = LatLng(
      widget.initialLatitude ?? -18.8792,
      widget.initialLongitude ?? 47.5079,
    );
  }

  void _selectPosition(LatLng position) {
    setState(() {
      selectedPosition = position;
    });
  }

  void _confirmPosition() {
    Navigator.pop(context, selectedPosition);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text('Choisir une localisation'),
        backgroundColor: AppTheme.background,
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Position de la parcelle',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: AppTheme.textPrimary,
                  ),
                ),
                const SizedBox(height: 6),
                const Text(
                  'Déplace la carte et touche l’emplacement '
                  'de ta parcelle pour placer le marqueur.',
                  style: TextStyle(
                    color: AppTheme.textSecondary,
                    fontSize: 13,
                  ),
                ),
                const SizedBox(height: 14),

                SegmentedButton<bool>(
                  segments: const [
                    ButtonSegment<bool>(
                      value: false,
                      icon: Icon(Icons.map_outlined),
                      label: Text('Plan'),
                    ),
                    ButtonSegment<bool>(
                      value: true,
                      icon: Icon(Icons.satellite_alt),
                      label: Text('Satellite'),
                    ),
                  ],
                  selected: {isSatellite},
                  onSelectionChanged: (selection) {
                    setState(() {
                      isSatellite = selection.first;
                    });
                  },
                ),
              ],
            ),
          ),

          Expanded(
            child: FlutterMap(
              options: MapOptions(
                initialCenter: selectedPosition,
                initialZoom: 13,
                onTap: (_, point) => _selectPosition(point),
              ),
              children: [
                TileLayer(
                  key: ValueKey(isSatellite),
                  urlTemplate: isSatellite ? satelliteUrl : osmUrl,
                  userAgentPackageName: 'com.example.agri_app',
                  maxZoom: 19,
                ),

                MarkerLayer(
                  markers: [
                    Marker(
                      point: selectedPosition,
                      width: 50,
                      height: 60,
                      alignment: Alignment.topCenter,
                      child: const Icon(
                        Icons.location_on,
                        color: Colors.red,
                        size: 48,
                      ),
                    ),
                  ],
                ),

                RichAttributionWidget(
                  attributions: [
                    if (isSatellite)
                      const TextSourceAttribution(
                        'Sources: Esri, Vantor, Earthstar Geographics '
                        'and the GIS User Community',
                      )
                    else
                      const TextSourceAttribution(
                        '© OpenStreetMap contributors',
                      ),
                  ],
                ),
              ],
            ),
          ),

          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(16),
            decoration: const BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.vertical(
                top: Radius.circular(20),
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Coordonnées sélectionnées',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: AppTheme.textPrimary,
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  'Latitude : '
                  '${selectedPosition.latitude.toStringAsFixed(6)}',
                ),
                const SizedBox(height: 4),
                Text(
                  'Longitude : '
                  '${selectedPosition.longitude.toStringAsFixed(6)}',
                ),
                const SizedBox(height: 16),
                SizedBox(
                  width: double.infinity,
                  height: 50,
                  child: ElevatedButton.icon(
                    onPressed: _confirmPosition,
                    icon: const Icon(Icons.check_circle_outline),
                    label: const Text('Confirmer cette position'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.primary,
                      foregroundColor: Colors.white,
                    ),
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
