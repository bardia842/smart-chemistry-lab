import 'package:fluent_ui/fluent_ui.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../services/engine_bridge.dart';
import '../strings.dart';
import '../widgets/kv_card.dart';

class MaterialsPage extends StatefulWidget {
  const MaterialsPage({super.key, required this.bridge, required this.fa});
  final EngineBridge bridge;
  final bool fa;

  @override
  State<MaterialsPage> createState() => _MaterialsPageState();
}

class _MaterialsPageState extends State<MaterialsPage> {
  List<dynamic> _materials = const [];
  String? _error;
  bool _loading = true;

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final r = await widget.bridge.call('materials.list');
      setState(() {
        final list = r['materials'];
        _materials = list is List ? list : const [];
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = '$e';
        _loading = false;
      });
    }
  }

  Future<void> _delete(Map<String, dynamic> m) async {
    try {
      await widget.bridge.call('materials.delete', {'id': m['id']});
      await _load();
    } catch (e) {
      if (!mounted) return;
      displayInfoBar(
        context,
        builder: (context, close) => InfoBar(
          title: Text(tr(widget.fa, 'خطا در حذف', 'Delete failed')),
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

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  Widget build(BuildContext context) {
    final fa = widget.fa;
    final theme = FluentTheme.of(context);
    return ScaffoldPage.scrollable(
      header: PageHeader(
        title: Text(tr(fa, 'مواد ذخیره‌شده', 'Saved Chemicals')),
        commandBar: IconButton(
          icon: const Icon(FluentIcons.refresh, size: 16),
          onPressed: _load,
        ),
      ),
      children: [
        if (_loading)
          const Padding(
            padding: EdgeInsets.all(24),
            child: Center(child: ProgressRing()),
          )
        else if (_error != null)
          InfoBar(
            title: Text(tr(fa, 'خطا در خواندن مواد', 'Failed to load chemicals')),
            content: Text(_error!),
            severity: InfoBarSeverity.error,
          )
        else if (_materials.isEmpty)
          Text(
            tr(fa, 'ماده‌ای ذخیره نشده است.', 'No chemicals saved yet.'),
            style: TextStyle(color: theme.resources.textFillColorSecondary),
          )
        else
          for (final m in _materials)
            if (m is Map<String, dynamic>)
              Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(LucideIcons.testTubes, size: 18),
                      const SizedBox(width: 10),
                      Expanded(child: kvCard(context, asString(m['name'] ?? m['title']), m)),
                      IconButton(
                        icon: const Icon(FluentIcons.delete, size: 15),
                        onPressed: () => _delete(m),
                      ),
                    ],
                  ),
                ),
              ),
      ],
    );
  }
}
