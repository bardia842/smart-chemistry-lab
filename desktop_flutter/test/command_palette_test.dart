import 'package:fluent_ui/fluent_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_chemistry_lab_desktop/shell/command_palette.dart';

void main() {
  test('PaletteCommand matches fa and en queries', () {
    final cmd = PaletteCommand(
      titleFa: 'رفتن به آزمایشگاه مجازی',
      titleEn: 'Go to Virtual Lab',
      hintFa: 'بخش برنامه',
      hintEn: 'Application section',
      icon: FluentIcons.test_beaker,
      run: () {},
    );
    expect(cmd.matches('آزمایشگاه'), isTrue);
    expect(cmd.matches('virtual'), isTrue);
    expect(cmd.matches('settings'), isFalse);
    expect(cmd.matches(''), isTrue);
  });

  testWidgets('command palette filters and runs a command', (tester) async {
    var ran = '';
    await tester.pumpWidget(
      FluentApp(
        home: Builder(
          builder: (context) => Button(
            child: const Text('open'),
            onPressed: () => showCommandPalette(
              context,
              fa: false,
              commands: [
                PaletteCommand(
                  titleFa: 'داشبورد',
                  titleEn: 'Go to Dashboard',
                  hintFa: '',
                  hintEn: 'section',
                  icon: FluentIcons.home,
                  run: () => ran = 'dashboard',
                ),
                PaletteCommand(
                  titleFa: 'تنظیمات',
                  titleEn: 'Go to Settings',
                  hintFa: '',
                  hintEn: 'section',
                  icon: FluentIcons.settings,
                  run: () => ran = 'settings',
                ),
              ],
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    expect(find.text('Go to Dashboard'), findsOneWidget);
    await tester.enterText(find.byType(TextBox), 'settings');
    await tester.pumpAndSettle();
    expect(find.text('Go to Dashboard'), findsNothing);
    await tester.tap(find.text('Go to Settings'));
    await tester.pumpAndSettle();
    expect(ran, 'settings');
  });
}
