import 'package:fluent_ui/fluent_ui.dart';

import '../services/engine_bridge.dart';
import '../strings.dart';
import '../widgets/kv_card.dart';

class DashboardPage extends StatefulWidget {
  const DashboardPage({super.key, required this.bridge, required this.fa, required this.goTo});
  final EngineBridge bridge;
  final bool fa;
  final void Function(int index) goTo;

  @override
  State<DashboardPage> createState() => _DashboardPageState();
}

class _DashboardPageState extends State<DashboardPage> {
  Map<String, dynamic>? _data;
  List<dynamic> _experiments = const [];
  String? _error;
  bool _loading = true;

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await widget.bridge.call('dashboard');
      final history = await widget.bridge.call('history.list');
      setState(() {
        _data = data;
        final exps = history['experiments'];
        _experiments = exps is List ? exps.take(6).toList() : const [];
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = '$e';
        _loading = false;
      });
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
    if (_loading) {
      return const Center(child: ProgressRing());
    }
    if (_error != null) {
      return ScaffoldPage(
        header: PageHeader(title: Text(tr(fa, 'داشبورد', 'Dashboard'))),
        content: Padding(
          padding: const EdgeInsets.all(20),
          child: InfoBar(
            title: Text(tr(fa, 'موتور علمی در دسترس نیست', 'Science engine unavailable')),
            content: Text(_error!),
            severity: InfoBarSeverity.error,
            action: IconButton(
              icon: const Icon(FluentIcons.refresh, size: 14),
              onPressed: _load,
            ),
          ),
        ),
      );
    }
    final data = _data ?? const {};
    return ScaffoldPage.scrollable(
      header: PageHeader(
        title: Text(tr(fa, 'داشبورد', 'Dashboard')),
        commandBar: IconButton(
          icon: const Icon(FluentIcons.refresh, size: 16),
          onPressed: _load,
        ),
      ),
      children: [
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            _statCard(
              context,
              tr(fa, 'مواد ذخیره‌شده', 'Saved chemicals'),
              '${data['materials_count'] ?? 0}',
              () => widget.goTo(3),
            ),
            _statCard(
              context,
              tr(fa, 'آزمایشگاه مجازی', 'Virtual Lab'),
              'pH ${asDouble((data['state'] as Map?)?['ph'])?.toStringAsFixed(3) ?? '—'}',
              () => widget.goTo(kLabIndex),
            ),
            _statCard(
              context,
              tr(fa, 'دستیار هوشمند', 'AI Assistant'),
              tr(fa, 'پرسش از موتور علمی', 'Ask the engine'),
              () => widget.goTo(kAssistantIndex),
            ),
          ],
        ),
        const SizedBox(height: 16),
        Text(
          tr(fa, 'آزمایش‌های اخیر', 'Recent experiments'),
          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        if (_experiments.isEmpty)
          Text(
            tr(fa, 'هنوز آزمایشی ذخیره نشده است.', 'No saved experiments yet.'),
            style: TextStyle(color: theme.resources.textFillColorSecondary),
          )
        else
          for (final e in _experiments)
            if (e is Map<String, dynamic>)
              Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: ListTile(
                  leading: const Icon(FluentIcons.history, size: 18),
                  title: Text(asString(e['name'])),
                  subtitle: Text(
                    '${asString(e['acid_name'])} · ${asString(e['created_at'], '')} · pH ${asDouble(e['last_ph'])?.toStringAsFixed(3) ?? '—'}',
                  ),
                ),
              ),
      ],
    );
  }

  Widget _statCard(BuildContext context, String label, String value, VoidCallback onTap) {
    final theme = FluentTheme.of(context);
    return SizedBox(
      width: 230,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: TextStyle(
                  fontSize: 13,
                  color: theme.resources.textFillColorSecondary,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                value,
                style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 8),
              FilledButton(
                onPressed: onTap,
                child: Text(tr(widget.fa, 'باز کردن', 'Open')),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
