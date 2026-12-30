import 'package:fluent_ui/fluent_ui.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../services/engine_bridge.dart';
import '../strings.dart';
import '../widgets/kv_card.dart';

class MoleculePage extends StatefulWidget {
  const MoleculePage({super.key, required this.bridge, required this.fa});
  final EngineBridge bridge;
  final bool fa;

  @override
  State<MoleculePage> createState() => _MoleculePageState();
}

class _MoleculePageState extends State<MoleculePage> {
  final TextEditingController _cidController = TextEditingController(text: '962');
  Map<String, dynamic>? _data;
  String? _error;
  bool _busy = false;

  Future<void> _fetch() async {
    final cid = int.tryParse(_cidController.text.trim());
    if (cid == null) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await widget.bridge.call('pubchem.molecule', {'cid': cid});
      setState(() {
        _data = (r['compound'] as Map?)?.cast<String, dynamic>() ?? r;
        _busy = false;
      });
    } catch (e) {
      setState(() {
        _error = '$e';
        _busy = false;
      });
    }
  }

  @override
  void dispose() {
    _cidController.dispose();
    super.dispose();
  }

  @override
  void initState() {
    super.initState();
    _fetch();
  }

  @override
  Widget build(BuildContext context) {
    final fa = widget.fa;
    return ScaffoldPage.scrollable(
      header: PageHeader(title: Text(tr(fa, 'نمایشگر مولکولی', 'Molecular Viewer'))),
      children: [
        Row(
          children: [
            SizedBox(
              width: 200,
              child: TextBox(
                controller: _cidController,
                placeholder: 'CID',
                prefix: const Padding(
                  padding: EdgeInsetsDirectional.only(start: 8),
                  child: Icon(LucideIcons.atom, size: 14),
                ),
              ),
            ),
            const SizedBox(width: 8),
            FilledButton(
              onPressed: _busy ? null : _fetch,
              child: Text(tr(fa, 'دریافت ساختار', 'Fetch structure')),
            ),
            if (_busy) ...[
              const SizedBox(width: 12),
              const ProgressRing(strokeWidth: 2),
            ],
          ],
        ),
        const SizedBox(height: 14),
        if (_error != null)
          InfoBar(
            title: Text(tr(fa, 'خطا در دریافت ساختار', 'Failed to fetch structure')),
            content: Text(_error!),
            severity: InfoBarSeverity.error,
          )
        else if (_data != null)
          kvCard(
            context,
            tr(fa, 'خواص ساختار PubChem', 'PubChem structure properties'),
            _data!,
          ),
        const SizedBox(height: 12),
        InfoBar(
          title: Text(tr(fa, 'نمایش سه‌بعدی', '3D Viewer')),
          content: Text(tr(
            fa,
            'رندر سه‌بعدی تعاملی (Three.js) در نسخه دسکتاپ داخل یک WebView2 تخصصی بدون کروم مرورگر قرار می‌گیرد — طبق معماری هیبرید برنامه. داده ساختار از PubChem مستقیم به موتور می‌رسد.',
            'The interactive 3D view (Three.js) will live in a chrome-free specialist WebView2 inside the desktop shell — per the app hybrid architecture. Structure data comes from PubChem via the engine.',
          )),
          severity: InfoBarSeverity.info,
        ),
      ],
    );
  }
}
