import 'package:flutter_test/flutter_test.dart';
import 'package:agri_app/app.dart';

void main() {
  testWidgets('Agri App démarre correctement', (WidgetTester tester) async {
    await tester.pumpWidget(const AgriApp());

    expect(find.text('Bienvenue sur Agri App'), findsOneWidget);
  });
}
