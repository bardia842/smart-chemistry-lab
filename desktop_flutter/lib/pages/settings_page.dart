import 'package:fluent_ui/fluent_ui.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../app_state.dart';
import '../services/engine_bridge.dart';
import '../strings.dart';

class SettingsPage extends StatefulWidget {
  const SettingsPage({
    super.key,
    required this.bridge,
    required this.appState,
    required this.fa,
  });
  final EngineBridge bridge;
  final AppState appState;
  final bool fa;

  @override
  State<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends State<SettingsPage> {
  late final TextEditingController _urlController;
  late final TextEditingController _modelController;
  late final TextEditingController _keyController;
  String _mode = 'auto';
  String? _pingInfo;
  String? _error;

  bool get fa => widget.fa;

  @override
  void initState() {
    super.initState();
    final ai = widget.appState.ai;
    _mode = ai.mode;
    _urlController = TextEditingController(text: ai.url);
    _modelController = TextEditingController(text: ai.model);
    _keyController = TextEditingController(text: ai.key);
    _ping();
  }

  Future<void> _ping() async {
    try {
      final r = await widget.bridge.call('ping');
      setState(() {
        _pingInfo =
            '${r['engine'] ?? ''} · v${r['version'] ?? ''}\n${r['db_path'] ?? ''}';
        _error = null;
      });
    } catch (e) {
      setState(() {
        _pingInfo = null;
        _error = '$e';
      });
    }
  }

  Future<void> _applyAi() async {
    final ai = AiSettings()
      ..mode = _mode
      ..url = _urlController.text.trim()
      ..model = _modelController.text.trim()
      ..key = _keyController.text.trim();
    widget.appState.setAi(ai);
    try {
      await widget.bridge.call('settings.applyAi', {
        'ai_mode': ai.mode,
        'ai_url': ai.url,
        'ai_key': ai.key,
        'ai_model': ai.model,
      });
      if (!mounted) return;
      displayInfoBar(
        context,
        builder: (context, close) => InfoBar(
          title: Text(tr(fa, 'تنظیمات مدل اعمال شد', 'Model settings applied')),
          severity: InfoBarSeverity.success,
          action: IconButton(
            icon: const Icon(FluentIcons.cancel, size: 12),
            onPressed: close,
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      displayInfoBar(
        context,
        builder: (context, close) => InfoBar(
          title: Text(tr(fa, 'خطا در اعمال تنظیمات', 'Failed to apply settings')),
          content: Text('$e'),
          severity: InfoBarSeverity.error,
          action: IconButton(
            icon: const Icon(FluentIcons.cancel, size: 12),
            onPressed: close,
          ),
        ),
      );
    }
  }

  Future<void> _restartEngine() async {
    setState(() {
      _pingInfo = null;
      _error = null;
    });
    try {
      await widget.bridge.restart();
      await _ping();
    } catch (e) {
      setState(() => _error = '$e');
    }
  }

  @override
  void dispose() {
    _urlController.dispose();
    _modelController.dispose();
    _keyController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = FluentTheme.of(context);
    final mode = widget.appState.themeMode;
    return ScaffoldPage.scrollable(
      header: PageHeader(title: Text(tr(fa, 'تنظیمات', 'Settings'))),
      children: [
        _sectionTitle(tr(fa, 'ظاهر', 'Appearance')),
        Wrap(
          spacing: 16,
          children: [
            RadioButton(
              content: Text(tr(fa, 'روشن', 'Light')),
              checked: mode == ThemeMode.light,
              onChanged: (v) {
                if (v == true) widget.appState.setThemeMode(ThemeMode.light);
              },
            ),
            RadioButton(
              content: Text(tr(fa, 'تیره', 'Dark')),
              checked: mode == ThemeMode.dark,
              onChanged: (v) {
                if (v == true) widget.appState.setThemeMode(ThemeMode.dark);
              },
            ),
            RadioButton(
              content: Text(tr(fa, 'سیستم', 'System')),
              checked: mode == ThemeMode.system,
              onChanged: (v) {
                if (v == true) widget.appState.setThemeMode(ThemeMode.system);
              },
            ),
          ],
        ),
        const SizedBox(height: 10),
        Wrap(
          spacing: 16,
          children: [
            RadioButton(
              content: const Text('فارسی'),
              checked: fa,
              onChanged: (v) {
                if (v == true) widget.appState.setFa(true);
              },
            ),
            RadioButton(
              content: const Text('English'),
              checked: !fa,
              onChanged: (v) {
                if (v == true) widget.appState.setFa(false);
              },
            ),
          ],
        ),
        const SizedBox(height: 22),
        _sectionTitle(tr(fa, 'موتور علمی (Python)', 'Science engine (Python)')),
        Text(
          'Python: ${widget.bridge.pythonPath ?? '—'}\nEngine: ${widget.bridge.enginePath ?? '—'}',
          style: TextStyle(color: theme.resources.textFillColorSecondary, fontSize: 12.5),
        ),
        const SizedBox(height: 8),
        if (_error != null)
          InfoBar(
            title: Text(tr(fa, 'موتور پاسخ نمی‌دهد', 'Engine not responding')),
            content: Text(_error!),
            severity: InfoBarSeverity.error,
          )
        else if (_pingInfo != null)
          InfoBar(
            title: Text(tr(fa, 'موتور متصل است', 'Engine connected')),
            content: Text(_pingInfo!),
            severity: InfoBarSeverity.info,
          )
        else
          const ProgressRing(strokeWidth: 2),
        const SizedBox(height: 10),
        Wrap(
          spacing: 8,
          children: [
            Button(
              onPressed: _ping,
              child: Text(tr(fa, 'تست اتصال', 'Test connection')),
            ),
            Button(
              onPressed: _restartEngine,
              child: Text(tr(fa, 'راه‌اندازی مجدد موتور', 'Restart engine')),
            ),
          ],
        ),
        const SizedBox(height: 22),
        _sectionTitle(tr(fa, 'مدل هوش مصنوعی', 'AI model')),
        Text(
          tr(fa, 'حالت', 'Mode'),
          style: TextStyle(color: theme.resources.textFillColorSecondary),
        ),
        Wrap(
          spacing: 16,
          children: [
            RadioButton(
              content: const Text('auto'),
              checked: _mode == 'auto',
              onChanged: (v) {
                if (v == true) setState(() => _mode = 'auto');
              },
            ),
            RadioButton(
              content: const Text('direct'),
              checked: _mode == 'direct',
              onChanged: (v) {
                if (v == true) setState(() => _mode = 'direct');
              },
            ),
          ],
        ),
        const SizedBox(height: 10),
        _field(tr(fa, 'نشانی API', 'API URL'), _urlController, 'https://…/v1/chat/completions'),
        const SizedBox(height: 10),
        _field(tr(fa, 'مدل', 'Model'), _modelController, 'gpt-4o-mini'),
        const SizedBox(height: 10),
        _field(
          tr(fa, 'کلید API', 'API key'),
          _keyController,
          'sk-…',
          obscure: true,
          icon: LucideIcons.key,
        ),
        const SizedBox(height: 12),
        FilledButton(
          onPressed: _applyAi,
          child: Text(tr(fa, 'اعمال تنظیمات مدل', 'Apply model settings')),
        ),
        const SizedBox(height: 16),
        Text(
          tr(
            fa,
            'کلید فقط داخل فرایند موتور نگه داشته و هنگام شروع برنامه دوباره اعمال می‌شود؛ هیچ‌وقت در کد ذخیره نمی‌شود.',
            'The key is kept in the engine process and re-applied at startup; it is never stored in source code.',
          ),
          style: TextStyle(
            fontSize: 12,
            color: theme.resources.textFillColorTertiary,
          ),
        ),
      ],
    );
  }

  Widget _sectionTitle(String text) => Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Text(
          text,
          style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
        ),
      );

  Widget _field(String label, TextEditingController c, String placeholder,
      {bool obscure = false, IconData? icon}) {
    return SizedBox(
      width: 460,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label),
          const SizedBox(height: 4),
          TextBox(
            controller: c,
            placeholder: placeholder,
            obscureText: obscure,
            prefix: icon == null
                ? null
                : Padding(
                    padding: const EdgeInsetsDirectional.only(start: 8),
                    child: Icon(icon, size: 14),
                  ),
          ),
        ],
      ),
    );
  }
}
