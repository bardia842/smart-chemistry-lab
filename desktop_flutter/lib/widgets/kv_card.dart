import 'package:fluent_ui/fluent_ui.dart';

/// Renders scalar entries of [data] as label/value rows inside a Card.
/// Used for engine payloads (PubChem, molecule) whose keys are engine-defined.
Widget kvCard(BuildContext context, String title, Map<String, dynamic> data) {
  final theme = FluentTheme.of(context);
  final rows = <Widget>[];
  data.forEach((key, value) {
    if (value is String || value is num || value is bool) {
      rows.add(
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 3),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SizedBox(
                width: 170,
                child: Text(
                  key,
                  style: TextStyle(color: theme.resources.textFillColorSecondary),
                ),
              ),
              Expanded(child: Text('$value')),
            ],
          ),
        ),
      );
    }
  });
  return Card(
    child: Padding(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 8),
          if (rows.isEmpty)
            Text(
              '—',
              style: TextStyle(color: theme.resources.textFillColorSecondary),
            )
          else
            ...rows,
        ],
      ),
    ),
  );
}

double? asDouble(dynamic v) {
  if (v is num) return v.toDouble();
  if (v is String) return double.tryParse(v);
  return null;
}

String asString(dynamic v, [String fallback = '—']) {
  if (v == null) return fallback;
  final s = '$v';
  return s.isEmpty ? fallback : s;
}
