// ignore_for_file: deprecated_member_use
// Legacy window_manager API is used deliberately (see docs/FLUTTER_DESKTOP_COMPONENTS.md).
import 'dart:io';

import 'package:fluent_ui/fluent_ui.dart';
import 'package:flutter_acrylic/flutter_acrylic.dart' as acrylic;
import 'package:window_manager/window_manager.dart';

import 'app_state.dart';
import 'services/engine_bridge.dart';
import 'shell/app_shell.dart';

/// Brand accent (teal) as a Fluent AccentColor swatch.
final AccentColor brandAccent = AccentColor.swatch(const {
  'lightest': Color(0xFFE6F7F3),
  'lighter': Color(0xFFB3E9DC),
  'light': Color(0xFF4DBFA9),
  'normal': Color(0xFF0D9488),
  'dark': Color(0xFF0B7A70),
  'darker': Color(0xFF096158),
  'darkest': Color(0xFF074A44),
});

bool get _isDesktop =>
    Platform.isWindows || Platform.isLinux || Platform.isMacOS;

Future<void> _applyWindowEffect(bool dark) async {
  if (!Platform.isWindows && !Platform.isMacOS) return;
  try {
    await acrylic.Window.setEffect(
      effect: acrylic.WindowEffect.mica,
      dark: dark,
    );
  } catch (_) {
    // Mica is a progressive enhancement; solid theme colors still apply.
  }
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  if (_isDesktop) {
    try {
      await acrylic.Window.initialize();
      if (Platform.isWindows) {
        await acrylic.Window.hideWindowControls();
      }
    } catch (_) {
      // Non-fatal: the shell still renders with solid Fluent colors.
    }
    await WindowManager.instance.ensureInitialized();
    windowManager.waitUntilReadyToShow().then((_) async {
      await windowManager.setTitleBarStyle(
        TitleBarStyle.hidden,
        windowButtonVisibility: false,
      );
      await windowManager.setMinimumSize(const Size(1080, 680));
      await windowManager.show();
      await windowManager.setPreventClose(true);
      await _applyWindowEffect(true);
    });
  }

  final bridge = EngineBridge();
  runApp(SmartChemistryLabApp(bridge: bridge));
}

class SmartChemistryLabApp extends StatefulWidget {
  const SmartChemistryLabApp({super.key, required this.bridge});
  final EngineBridge bridge;

  @override
  State<SmartChemistryLabApp> createState() => _SmartChemistryLabAppState();
}

class _SmartChemistryLabAppState extends State<SmartChemistryLabApp> {
  final AppState _appState = AppState();

  @override
  void initState() {
    super.initState();
    _appState.load();
    _appState.addListener(_onStateChanged);
  }

  void _onStateChanged() {
    final dark = _appState.themeMode != ThemeMode.light;
    _applyWindowEffect(dark);
  }

  @override
  void dispose() {
    _appState.removeListener(_onStateChanged);
    _appState.dispose();
    widget.bridge.stop();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: _appState,
      builder: (context, _) {
        return FluentApp(
          title: 'Smart Chemistry Lab',
          debugShowCheckedModeBanner: false,
          themeMode: _appState.themeMode,
          theme: FluentThemeData(
            brightness: Brightness.light,
            accentColor: brandAccent,
            fontFamily: 'Vazirmatn',
          ),
          darkTheme: FluentThemeData(
            brightness: Brightness.dark,
            accentColor: brandAccent,
            fontFamily: 'Vazirmatn',
          ),
          home: Directionality(
            textDirection: _appState.fa ? TextDirection.rtl : TextDirection.ltr,
            child: AppShell(bridge: widget.bridge, appState: _appState),
          ),
        );
      },
    );
  }
}
