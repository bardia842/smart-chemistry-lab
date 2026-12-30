import 'package:fluent_ui/fluent_ui.dart';

import '../services/engine_bridge.dart';
import '../strings.dart';
import '../widgets/kv_card.dart';

class HistoryPage extends StatefulWidget {
  const HistoryPage({super.key, required this.bridge, required this.fa});
  final EngineBridge bridge;
  final bool fa;

  @override
  State<HistoryPage> createState() => _HistoryPageState();
}

class _HistoryPageState extends State<HistoryPage> {
  List<dynamic> _items = const [];
  String? _error;
  bool _loading = true;

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final r = await widget.bridge.call('history.list');
      setState(() {
        final list = r['experiments'];
        _items = list is List ? list : const [];
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = '$e';
        _loading = false;
      });
    }
  }

  Future<void> _delete(Map<String, dynamic> item) async {
    try {
      await widget.bridge.call('history.delete', {'id': item['id']});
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
        title: Text(tr(fa, 'تاریخچه آزمایش‌ها', 'Experiment History')),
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
            title: Text(tr(fa, 'خطا در خواندن تاریخچه', 'Failed to load history')),
            content: Text(_error!),
            severity: InfoBarSeverity.error,
          )
        else if (_items.isEmpty)
          Text(
            tr(fa, 'هنوز آزمایشی در تاریخچه نیست.', 'No experiments in history yet.'),
            style: TextStyle(color: theme.resources.textFillColorSecondary),
          )
        else
          for (final e in _items)
            if (e is Map<String, dynamic>)
              Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(FluentIcons.history, size: 18),
                      const SizedBox(width: 10),
                      Expanded(
                        child: kvCard(
                          context,
                          asString(e['name'] ?? e['title']),
                          e,
                        ),
                      ),
                      IconButton(
                        icon: const Icon(FluentIcons.delete, size: 15),
                        onPressed: () => _delete(e),
                      ),
                    ],
                  ),
                ),
              ),
      ],
    );
  }
}
