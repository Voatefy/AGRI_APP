
import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:http/http.dart' as http;
import 'package:latlong2/latlong.dart';

import '../../core/theme/app_theme.dart';

class PlaceSuggestion {
  final String name;
  final String details;
  final LatLng position;

  const PlaceSuggestion({
    required this.name,
    required this.details,
    required this.position,
  });
}

class SelectLocationPage extends StatefulWidget {
  final double? initialLatitude;
  final double? initialLongitude;

  const SelectLocationPage({
    super.key,
    this.initialLatitude,
    this.initialLongitude,
  });

  @override
  State<SelectLocationPage> createState() =>
      _SelectLocationPageState();
}

class _SelectLocationPageState extends State<SelectLocationPage> {
  late LatLng selectedPosition;

  final MapController _mapController = MapController();
  final TextEditingController _searchController =
      TextEditingController();

  Timer? _debounce;

  List<PlaceSuggestion> _suggestions = [];

  bool isSatellite = false;
  bool isSearching = false;

  String? searchError;
  int _searchRequestId = 0;

  static const String osmUrl =
      'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

  static const String satelliteUrl =
      'https://server.arcgisonline.com/ArcGIS/rest/services/'
      'World_Imagery/MapServer/tile/{z}/{y}/{x}';
  static const String labelsUrl =
    'https://server.arcgisonline.com/ArcGIS/rest/services/'
    'Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}';
  @override
  void initState() {
    super.initState();

    selectedPosition = LatLng(
      widget.initialLatitude ?? -18.8792,
      widget.initialLongitude ?? 47.5079,
    );
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _searchController.dispose();
    super.dispose();
  }

  void _selectPosition(LatLng position) {
    setState(() {
      selectedPosition = position;
    });
  }

  void _confirmPosition() {
    Navigator.pop(context, selectedPosition);
  }

  void _onSearchChanged(String query) {
    _debounce?.cancel();

    if (query.trim().length < 3) {
      _searchRequestId++;

      setState(() {
        _suggestions = [];
        isSearching = false;
        searchError = null;
      });

      return;
    }

    setState(() {
      isSearching = true;
      searchError = null;
    });

    // Attendre que l'utilisateur termine sa saisie.
    _debounce = Timer(
      const Duration(milliseconds: 600),
      () => _searchPlaces(query.trim()),
    );
  }

  Future<void> _searchPlaces(String query) async {
    final requestId = ++_searchRequestId;

    try {
      final uri = Uri.https(
        'photon.komoot.io',
        '/api/',
        {
          'q': query,
          'limit': '7',
          'lang': 'fr',
          'countrycode': 'MG',
          'lat': selectedPosition.latitude.toString(),
          'lon': selectedPosition.longitude.toString(),
          'zoom': '10',
        },
      );

      final response = await http
          .get(
            uri,
            headers: {
              'User-Agent': 'VOLIKO/0.1.0',
            },
          )
          .timeout(const Duration(seconds: 15));

      if (response.statusCode != 200) {
        throw Exception('Service de recherche indisponible.');
      }

      final data = jsonDecode(response.body)
          as Map<String, dynamic>;

      final features = data['features'] as List<dynamic>? ?? [];

      final results = <PlaceSuggestion>[];

      for (final feature in features) {
        final properties =
            (feature['properties'] as Map?)
                ?.cast<String, dynamic>() ??
            <String, dynamic>{};

        final geometry =
            feature['geometry'] as Map<String, dynamic>?;

        final coordinates =
            geometry?['coordinates'] as List?;

        if (coordinates == null || coordinates.length < 2) {
          continue;
        }

        final longitude = (coordinates[0] as num).toDouble();
        final latitude = (coordinates[1] as num).toDouble();

        final name = properties['name']?.toString() ?? '';

        if (name.trim().isEmpty) continue;

        final details = [
          properties['street'],
          properties['city'],
          properties['county'],
          properties['state'],
          properties['country'],
        ]
            .where((value) =>
                value != null && value.toString().trim().isNotEmpty)
            .map((value) => value.toString().trim())
            .toSet()
            .join(', ');

        results.add(
          PlaceSuggestion(
            name: name,
            details: details,
            position: LatLng(latitude, longitude),
          ),
        );
      }

      if (!mounted || requestId != _searchRequestId) return;

      setState(() {
        _suggestions = results;
        isSearching = false;
        searchError = null;
      });
    } catch (_) {
      if (!mounted || requestId != _searchRequestId) return;

      setState(() {
        _suggestions = [];
        isSearching = false;
        searchError = 'Impossible de rechercher ce lieu. Vérifie ta connexion.';
      });
    }
  }

  void _selectSuggestion(PlaceSuggestion place) {
    setState(() {
      selectedPosition = place.position;
      _suggestions = [];
      searchError = null;
      _searchController.text = place.name;
    });

    FocusScope.of(context).unfocus();

    // Déplacer la carte vers le lieu sélectionné.
    _mapController.move(place.position, 15);
  }

  void _clearSearch() {
    _debounce?.cancel();
    _searchRequestId++;

    _searchController.clear();

    setState(() {
      _suggestions = [];
      isSearching = false;
      searchError = null;
    });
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
                  'Recherche un lieu ou touche directement '
                  'la carte pour placer le marqueur.',
                  style: TextStyle(
                    color: AppTheme.textSecondary,
                    fontSize: 13,
                  ),
                ),

                const SizedBox(height: 14),

                // Barre de recherche
                TextField(
                  controller: _searchController,
                  onChanged: _onSearchChanged,
                  textInputAction: TextInputAction.search,
                  decoration: InputDecoration(
                    hintText: 'Rechercher un village, une commune...',
                    prefixIcon: const Icon(Icons.search),
                    suffixIcon: isSearching
                        ? const Padding(
                            padding: EdgeInsets.all(14),
                            child: SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                              ),
                            ),
                          )
                        : IconButton(
                            onPressed: _clearSearch,
                            icon: const Icon(Icons.close),
                          ),
                    filled: true,
                    fillColor: Colors.white,
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(14),
                      borderSide: BorderSide.none,
                    ),
                  ),
                ),

                // Suggestions de recherche
                if (_suggestions.isNotEmpty)
                  Container(
                    margin: const EdgeInsets.only(top: 8),
                    constraints: const BoxConstraints(
                      maxHeight: 180,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: Colors.grey.shade200,
                      ),
                    ),
                    child: ListView.separated(
                      shrinkWrap: true,
                      itemCount: _suggestions.length,
                      separatorBuilder: (_, __) =>
                          const Divider(height: 1),
                      itemBuilder: (context, index) {
                        final place = _suggestions[index];

                        return ListTile(
                          dense: true,
                          leading: const Icon(
                            Icons.location_on_outlined,
                            color: AppTheme.primary,
                          ),
                          title: Text(
                            place.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                          subtitle: Text(
                            place.details.isEmpty
                                ? 'Madagascar'
                                : place.details,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                          onTap: () => _selectSuggestion(place),
                        );
                      },
                    ),
                  ),

                if (searchError != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      searchError!,
                      style: const TextStyle(
                        color: Colors.red,
                        fontSize: 12,
                      ),
                    ),
                  ),

                const SizedBox(height: 14),

                // Choix du fond cartographique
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

          // Carte
          Expanded(
            child: FlutterMap(
              mapController: _mapController,
              options: MapOptions(
                initialCenter: selectedPosition,
                initialZoom: 13,
                onTap: (_, point) => _selectPosition(point),
              ),
              children: [
              // 1. Couche de base : OpenStreetMap ou satellite.
                TileLayer(
                  key: ValueKey(isSatellite),
                  urlTemplate: isSatellite ? satelliteUrl : osmUrl,
                  userAgentPackageName: 'com.example.agri_app',
                  maxZoom: 19,
                ),

                // 2. Noms des lieux sur l'image satellite.
                if (isSatellite)
                  TileLayer(
                    urlTemplate: labelsUrl,
                    userAgentPackageName: 'com.example.agri_app',
                    maxZoom: 19,
                  ),

                // 3. Marqueur de la position sélectionnée.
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

                // 4. Attribution des sources cartographiques.
                RichAttributionWidget(
                  attributions: [
                    if (isSatellite)
                      const TextSourceAttribution(
                        'Sources: Esri, Vantor, Earthstar Geographics',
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

          // Confirmation de la position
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
