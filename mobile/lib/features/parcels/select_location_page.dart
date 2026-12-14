
import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:http/http.dart' as http;
import 'package:latlong2/latlong.dart';

import '../../core/theme/app_theme.dart';
import 'models/parcel_map_result.dart';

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
  final List<LatLng> _polygonPoints = [];

  bool isSatellite = false;
  bool isSearching = false;
  bool isDrawingPolygon = false;
  bool isPolygonClosed = false;
  bool _mapReady = false;

  String? searchError;
  int _searchRequestId = 0;

  static const double _earthRadius = 6378137;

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

  // ------------------------------------------------------------
  // POSITION
  // ------------------------------------------------------------

  void _selectPosition(LatLng position) {
    if (isDrawingPolygon) {
      _addPolygonPoint(position);
      return;
    }

    setState(() {
      selectedPosition = position;
    });
  }

  // ------------------------------------------------------------
  // CONTOUR DE LA PARCELLE
  // ------------------------------------------------------------

  void _addPolygonPoint(LatLng point) {
    if (isPolygonClosed) {
      _showMessage(
        'Le contour est fermé. Modifie-le avant d’ajouter un point.',
      );
      return;
    }

    setState(() {
      _polygonPoints.add(point);
    });
  }

  void _closePolygon() {
    if (_polygonPoints.length < 3) {
      _showMessage(
        'Ajoute au moins trois points pour fermer le contour.',
      );
      return;
    }

    setState(() {
      isPolygonClosed = true;
    });

    _showMessage('Contour fermé avec succès.');
  }

  void _editPolygon() {
    setState(() {
      isPolygonClosed = false;
    });
  }

  void _removeLastPoint() {
    if (_polygonPoints.isEmpty) return;

    setState(() {
      _polygonPoints.removeLast();
      isPolygonClosed = false;
    });
  }

  void _clearPolygon() {
    setState(() {
      _polygonPoints.clear();
      isPolygonClosed = false;
    });
  }

  double _toRadians(double degrees) {
    return degrees * math.pi / 180;
  }

  /// Calcule une superficie sphérique approximative à partir
  /// des coordonnées géographiques du contour.
  double _calculateAreaHa() {
    if (_polygonPoints.length < 3) return 0;

    double sum = 0;

    for (int i = 0; i < _polygonPoints.length; i++) {
      final current = _polygonPoints[i];
      final next =
          _polygonPoints[(i + 1) % _polygonPoints.length];

      final latitude1 = _toRadians(current.latitude);
      final latitude2 = _toRadians(next.latitude);

      final longitude1 = _toRadians(current.longitude);
      final longitude2 = _toRadians(next.longitude);

      sum += (longitude2 - longitude1) *
          (2 + math.sin(latitude1) + math.sin(latitude2));
    }

    final areaM2 =
        (sum.abs() * _earthRadius * _earthRadius) / 2;

    return areaM2 / 10000;
  }

  String _buildPolygonGeoJson() {
    final coordinates = _polygonPoints
        .map((point) => [
              point.longitude,
              point.latitude,
            ])
        .toList();

    // GeoJSON exige que le dernier point soit identique
    // au premier pour fermer l'anneau.
    coordinates.add([
      _polygonPoints.first.longitude,
      _polygonPoints.first.latitude,
    ]);

    return jsonEncode({
      'type': 'Polygon',
      'coordinates': [coordinates],
    });
  }

  void _confirmSelection() {
    if (_polygonPoints.isNotEmpty && !isPolygonClosed) {
      _showMessage(
        'Ferme le contour avant de confirmer la parcelle.',
      );
      return;
    }

    final result = ParcelMapResult(
      position: selectedPosition,
      polygonGeoJson:
          isPolygonClosed ? _buildPolygonGeoJson() : null,
      superficieHa:
          isPolygonClosed ? _calculateAreaHa() : null,
    );

    Navigator.pop<ParcelMapResult>(context, result);
  }

  // ------------------------------------------------------------
  // RECHERCHE DE LIEUX
  // ------------------------------------------------------------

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

      final data =
          jsonDecode(response.body) as Map<String, dynamic>;

      final features = data['features'] as List<dynamic>? ?? [];

      final results = <PlaceSuggestion>[];

      for (final feature in features) {
        final properties =
            (feature['properties'] as Map?)
                    ?.cast<String, dynamic>() ??
                <String, dynamic>{};

        final geometry =
            feature['geometry'] as Map<String, dynamic>?;

        final coordinates = geometry?['coordinates'] as List?;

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
                value != null &&
                value.toString().trim().isNotEmpty)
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
        searchError =
            'Impossible de rechercher ce lieu. Vérifie ta connexion.';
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

    if (_mapReady) {
      _mapController.move(place.position, 15);
    }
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

  // ------------------------------------------------------------
  // OUTILS D'AFFICHAGE
  // ------------------------------------------------------------

  void _showMessage(String message) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text(message),
          duration: const Duration(seconds: 2),
        ),
      );
  }

  Widget _buildSearchSuggestions() {
    if (_suggestions.isEmpty) {
      return const SizedBox.shrink();
    }

    return Container(
      margin: const EdgeInsets.only(top: 8),
      constraints: const BoxConstraints(maxHeight: 140),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.grey.shade200),
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: ListView.separated(
          shrinkWrap: true,
          itemCount: _suggestions.length,
          separatorBuilder: (context, index) =>
              const Divider(height: 1),
          itemBuilder: (context, index) {
            final place = _suggestions[index];

            return Material(
              color: Colors.white,
              child: ListTile(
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
              ),
            );
          },
        ),
      ),
    );
  }

  Widget _buildTopPanel() {
    return ConstrainedBox(
      constraints: const BoxConstraints(maxHeight: 260),
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Localisation de la parcelle',
              style: TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.bold,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 5),
            Text(
              isDrawingPolygon
                  ? 'Touche la carte pour ajouter les points du contour.'
                  : 'Recherche un lieu ou touche la carte pour placer le marqueur.',
              style: const TextStyle(
                color: AppTheme.textSecondary,
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 10),

            TextField(
              controller: _searchController,
              onChanged: _onSearchChanged,
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                hintText: 'Village, commune, région...',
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

            _buildSearchSuggestions(),

            if (searchError != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(
                  searchError!,
                  style: const TextStyle(
                    color: Colors.red,
                    fontSize: 12,
                  ),
                ),
              ),

            const SizedBox(height: 10),

            Row(
              children: [
                Expanded(
                  child: SegmentedButton<String>(
                    showSelectedIcon: false,
                    segments: const [
                      ButtonSegment<String>(
                        value: 'position',
                        icon: Icon(Icons.location_on_outlined),
                        label: Text('Position'),
                      ),
                      ButtonSegment<String>(
                        value: 'contour',
                        icon: Icon(Icons.polyline),
                        label: Text('Contour'),
                      ),
                    ],
                    selected: {
                      isDrawingPolygon ? 'contour' : 'position',
                    },
                    onSelectionChanged: (selection) {
                      FocusScope.of(context).unfocus();

                      setState(() {
                        isDrawingPolygon =
                            selection.first == 'contour';
                      });
                    },
                  ),
                ),
                const SizedBox(width: 8),
                SegmentedButton<bool>(
                  showSelectedIcon: false,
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
          ],
        ),
      ),
    );
  }

  Widget _buildPolygonControls() {
    if (!isDrawingPolygon) {
      return const SizedBox.shrink();
    }

    if (isPolygonClosed) {
      return Wrap(
        spacing: 8,
        runSpacing: 6,
        children: [
          OutlinedButton.icon(
            onPressed: _editPolygon,
            icon: const Icon(Icons.edit_outlined),
            label: const Text('Modifier'),
          ),
          OutlinedButton.icon(
            onPressed: _clearPolygon,
            icon: const Icon(Icons.delete_outline),
            label: const Text('Effacer'),
          ),
        ],
      );
    }

    return Wrap(
      spacing: 8,
      runSpacing: 6,
      children: [
        ElevatedButton.icon(
          onPressed:
              _polygonPoints.length >= 3 ? _closePolygon : null,
          icon: const Icon(Icons.check),
          label: const Text('Fermer le contour'),
        ),
        OutlinedButton.icon(
          onPressed:
              _polygonPoints.isNotEmpty ? _removeLastPoint : null,
          icon: const Icon(Icons.undo),
          label: const Text('Annuler le dernier point'),
        ),
        OutlinedButton.icon(
          onPressed:
              _polygonPoints.isNotEmpty ? _clearPolygon : null,
          icon: const Icon(Icons.delete_outline),
          label: const Text('Effacer'),
        ),
      ],
    );
  }

  Widget _buildBottomPanel() {
    final area = _calculateAreaHa();

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(20),
        ),
        boxShadow: [
          BoxShadow(
            color: Color(0x14000000),
            blurRadius: 10,
            offset: Offset(0, -3),
          ),
        ],
      ),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            if (!isDrawingPolygon) ...[
              const Text(
                'Position sélectionnée',
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 5),
              Text(
                'Latitude : ${selectedPosition.latitude.toStringAsFixed(6)}',
                style: const TextStyle(fontSize: 12),
              ),
              Text(
                'Longitude : ${selectedPosition.longitude.toStringAsFixed(6)}',
                style: const TextStyle(fontSize: 12),
              ),
            ] else ...[
              Row(
                children: [
                  const Icon(
                    Icons.polyline,
                    color: AppTheme.primary,
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      isPolygonClosed
                          ? 'Contour fermé'
                          : '${_polygonPoints.length} point(s) ajouté(s)',
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                  ),
                  if (isPolygonClosed)
                    Text(
                      '${area.toStringAsFixed(3)} ha',
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        color: AppTheme.primary,
                      ),
                    ),
                ],
              ),
              const SizedBox(height: 8),
              _buildPolygonControls(),
            ],

            const SizedBox(height: 10),

            SizedBox(
              width: double.infinity,
              height: 48,
              child: ElevatedButton.icon(
                onPressed: _confirmSelection,
                icon: const Icon(Icons.check_circle_outline),
                label: const Text('Confirmer la parcelle'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primary,
                  foregroundColor: Colors.white,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ------------------------------------------------------------
  // CARTE
  // ------------------------------------------------------------

  List<Widget> _buildMapLayers() {
    final layers = <Widget>[
      TileLayer(
        key: ValueKey(isSatellite),
        urlTemplate: isSatellite ? satelliteUrl : osmUrl,
        userAgentPackageName: 'com.example.agri_app',
        maxZoom: 19,
      ),
    ];

    if (isSatellite) {
      layers.add(
        TileLayer(
          urlTemplate: labelsUrl,
          userAgentPackageName: 'com.example.agri_app',
          maxZoom: 19,
        ),
      );
    }

    if (_polygonPoints.length >= 3 && isPolygonClosed) {
      layers.add(
        PolygonLayer(
          polygons: [
            Polygon(
              points: _polygonPoints,
              color: AppTheme.primary.withOpacity(0.20),
              borderColor: AppTheme.primary,
              borderStrokeWidth: 3,
            ),
          ],
        ),
      );
    }

    if (_polygonPoints.length >= 2) {
      layers.add(
        PolylineLayer(
          polylines: [
            Polyline(
              points: isPolygonClosed
                  ? [..._polygonPoints, _polygonPoints.first]
                  : _polygonPoints,
              color: AppTheme.primary,
              strokeWidth: 3,
            ),
          ],
        ),
      );
    }

    final markers = <Marker>[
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
    ];

    for (int i = 0; i < _polygonPoints.length; i++) {
      markers.add(
        Marker(
          point: _polygonPoints[i],
          width: 30,
          height: 30,
          child: Container(
            decoration: BoxDecoration(
              color: Colors.white,
              shape: BoxShape.circle,
              border: Border.all(
                color: AppTheme.primary,
                width: 2,
              ),
            ),
            alignment: Alignment.center,
            child: Text(
              '${i + 1}',
              style: const TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.bold,
                color: AppTheme.primary,
              ),
            ),
          ),
        ),
      );
    }

    layers.add(MarkerLayer(markers: markers));

    layers.add(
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
    );

    return layers;
  }

  @override
  Widget build(BuildContext context) {
    final keyboardVisible =
        MediaQuery.of(context).viewInsets.bottom > 0;

    return Scaffold(
      backgroundColor: AppTheme.background,
      resizeToAvoidBottomInset: true,
      appBar: AppBar(
        title: const Text('Position et contour'),
        backgroundColor: AppTheme.background,
      ),
      body: SafeArea(
        child: Column(
          children: [
            _buildTopPanel(),

            Expanded(
              child: FlutterMap(
                mapController: _mapController,
                options: MapOptions(
                  initialCenter: selectedPosition,
                  initialZoom: 13,
                  onMapReady: () {
                    _mapReady = true;
                  },
                  onTap: (_, point) => _selectPosition(point),
                ),
                children: _buildMapLayers(),
              ),
            ),

            if (!keyboardVisible) _buildBottomPanel(),
          ],
        ),
      ),
    );
  }
}
