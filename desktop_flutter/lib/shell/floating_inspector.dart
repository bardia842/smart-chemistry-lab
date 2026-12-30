import 'package:fluent_ui/fluent_ui.dart';

import '../services/engine_bridge.dart';
import '../strings.dart';
import '../widgets/kv_card.dart';

/// Draggable, resizable floating inspector panel (desktop workspace
/// affordance). Shows live engine/lab values fetched from the Python
/// engine; it never invents numbers — missing data renders as '—'.
class FloatingInspector extends StatefulWidget {
  const FloatingInspector({
    super.key,
    required this.bridge,
    required this.fa,
    required this.engineStatus,
    required this.onClose,
  });

  final EngineBridge bridge;
  final bool fa;
  final String engineStatus;
  final VoidCallback onClose;

  @override
  State<FloatingInspector> createState() => _FloatingInspectorState();
}

class _FloatingInspectorState extends State<FloatingInspector> {
  Offset _offset = const Offset(24, 72);
  Size _size = const Size(300, 300);
  Map<String, dynamic>? _state;
  String? _error;
  bool _loading = false;

  Future<void> _refresh() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final r = await widget.bridge.call('lab.state');
      if (!mounted) return;
      setState(() {
        _state = (r['state'] as Map?)?.cast<String, dynamic>();
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = '$e';
        _loading = false;
      });
    }
  }

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  @override
  Widget build(BuildContext context) {
    final theme = FluentTheme.of(context);
    final fa = widget.fa;
    final s = _state ?? const {};
    final ph = asDouble(s['ph']);
    final added = asDouble(s['added_ml']);
    final eq = asDouble(s['equivalence_ml']);
    final temp = asDouble(s['temperature_c']);

    return Positioned(
      left: _offset.dx,
      top: _offset.dy,
      width: _size.width,
      height: _size.height,
      child: Card(
        padding: EdgeInsets.zero,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            GestureDetector(
              behavior: HitTestBehavior.opaque,
              onPanUpdate: (d) => setState(() => _offset += d.delta),
              child: Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: theme.resources.controlFillColorSecondary,
                  borderRadius:
                      const BorderRadius.vertical(top: Radius.circular(8)),
                ),
                child: Row(
                  children: [
                    const Icon(FluentIcons.gripper_dots_vertical, size: 12),
                    const SizedBox(width: 6),
                    Expanded(
                      child: Text(
                        tr(fa, 'بازرس آزمایش', 'Experiment Inspector'),
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                    IconButton(
                      icon: const Icon(FluentIcons.refresh, size: 12),
                      onPressed: _loading ? null : _refresh,
                    ),
                    IconButton(
                      icon: const Icon(FluentIcons.chrome_close, size: 12),
                      onPressed: widget.onClose,
                    ),
                  ],
                ),
              ),
            ),
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _row(context, tr(fa, 'موتور', 'Engine'),
                        widget.engineStatus.isEmpty ? '—' : widget.engineStatus),
                    _row(context, tr(fa, 'اسید', 'Acid'), asString(s['acid_name'])),
                    _row(context, tr(fa, 'باز', 'Base'), asString(s['base_name'])),
                    _row(context, 'pH', ph?.toStringAsFixed(3) ?? '—'),
                    _row(context, tr(fa, 'باز افزوده‌شده', 'Base added'),
                        added != null ? '${added.toStringAsFixed(2)} mL' : '—'),
                    _row(context, tr(fa, 'نقطه هم‌ارزی', 'Equivalence'),
                        eq != null ? '${eq.toStringAsFixed(2)} mL' : '—'),
                    _row(context, tr(fa, 'دما', 'Temperature'),
                        temp != null ? '${temp.toStringAsFixed(1)} °C' : '—'),
                    if (_loading) ...[
                      const SizedBox(height: 8),
                      const ProgressRing(),
                    ],
                    if (_error != null) ...[
                      const SizedBox(height: 8),
                      Text(_error!,
                          style: TextStyle(
                              color: theme.resources.systemFillColorCritical)),
                    ],
                  ],
                ),
              ),
            ),
            Align(
              alignment: AlignmentDirectional.bottomEnd,
              child: GestureDetector(
                behavior: HitTestBehavior.opaque,
                onPanUpdate: (d) => setState(() {
                  _size = Size(
                    (_size.width + d.delta.dx).clamp(240, 560),
                    (_size.height + d.delta.dy).clamp(220, 640),
                  );
                }),
                child: const Padding(
                  padding: EdgeInsets.all(6),
                  child: Icon(FluentIcons.resize_mouse_medium, size: 12),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _row(BuildContext context, String label, String value) {
    final theme = FluentTheme.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        children: [
          SizedBox(
            width: 110,
            child: Text(label,
                style: TextStyle(
                    fontSize: 12,
                    color: theme.resources.textFillColorSecondary)),
          ),
          Expanded(
            child: Text(value,
                style: const TextStyle(
                    fontSize: 13, fontWeight: FontWeight.w600)),
          ),
        ],
      ),
    );
  }
}
