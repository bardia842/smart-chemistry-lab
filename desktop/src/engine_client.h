#pragma once

#include <QByteArray>
#include <QJsonObject>
#include <QObject>
#include <QProcess>
#include <QString>

// Bridge between the QML frontend and the Python chemistry engine.
//
// Protocol (JSON Lines over the engine process stdio):
//   request : {"id": <int>, "method": "<name>", "params": {...}}
//   reply   : {"id": <int>, "ok": true,  "result": {...}}
//   reply   : {"id": <int>, "ok": false, "error": "<message>"}
//
// Replies may arrive out of order only if the engine ever parallelises;
// the current engine is sequential, but ids make the client robust anyway.
class EngineClient : public QObject {
    Q_OBJECT
    Q_PROPERTY(bool ready READ ready NOTIFY readyChanged)
    Q_PROPERTY(bool running READ running NOTIFY runningChanged)

public:
    explicit EngineClient(QObject *parent = nullptr);
    ~EngineClient() override;

    bool ready() const { return m_ready; }
    bool running() const { return m_process->state() == QProcess::Running; }

    void setEnginePath(const QString &path);
    void setDbPath(const QString &path);
    QString enginePath() const;
    QString dbPath() const;

    // Starts the engine process (no-op when already started).
    Q_INVOKABLE void startEngine();

    // Sends one request; returns its id (used to match the reply).
    Q_INVOKABLE int sendRequest(const QString &method, const QJsonObject &params);

    // Default engine executable location: next to our own executable
    // (chemistry-engine / chemistry-engine.exe), SMART_LAB_ENGINE override.
    static QString defaultEnginePath();
    static QString defaultDbPath();

signals:
    void responseReceived(int id, const QJsonObject &result);
    void requestFailed(int id, const QString &error);
    void readyChanged();
    void runningChanged();
    void engineFailed(const QString &message);

private slots:
    void onReadyRead();
    void onStarted();
    void onFinished(int exitCode, QProcess::ExitStatus status);

private:
    void flushPendingWrites();
    void handleLine(const QByteArray &line);

    QProcess *m_process = nullptr;
    QString m_enginePath;
    QString m_dbPath;
    int m_nextId = 1;
    bool m_ready = false;
    bool m_startedOnce = false;
    QByteArray m_buffer;
    QByteArray m_pendingWrites;
};
