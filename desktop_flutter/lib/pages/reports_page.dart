import 'dart:io';

import 'package:fluent_ui/fluent_ui.dart';

import '../services/app_data.dart';
import '../services/engine_bridge.dart';
import '../strings.dart';

class ReportsPage extends StatefulWidget {
  const ReportsPage({super.key, required this.bridge, required this.fa});
  final EngineBridge bridge;
  final bool fa;

  @override
  State<ReportsPage> createState() => _ReportsPageState();
}

class _ReportsPageState extends State<ReportsPage> {
  String _kind = 'json';
  late final TextEditingController _pathController;

  String _defaultPath(String kind) {
    final dir = Directory('${appDataDir().path}/exports');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    final ext = switch (kind) {
      'csv' => 'csv',
      'excel' => 'xlsx',
      _ => 'json',
    };
    return '${dir.path}${Platform.pathSeparator}lab-report.$ext';
  }

  void _notify(String title, String? content, InfoBarSeverity severity) {
    if (!mounted) return;
    displayInfoBar(
      context,
      builder: (context, close) => InfoBar(
        title: Text(title),
        content: content == null ? null : Text(content),
        severity: severity,
        action: IconButton(
          icon: const Icon(FluentIcons.cancel, size: 12),
          onPressed: close,
        ),
      ),
    );
  }

  Future<void> _export() async {
    final path = _pathController.text.trim();
    if (path.isEmpty) return;
    try {
      await widget.bridge.call('reports.export', {'kind': _kind, 'path': path});
      _notify(
        tr(widget.fa, 'گزارش ساخته شد', 'Report created'),
        path,
        InfoBarSeverity.success,
      );
    } catch (e) {
      _notify(tr(widget.fa, 'خطا در ساخت گزارش', 'Report failed'), '$e',
          InfoBarSeverity.error);
    }
  }

  Future<void> _saveCurrent() async {
    try {
      await widget.bridge.call('history.saveCurrent');
      _notify(
        tr(widget.fa, 'آزمایش فعلی در تاریخچه ذخیره شد',
            'Current experiment saved to history'),
        null,
        InfoBarSeverity.success,
      );
    } catch (e) {
      _notify(tr(widget.fa, 'خطا در ذخیره', 'Save failed'), '$e',
          InfoBarSeverity.error);
    }
  }

  @override
  void initState() {
    super.initState();
    _pathController = TextEditingController(text: _defaultPath(_kind));
  }

  @override
  void dispose() {
    _pathController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final fa = widget.fa;
    return ScaffoldPage.scrollable(
      header: PageHeader(title: Text(tr(fa, 'گزارش و خروجی', 'Reports & Exports'))),
      children: [
        Text(
          tr(fa, 'قالب خروجی', 'Export format'),
          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        RadioGroup<String>(
          groupValue: _kind,
          onChanged: (v) {
            if (v != null) {
              setState(() {
                _kind = v;
                _pathController.text = _defaultPath(v);
              });
            }
          },
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (final k in ['json', 'csv', 'excel'])
                RadioButton<String>(value: k, content: Text(k.toUpperCase())),
            ],
          ),
        ),
        const SizedBox(height: 14),
        Text(
          tr(fa, 'مسیر فایل خروجی', 'Output file path'),
          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        SizedBox(
          width: 560,
          child: TextBox(controller: _pathController),
        ),
        const SizedBox(height: 14),
        Wrap(
          spacing: 8,
          children: [
            FilledButton(
              onPressed: _export,
              child: Text(tr(fa, 'ایجاد گزارش آزمایش فعلی', 'Export current experiment')),
            ),
            Button(
              onPressed: _saveCurrent,
              child: Text(tr(fa, 'ذخیره آزمایش فعلی در تاریخچه',
                  'Save current experiment to history')),
            ),
          ],
        ),
      ],
    );
  }
}
