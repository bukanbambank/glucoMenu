import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:mobile/core/app_theme.dart';
import 'package:mobile/providers/auth_provider.dart';
import 'package:mobile/providers/dashboard_provider.dart';
import 'package:mobile/providers/history_provider.dart';
import 'package:mobile/providers/profile_provider.dart';
import 'package:mobile/providers/recommendation_provider.dart';
import 'package:mobile/screens/s1_auth_screen.dart';
import 'package:mobile/screens/s2_profile_screen.dart';
import 'package:mobile/screens/s5_detail_screen.dart';
import 'package:mobile/screens/s6_imt_calculator_screen.dart';
import 'package:mobile/widgets/app_components.dart';

Widget _wrapWithProviders(Widget child, {double textScale = 1.0}) {
  return MultiProvider(
    providers: [
      ChangeNotifierProvider(create: (_) => AuthProvider()),
      ChangeNotifierProvider(create: (_) => ProfileProvider()),
      ChangeNotifierProvider(create: (_) => DashboardProvider()),
      ChangeNotifierProvider(create: (_) => RecommendationProvider()),
      ChangeNotifierProvider(create: (_) => HistoryProvider()),
    ],
    child: MaterialApp(
      theme: AppTheme.lightTheme,
      builder: (context, w) => MediaQuery(
        data: MediaQuery.of(context).copyWith(
          textScaler: TextScaler.linear(textScale),
        ),
        child: w!,
      ),
      home: child,
    ),
  );
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets('S1 AuthScreen meets a11y guidelines and handles 1.5x text scale',
      (tester) async {
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);

    final handle = tester.ensureSemantics();
    await tester.pumpWidget(_wrapWithProviders(const AuthScreen(), textScale: 1.5));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  testWidgets('S2 ProfileScreen renders without overflow at 1.5x text scale',
      (tester) async {
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);

    final handle = tester.ensureSemantics();
    await tester.pumpWidget(_wrapWithProviders(const ProfileScreen(), textScale: 1.5));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    handle.dispose();
  });

  testWidgets('S6 ImtCalculatorScreen renders cleanly at 1.5x text scale',
      (tester) async {
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);

    final handle = tester.ensureSemantics();
    await tester.pumpWidget(
      _wrapWithProviders(const ImtCalculatorScreen(), textScale: 1.5),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    handle.dispose();
  });

  testWidgets('Core visual components scale cleanly at 1.5x without overflow',
      (tester) async {
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);

    final handle = tester.ensureSemantics();
    await tester.pumpWidget(
      _wrapWithProviders(
        const Scaffold(
          body: SingleChildScrollView(
            padding: EdgeInsets.all(20),
            child: Column(
              children: [
                CalorieRing(
                  progress: 0.72,
                  remaining: 540,
                  consumed: 1380,
                  target: 1920,
                ),
                SizedBox(height: 16),
                ImtScaleBar(imt: 24.2),
                SizedBox(height: 16),
                DisclaimerBanner(),
              ],
            ),
          ),
        ),
        textScale: 1.5,
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  testWidgets(
      'S5 DetailScreen shows qualitative URT (OQ-6) and handles 1.5x text scale',
      (tester) async {
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);

    final mockSlot = <String, dynamic>{
      'slot_name': 'makan_siang',
      'slot_energi': 510.0,
      'slot_karbohidrat': 72.5,
      'slot_protein': 21.0,
      'slot_lemak': 12.5,
      'slot_serat': 8.2,
      'slot_natrium': 320.0,
      'slot_explanation':
          'Menu Makan Siang ini sesuai pedoman Kemenkes RI untuk menjaga kestabilan gula darah.',
      'items': [
        {
          'nama_bahan': 'Nasi Beras Merah',
          'kategori_menu': 'makanan_pokok',
          'portion_display': '1 piring sedang',
          'portion_gram': 150,
        },
        {
          'nama_bahan': 'Ikan Kembung Kukus',
          'kategori_menu': 'sumber_protein',
          'portion_display': '1 potong sedang',
          'portion_gram': 80,
        },
      ],
    };

    final handle = tester.ensureSemantics();
    await tester.pumpWidget(
      _wrapWithProviders(
        DetailScreen(slotData: mockSlot, recId: 1),
        textScale: 1.5,
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('Makan Siang'), findsOneWidget);
    expect(find.text('1 piring sedang'), findsOneWidget);
    expect(find.text('150 g'), findsNothing);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    handle.dispose();
  });
}
