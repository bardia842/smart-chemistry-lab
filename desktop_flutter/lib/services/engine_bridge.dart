import 'dart:async';
import 'dart:convert';
import 'dart:io';

class EngineException implements Exception {
  EngineException(this.message);
  final String message;
  @override
  String toString() => message;
}

/// A running ai.ask streaming session: delta texts arrive on [deltas],
/// [result] completes with the engine's final result map.
class AiStreamSession {
  AiStreamSession(this.deltas, this.result);
  final Stream<String> deltas;
  final Future<Map<String, dynamic>> result;
}

/// Spawns and talks to the Python science engine over stdio JSON-lines.
///
/// Protocol (identical to the Tauri/React build, see engine/engine_main.py):
///   request : {"id": N, "method": "...", "params": {...}}
///   response: {"id": N, "ok": true, "result": {...}}
///             {"id": N, "ok": false, "error": "..."}
///   stream  : ai.ask with params.stream=true yields
///             {"id": N, "stream": true, "sid": "...", "delta": "..."}
///             frames followed by the final response for the same id.
class EngineBridge {
  Process? _process;
  int _nextId = 1;
  String _buffer = '';
  final Map<int, Completer<Map<String, dynamic>>> _pending = {};
  final Map<String, StreamController<String>> _streams = {};

  String? pythonPath;
  String? enginePath;
  Object? startError;
  bool starting = false;

  bool get isRunning => _process != null;

  Future<String?> _findPython() async {
    final env = Platform.environment['SCL_PYTHON'];
    final candidates = <String>[
      if (env != null && env.isNotEmpty) env,
      if (Platform.isWindows) ...['pythonw', 'python', 'py'] else ...['python3', 'python'],
    ];
    for (final c in candidates) {
      try {
        final r = await Process.run(c, const ['--version'])
            .timeout(const Duration(seconds: 8));
        if (r.exitCode == 0) return c;
      } catch (_) {
        // try next candidate
      }
    }
    return null;
  }

  String? _findEngine() {
    final env = Platform.environment['SCL_ENGINE'];
    if (env != null && env.isNotEmpty && File(env).existsSync()) return env;
    final exeDir = File(Platform.resolvedExecutable).parent;
    final starts = <Directory>[
      Directory.current,
      exeDir,
      if (Platform.isWindows) exeDir.parent else exeDir,
    ];
    for (var start in starts) {
      var dir = start;
      for (var i = 0; i < 5; i++) {
        final candidate = File('${dir.path}${Platform.pathSeparator}engine${Platform.pathSeparator}engine_main.py');
        if (candidate.existsSync()) return candidate.path;
        final parent = dir.parent;
        if (parent.path == dir.path) break;
        dir = parent;
      }
    }
    return null;
  }

  Future<void> start() async {
    if (_process != null || starting) return;
    starting = true;
    try {
      pythonPath = await _findPython();
      enginePath = _findEngine();
      if (pythonPath == null) {
        throw EngineException('Python interpreter not found (set SCL_PYTHON).');
      }
      if (enginePath == null) {
        throw EngineException('engine_main.py not found (set SCL_ENGINE).');
      }
      _process = await Process.start(
        pythonPath!,
        [enginePath!],
        environment: {
          ...Platform.environment,
          'PYTHONIOENCODING': 'utf-8',
          'PYTHONUTF8': '1',
        },
      );
      _process!.stdout.listen(_onStdoutBytes);
      _process!.stderr.listen((_) {});
      _process!.exitCode.then((code) {
        _process = null;
        final err = EngineException('Engine process exited (code $code).');
        for (final c in _pending.values) {
          if (!c.isCompleted) c.completeError(err);
        }
        _pending.clear();
        for (final s in _streams.values) {
          if (!s.isClosed) s.close();
        }
        _streams.clear();
      });
      startError = null;
    } catch (e) {
      startError = e;
      _process = null;
      rethrow;
    } finally {
      starting = false;
    }
  }

  Future<void> restart() async {
    await stop();
    await start();
  }

  Future<void> stop() async {
    final p = _process;
    _process = null;
    p?.kill();
  }

  void _onStdoutBytes(List<int> bytes) {
    _buffer += utf8.decode(bytes, allowMalformed: true);
    var idx = _buffer.indexOf('\n');
    while (idx >= 0) {
      final line = _buffer.substring(0, idx).trim();
      _buffer = _buffer.substring(idx + 1);
      if (line.isNotEmpty) _onLine(line);
      idx = _buffer.indexOf('\n');
    }
  }

  void _onLine(String line) {
    Map<String, dynamic> frame;
    try {
      final decoded = jsonDecode(line);
      if (decoded is! Map<String, dynamic>) return;
      frame = decoded;
    } catch (_) {
      return;
    }
    if (frame['stream'] == true) {
      final sid = frame['sid'] as String?;
      final delta = frame['delta'];
      if (sid != null && delta is String) {
        _streams[sid]?.add(delta);
      }
      return;
    }
    final id = frame['id'];
    if (id is int) {
      final completer = _pending.remove(id);
      if (completer == null || completer.isCompleted) return;
      if (frame['ok'] == true && frame['result'] is Map<String, dynamic>) {
        completer.complete(frame['result'] as Map<String, dynamic>);
      } else {
        completer.completeError(
          EngineException((frame['error'] as String?) ?? 'Engine error'),
        );
      }
    }
  }

  Future<Map<String, dynamic>> call(
    String method, [
    Map<String, dynamic> params = const {},
    Duration timeout = const Duration(seconds: 30),
  ]) async {
    if (_process == null) await start();
    final id = _nextId++;
    final completer = Completer<Map<String, dynamic>>();
    _pending[id] = completer;
    _process!.stdin.writeln(jsonEncode({'id': id, 'method': method, 'params': params}));
    await _process!.stdin.flush();
    return completer.future.timeout(timeout, onTimeout: () {
      _pending.remove(id);
      throw EngineException('Request $method timed out.');
    });
  }

  AiStreamSession askStream(String question, {String activePage = 'assistant'}) {
    final sid = 'dart-${DateTime.now().microsecondsSinceEpoch}';
    final controller = StreamController<String>();
    _streams[sid] = controller;
    final result = call(
      'ai.ask',
      {
        'question': question,
        'stream': true,
        'stream_id': sid,
        'active_page': activePage,
      },
      const Duration(minutes: 4),
    ).whenComplete(() {
      _streams.remove(sid);
      if (!controller.isClosed) controller.close();
    });
    return AiStreamSession(controller.stream, result);
  }
}
