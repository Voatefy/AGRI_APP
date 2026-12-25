import 'dart:convert';
import 'dart:async';

import 'package:http/http.dart' as http;

class AgronomyApiException implements Exception {
  final String message;

  const AgronomyApiException(this.message);

  @override
  String toString() => message;
}

class AgronomyApiService {
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );

  final http.Client client;

  AgronomyApiService({http.Client? client}) : client = client ?? http.Client();

  Future<Map<String, dynamic>> getRecommendations({
    required double latitude,
    required double longitude,
    String? cropId,
    Map<String, Map<String, dynamic>>? farmerObservations,
  }) async {
    final uri = Uri.parse('$baseUrl/api/v1/agronomy/recommendations');

    final body = <String, dynamic>{
      'latitude': latitude,
      'longitude': longitude,
      'crop_id': ?cropId,
      'farmer_observations': ?farmerObservations,
    };

    try {
      final response = await client
          .post(
            uri,
            headers: {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: jsonEncode(body),
          )
          .timeout(const Duration(seconds: 90));

      if (response.statusCode != 200) {
        String message = 'Erreur du serveur (${response.statusCode}).';
        try {
          final data = jsonDecode(utf8.decode(response.bodyBytes));
          if (data is Map && data['detail'] is String) {
            message = data['detail'] as String;
          }
        } on FormatException {
          // Conserver le message HTTP.
        }
        throw AgronomyApiException(message);
      }

      final data = jsonDecode(utf8.decode(response.bodyBytes));
      if (data is! Map<String, dynamic> ||
          data['summary'] is! Map ||
          data['recommendations'] is! List ||
          data['crop_evaluations'] is! List) {
        throw const AgronomyApiException('La réponse du serveur est invalide.');
      }
      return data;
    } on TimeoutException {
      throw const AgronomyApiException(
        'Le serveur met trop de temps à répondre. Réessayez.',
      );
    } on http.ClientException {
      throw const AgronomyApiException(
        'Impossible de joindre le serveur VOLIKO.',
      );
    } on FormatException {
      throw const AgronomyApiException('La réponse du serveur est illisible.');
    }
  }

  void close() => client.close();
}
