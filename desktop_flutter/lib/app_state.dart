import 'dart:convert';
import 'dart:io';

import 'package:fluent_ui/fluent_ui.dart';

import 'services/app_data.dart';

/// Persisted AI settings (re-applied to the engine process on startup).
class AiSettings {
  AiSettings();

  String mode = 'auto'; // auto | direct (mirrors the Python engine)
  String url = '';
  String model = '';
  String key = '';

  Map<String, dynamic> toJson() => {
        'mode': mode,
        'url': url,
        'model': model,
        'key': key,
      };

  factory AiSettings.fromJson(Map<String, dynamic> j) => AiSettings()
    ..mode = (j['mode'] as String?) ?? 'auto'
    ..url = (j['url'] as String?) ?? ''
    ..model = (j['model'] as String?) ?? ''
    ..key = (j['key'] as String?) ?? '';
}

/// Global shell state: theme mode, language, persisted AI settings.
class AppState extends ChangeNotifier {
  ThemeMode themeMode = ThemeMode.dark;
  bool fa = true;
  AiSettings ai = AiSettings();
  bool _loaded = false;

  Future<void> load() async {
    if (_loaded) return;
    _loaded = true;
    try {
      final file = File('${appDataDir().path}/ui_settings.json');
      if (await file.exists()) {
        final j = jsonDecode(await file.readAsString()) as Map<String, dynamic>;
        final mode = j['themeMode'] as String?;
        themeMode = switch (mode) {
          'light' => ThemeMode.light,
          'system' => ThemeMode.system,
          _ => ThemeMode.dark,
        };
        fa = j['fa'] as bool? ?? true;
        final aiJson = j['ai'];
        if (aiJson is Map<String, dynamic>) ai = AiSettings.fromJson(aiJson);
      }
    } catch (_) {
      // Corrupt/missing settings must never block startup.
    }
    notifyListeners();
  }

  Future<void> save() async {
    try {
      final file = File('${appDataDir().path}/ui_settings.json');
      await file.writeAsString(jsonEncode({
        'themeMode': themeMode.name,
        'fa': fa,
        'ai': ai.toJson(),
      }));
    } catch (_) {
      // Best-effort persistence.
    }
  }

  void setThemeMode(ThemeMode mode) {
    themeMode = mode;
    notifyListeners();
    save();
  }

  void toggleDarkLight() {
    themeMode = themeMode == ThemeMode.dark ? ThemeMode.light : ThemeMode.dark;
    notifyListeners();
    save();
  }

  void setFa(bool value) {
    fa = value;
    notifyListeners();
    save();
  }

  void setAi(AiSettings value) {
    ai = value;
    notifyListeners();
    save();
  }
}
