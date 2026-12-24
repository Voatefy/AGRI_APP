import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:agri_app/core/api/agronomy_api_service.dart';

void main() {
  test('sérialise la sélection de culture et les observations', () async {
    late http.Request captured;
    final client = MockClient((request) async {
      captured = request;
      return http.Response(
        jsonEncode({
          'analysis_type': 'general_crop_recommendation',
          'location': {'latitude': -18.9, 'longitude': 47.5},
          'recommendations': [],
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });

    final service = AgronomyApiService(client: client);
    await service.getRecommendations(
      latitude: -18.9,
      longitude: 47.5,
      cropId: 'rice',
      productionSystemId: 'rice_irrigated_lowland',
      farmerObservations: {
        'soil': {
          'soil_ph': {'value': 6, 'unit': 'pH', 'depth': '0-20'},
        },
      },
    );

    final body = jsonDecode(captured.body) as Map<String, dynamic>;
    expect(body['crop_id'], 'rice');
    expect(body['production_system_id'], 'rice_irrigated_lowland');
    expect(body['farmer_observations']['soil']['soil_ph']['value'], 6);
  });

  test('gère un timeout HTTP', () async {
    final client = MockClient((request) async {
      await Future<void>.delayed(const Duration(milliseconds:20));
      return http.Response('{}', 200);
    });

    final service = AgronomyApiService(
      client: client,
      timeout: const Duration(milliseconds:5),
    );

    await expectLater(
      service.getRecommendations(latitude: -18.9, longitude: 47.5),
      throwsA(
        isA<AgronomyApiException>().having(
          (error) => error.message,
          'message',
          'Le serveur ne répond pas dans le délai prévu.',
        ),
      ),
    );
  });

  test('gère une réponse JSON invalide', () async {
    final client = MockClient((request) async {
      return http.Response('réponse non JSON', 200);
    });

    final service = AgronomyApiService(client: client);

    await expectLater(
      service.getRecommendations(latitude: -18.9, longitude: 47.5),
      throwsA(
        isA<AgronomyApiException>().having(
          (error) => error.message,
          'message',
          'Le serveur a retourné une réponse invalide.',
        ),
      ),
    );
  });

  test('gère une exception réseau HTTP', () async {
    final client = MockClient((request) async {
      throw http.ClientException('Connexion refusée');
    });

    final service = AgronomyApiService(client: client);

    await expectLater(
      service.getRecommendations(latitude: -18.9, longitude: 47.5),
      throwsA(
        isA<AgronomyApiException>().having(
          (error) => error.message,
          'message',
          'Impossible de joindre le serveur VOLIKO.',
        ),
      ),
    );
  });

  for (final status in [422, 502, 503]) {
    test('gère la réponse HTTP $status', () async {
      final client = MockClient((request) async {
        return http.Response(
          jsonEncode({'detail': 'Erreur test $status'}),
          status,
          headers: {'content-type': 'application/json'},
        );
      });

      final service = AgronomyApiService(client: client);

      await expectLater(
        service.getRecommendations(latitude: -18.9, longitude: 47.5),
        throwsA(
          isA<AgronomyApiException>().having(
            (error) => error.statusCode,
            'statusCode',
            status,
          ),
        ),
      );
    });
  }
}
