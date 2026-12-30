import 'package:fluent_ui/fluent_ui.dart';

import '../services/engine_bridge.dart';
import '../strings.dart';
import '../widgets/kv_card.dart';

class PubChemPage extends StatefulWidget {
  const PubChemPage({super.key, required this.bridge, required this.fa});
  final EngineBridge bridge;
  final bool fa;

  @override
  State<PubChemPage> createState() => _PubChemPageState();
}

class _PubChemPageState extends State<PubChemPage> {
  final TextEditingController _queryController = TextEditingController(text: '962');
  Map<String, dynamic>? _result;
  String? _error;
  bool _busy = false;

  Future<void> _search() async {
    final q = _queryController.text.trim();
    if (q.isEmpty) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final cid = int.tryParse(q);
      final r = cid != null
          ? await widget.bridge.call('pubchem.molecule', {'cid': cid})
          : await widget.bridge.call('pubchem.search', {'query': q});
      setState(() {
        _result = r;
        _busy = false;
      });
    } catch (e) {
      setState(() {
        _error = '$e';
        _busy = false;
      });
    }
  }

  Future<void> _addToMaterials() async {
    final cid = int.tryParse(_queryController.text.trim());
    if (cid == null) return;
    try {
      await widget.bridge.call('pubchem.addMaterial', {'cid': cid});
      if (!mounted) return;
      displayInfoBar(
        context,
        builder: (context, close) => InfoBar(
          title: Text(tr(widget.fa, 'به مواد ذخیره‌شده افزوده شد',
              'Added to saved chemicals')),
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
          title: Text(tr(widget.fa, 'خطا', 'Error')),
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
  void dispose() {
    _queryController.dispose();
    super.dispose();
  }

  @override
  void initState() {
    super.initState();
    _search();
  }

  @override
  Widget build(BuildContext context) {
    final fa = widget.fa;
    final theme = FluentTheme.of(context);
    final resultMap = _result;
    // pubchem.molecule returns the compound under 'compound' in some
    // versions; handle both shapes defensively.
    final Map<String, dynamic> data = resultMap == null
        ? const {}
        : ((resultMap['compound'] as Map?)?.cast<String, dynamic>() ?? resultMap);
    return ScaffoldPage.scrollable(
      header: PageHeader(title: Text(tr(fa, 'بانک مواد PubChem', 'Chemical Database'))),
      children: [
        Row(
          children: [
            SizedBox(
              width: 320,
              child: TextBox(
                controller: _queryController,
                placeholder: tr(fa, 'CID یا نام ماده…', 'CID or compound name…'),
                prefix: const Padding(
                  padding: EdgeInsetsDirectional.only(start: 8),
                  child: Icon(FluentIcons.search, size: 14),
                ),
              ),
            ),
            const SizedBox(width: 8),
            FilledButton(
              onPressed: _busy ? null : _search,
              child: Text(tr(fa, 'جست‌وجو', 'Search')),
            ),
            const SizedBox(width: 8),
            Button(
              onPressed: _busy ? null : _addToMaterials,
              child: Text(tr(fa, 'افزودن به مواد ذخیره‌شده', 'Add to saved chemicals')),
            ),
            if (_busy) ...[
              const SizedBox(width: 12),
              const ProgressRing(strokeWidth: 2),
            ],
          ],
        ),
        const SizedBox(height: 6),
        Text(
          tr(fa, 'داده زنده از REST رسمی PubChem خوانده می‌شود.',
              'Live data from the official PubChem REST API.'),
          style: TextStyle(color: theme.resources.textFillColorSecondary, fontSize: 12.5),
        ),
        const SizedBox(height: 14),
        if (_error != null)
          InfoBar(
            title: Text(tr(fa, 'خطا در دریافت داده', 'Failed to load data')),
            content: Text(_error!),
            severity: InfoBarSeverity.error,
          )
        else if (resultMap != null)
          kvCard(context, tr(fa, 'نتیجه PubChem', 'PubChem result'), data),
      ],
    );
  }
}
