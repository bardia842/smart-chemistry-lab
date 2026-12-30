import 'package:fluent_ui/fluent_ui.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../services/engine_bridge.dart';
import '../strings.dart';
import '../widgets/kv_card.dart';

/// Virtual titration lab bound to the Python engine (lab.state / lab.addBase /
/// lab.equivalence / lab.phAt …). All pH values come from the engine.
class LabPage extends StatefulWidget {
  const LabPage({super.key, required this.bridge, required this.fa});
  final EngineBridge bridge;
  final bool fa;

  @override
  State<LabPage> createState() => _LabPageState();
}

class _LabPageState extends State<LabPage> {
  Map<String, dynamic>? _state;
  Map<String, dynamic>? _curve;
  String? _error;
  bool _loading = true;
  final TextEditingController _volumeController = TextEditingController(text: '2');
  String? _prediction;

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final r = await widget.bridge.call('lab.state');
      setState(() {
        _state = (r['state'] as Map?)?.cast<String, dynamic>();
        _curve = (r['curve'] as Map?)?.cast<String, dynamic>();
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = '$e';
        _loading = false;
      });
    }
  }

  Future<void> _run(Future<Map<String, dynamic>> Function() action) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final r = await action();
      setState(() {
        _state = (r['state'] as Map?)?.cast<String, dynamic>() ?? _state;
        _curve = (r['curve'] as Map?)?.cast<String, dynamic>() ?? _curve;
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = '$e';
        _loading = false;
      });
      if (mounted) {
        displayInfoBar(
          context,
          builder: (context, close) => InfoBar(
            title: Text(tr(widget.fa, 'خطا در موتور', 'Engine error')),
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
  }

  Future<void> _predict() async {
    final v = double.tryParse(_volumeController.text.trim());
    if (v == null) return;
    try {
      final r = await widget.bridge.call('lab.phAt', {'volume_ml': v});
      setState(() {
        _prediction =
            '${tr(widget.fa, 'حجم', 'Volume')} ${asDouble(r['volume_ml'])?.toStringAsFixed(2) ?? v} mL → pH ${asDouble(r['ph'])?.toStringAsFixed(3) ?? '—'}';
      });
    } catch (e) {
      setState(() => _prediction = '$e');
    }
  }

  @override
  void dispose() {
    _volumeController.dispose();
    super.dispose();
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
    final state = _state ?? const {};
    final acid = asString(state['acid_name']);
    final base = asString(state['base_name']);
    final ph = asDouble(state['ph']);
    final added = asDouble(state['added_ml']);
    final eq = asDouble(_curve?['equivalence_ml'] ?? state['equivalence_ml']);
    final remaining = (eq != null && added != null) ? (eq - added) : null;

    return ScaffoldPage.scrollable(
      header: PageHeader(
        title: Text(tr(fa, 'آزمایشگاه مجازی', 'Virtual Lab')),
        commandBar: IconButton(
          icon: const Icon(FluentIcons.refresh, size: 16),
          onPressed: _load,
        ),
      ),
      children: [
        if (_error != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: InfoBar(
              title: Text(tr(fa, 'خطا در خواندن وضعیت آزمایشگاه', 'Failed to read lab state')),
              content: Text(_error!),
              severity: InfoBarSeverity.error,
            ),
          ),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Wrap(
              spacing: 28,
              runSpacing: 12,
              children: [
                _metric(context, tr(fa, 'اسید', 'Acid'), acid),
                _metric(context, tr(fa, 'باز', 'Base'), base),
                _metric(
                  context,
                  'pH',
                  ph?.toStringAsFixed(3) ?? '—',
                  big: true,
                ),
                _metric(
                  context,
                  tr(fa, 'باز افزوده‌شده', 'Base added'),
                  added != null ? '${added.toStringAsFixed(2)} mL' : '—',
                ),
                _metric(
                  context,
                  tr(fa, 'نقطه هم‌ارزی', 'Equivalence'),
                  eq != null ? '${eq.toStringAsFixed(2)} mL' : '—',
                ),
                if (remaining != null)
                  _metric(
                    context,
                    tr(fa, 'تا هم‌ارزی', 'To equivalence'),
                    '${remaining.toStringAsFixed(2)} mL',
                  ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 14),
        Text(
          tr(fa, 'افزودن باز', 'Add base'),
          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            FilledButton(
              onPressed: _loading
                  ? null
                  : () => _run(() => widget.bridge.call('lab.addBase', {'volume_ml': 1})),
              child: Text(tr(fa, 'افزودن ۱ mL', 'Add 1 mL')),
            ),
            Button(
              onPressed: _loading
                  ? null
                  : () => _run(() => widget.bridge.call('lab.addBase', {'volume_ml': 5})),
              child: Text(tr(fa, 'افزودن ۵ mL', 'Add 5 mL')),
            ),
            Button(
              onPressed: _loading
                  ? null
                  : () => _run(() => widget.bridge.call('lab.equivalence')),
              child: Text(tr(fa, 'تا نقطه هم‌ارزی', 'To equivalence')),
            ),
            Button(
              onPressed: _loading
                  ? null
                  : () => _run(() => widget.bridge.call('lab.fillBurette')),
              child: Text(tr(fa, 'پر کردن بورت', 'Refill burette')),
            ),
            Button(
              onPressed: _loading
                  ? null
                  : () => _run(() => widget.bridge.call('lab.reset')),
              child: Text(tr(fa, 'آزمایش جدید', 'New experiment')),
            ),
          ],
        ),
        const SizedBox(height: 18),
        Text(
          tr(fa, 'پیش‌بینی pH (بدون تغییر آزمایش)', 'Predict pH (non-destructive)'),
          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        Row(
          children: [
            SizedBox(
              width: 160,
              child: TextBox(
                controller: _volumeController,
                placeholder: 'mL',
                prefix: const Padding(
                  padding: EdgeInsetsDirectional.only(start: 8),
                  child: Icon(LucideIcons.flaskConical, size: 14),
                ),
              ),
            ),
            const SizedBox(width: 8),
            Button(
              onPressed: _predict,
              child: Text(tr(fa, 'محاسبه', 'Calculate')),
            ),
            if (_prediction != null) ...[
              const SizedBox(width: 12),
              Text(
                _prediction!,
                style: TextStyle(color: theme.resources.textFillColorSecondary),
              ),
            ],
          ],
        ),
        if (_loading) ...[
          const SizedBox(height: 14),
          const ProgressRing(),
        ],
      ],
    );
  }

  Widget _metric(BuildContext context, String label, String value, {bool big = false}) {
    final theme = FluentTheme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: TextStyle(fontSize: 12, color: theme.resources.textFillColorSecondary),
        ),
        const SizedBox(height: 2),
        Text(
          value,
          style: TextStyle(
            fontSize: big ? 26 : 16,
            fontWeight: FontWeight.w600,
            fontFamily: 'Consolas',
          ),
        ),
      ],
    );
  }
}
