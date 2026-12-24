class ApiConfig {
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );

  static Uri collectionsUri() {
    return Uri.parse('$baseUrl/api/v1/agronomy/collections');
  }

  static Uri recommendationsUri() {
    return Uri.parse('$baseUrl/api/v1/agronomy/recommendations');
  }
}
