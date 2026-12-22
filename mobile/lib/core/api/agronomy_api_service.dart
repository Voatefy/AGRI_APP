import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'api_config.dart';

class AgronomyApiException implements Exception {
  final int? statusCode;
  final String message;

  const AgronomyApiException(this.message, {this.statusCode});

  @override
  String toString() => message;
}

class AgronomyApiService {
  final http.Client _client;
  final Duration timeout;

  AgronomyApiService({
    http.Client? client,
    this.timeout = const Duration(seconds: 30),
  }) : _client = client ?? http.Client();

  Future<Map<String, dynamic>> getRecommendations({
    required double latitude,
    required double longitude,
    Map<String, Map<String, dynamic>>? farmerObservations,
    String? cropId,
    String? productionSystemId,
  }) async {
    final body = <String, dynamic>{
      'latitude': latitude,
      'longitude': longitude,
      if (farmerObservations != null && farmerObservations.isNotEmpty)
        'farmer_observations': farmerObservations,
      if (cropId case final String id) 'crop_id': id,
      if (productionSystemId case final String id) 'production_system_id': id,
    };

    try {
      final response = await _client
          .post(
            ApiConfig.recommendationsUri(),
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode(body),
          )
          .timeout(timeout);

      Map<String, dynamic>? payload;
      try {
        final decoded = jsonDecode(utf8.decode(response.bodyBytes));
        if (decoded is Map<String, dynamic>) {
          payload = decoded;
        }
      } catch (_) {
        payload = null;
      }

      if (response.statusCode >= 200 && response.statusCode < 300) {
        if (payload == null) {
          throw const AgronomyApiException(
            'Le serveur a retourné une réponse invalide.',
          );
        }
        return payload;
      }

      final detail = payload?['detail'];
      String message = 'Erreur du serveur (${response.statusCode}).';
      if (detail is String && detail.trim().isNotEmpty) {
        message = detail;
      } else if (detail is List && detail.isNotEmpty) {
        message = 'Les données envoyées sont invalides.';
      }

      throw AgronomyApiException(message, statusCode: response.statusCode);
    } on TimeoutException {
      throw const AgronomyApiException(
        'Le serveur ne répond pas dans le délai prévu.',
      );
    } on http.ClientException {
      throw const AgronomyApiException(
        'Impossible de joindre le serveur VOLIKO.',
      );
    }
  }

  void close() => _client.close();
}
