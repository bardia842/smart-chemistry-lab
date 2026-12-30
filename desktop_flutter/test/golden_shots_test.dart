@Tags(['golden'])
// Golden-render screenshots of the real AssistantPage widgets.
// Run with: flutter test test/golden_shots_test.dart --update-goldens
// Writes PNGs to test/goldens/ (also enforced in CI via flutter test).
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:fluent_ui/fluent_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_chemistry_lab_desktop/pages/assistant_page.dart';
import 'package:smart_chemistry_lab_desktop/services/app_data.dart';
import 'package:smart_chemistry_lab_desktop/services/engine_bridge.dart';

final _accent = AccentColor.swatch(const {
  'lightest': Color(0xFFE6F7F3),
  'lighter': Color(0xFFB3E9DC),
  'light': Color(0xFF4DBFA9),
  'normal': Color(0xFF0D9488),
  'dark': Color(0xFF0B7A70),
  'darker': Color(0xFF096158),
  'darkest': Color(0xFF074A44),
});

class _FakeBridge extends EngineBridge {
  @override
  Future<Map<String, dynamic>> call(
    String method, [
    Map<String, dynamic> params = const {},
    Duration timeout = const Duration(seconds: 30),
  ]) async {
    if (method == 'lab.state') {
      return {
        'state': {
          'acid_name': 'Hydrochloric acid',
          'base_name': 'Sodium hydroxide',
          'ph': 1.0,
          'added_ml': 0.0,
        },
        'curve': {'equivalence_ml': 25.0},
      };
    }
    return {};
  }

  @override
  AiStreamSession askStream(String question, {String activePage = 'assistant'}) {
    return AiStreamSession(
      const Stream<String>.empty(),
      Future<Map<String, dynamic>>.value({'ok': true, 'markdown': ''}),
    );
  }
}

String _seedData() {
  final now = DateTime.now().toIso8601String();
  final data = {
    'sessions': [
      {'id': 's1', 'title': 'تیتراسیون HCl و NaOH', 'createdAt': now},
    ],
    'messages': {
      's1': [
        {
          'id': 'm1',
          'role': 'user',
          'content': 'اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم pH چقدر می‌شود؟',
          'time': now,
        },
        {
          'id': 'm2',
          'role': 'assistant',
          'content':
              'بر اساس داده موتور علمی آزمایشگاه:\n\nحجم باز افزوده ۲٫۰ میلی‌لیتر → pH ۱٫۰۷۰\nحجم باز افزوده ۴٫۰ میلی‌لیتر → pH ۱٫۱۴۰\n\nنقطه هم‌ارزی در ۲۵ mL است؛ ۲۱ میلی‌لیتر دیگر تا هم‌ارزی فاصله است.\n\n```scl-actions\n{"actions":[{"type":"predict_ph","extra_ml":2.0}]}\n```',
          'time': now,
        },
      ],
    },
    'activeSessionId': 's1',
  };
  return jsonEncode(data);
}

Future<void> _writeStore(WidgetTester tester, String contents) async {
  await tester.runAsync(() async {
    final f = File('${appDataDir().path}/assistant_chats.json');
    for (var i = 0; i < 12; i++) {
      try {
        f.writeAsStringSync(contents);
        return;
      } catch (_) {
        await Future<void>.delayed(const Duration(milliseconds: 200));
      }
    }
    f.writeAsStringSync(contents);
  });
}

Widget _harness(Brightness brightness) {
  return FluentApp(
    debugShowCheckedModeBanner: false,
    theme: FluentThemeData(
      brightness: brightness,
      accentColor: _accent,
      fontFamily: 'Vazirmatn',
    ),
    home: Builder(
      builder: (context) => Container(
        color: FluentTheme.of(context).resources.solidBackgroundFillColorBase,
        child: Directionality(
          textDirection: TextDirection.rtl,
          child: AssistantPage(
            bridge: _FakeBridge(),
            fa: true,
            goToSettings: () {},
            goToLab: () {},
          ),
        ),
      ),
    ),
  );
}

/// In widget tests, pubspec fonts are NOT auto-loaded — without this the
/// golden renders Persian text as tofu boxes. Load the bundled TTFs.
Future<void> _loadFonts() async {
  Future<ByteData> bytes(String path) async =>
      ByteData.view(File(path).readAsBytesSync().buffer);

  final loader = ui.FontLoader('Vazirmatn')
    ..addFont(bytes('assets/fonts/Vazirmatn-Regular.ttf'));
  await loader.load();

  final bold = ui.FontLoader('Vazirmatn')
    ..addFont(bytes('assets/fonts/Vazirmatn-Bold.ttf'));
  await bold.load();
}

Future<void> _pump(WidgetTester tester, Brightness b) async {
  tester.view.physicalSize = const Size(1400, 900);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(_harness(b));
  await tester.runAsync(() async {
    await Future<void>.delayed(const Duration(milliseconds: 600));
  });
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 300));
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(_loadFonts);

  testWidgets('assistant dark with messages', (tester) async {
    await _writeStore(tester, _seedData());
    await _pump(tester, Brightness.dark);
    await expectLater(
      find.byType(AssistantPage),
      matchesGoldenFile('goldens/assistant_dark.png'),
    );
  });

  testWidgets('assistant light with messages', (tester) async {
    await _writeStore(tester, _seedData());
    await _pump(tester, Brightness.light);
    await expectLater(
      find.byType(AssistantPage),
      matchesGoldenFile('goldens/assistant_light.png'),
    );
  });

  testWidgets('assistant empty state', (tester) async {
    await _writeStore(tester, '{"sessions":[],"messages":{}}');
    await _pump(tester, Brightness.dark);
    await expectLater(
      find.byType(AssistantPage),
      matchesGoldenFile('goldens/assistant_empty.png'),
    );
  });
}
