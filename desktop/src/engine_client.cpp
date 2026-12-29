#include "engine_client.h"

#include <QCoreApplication>
#include <QDir>
#include <QFileInfo>
#include <QJsonDocument>
#include <QStandardPaths>

EngineClient::EngineClient(QObject *parent)
    : QObject(parent), m_process(new QProcess(this))
{
    m_process->setProgram(defaultEnginePath());
    m_process->setProcessChannelMode(QProcess::SeparateChannels);
    connect(m_process, &QProcess::readyReadStandardOutput, this, &EngineClient::onReadyRead);
    connect(m_process, &QProcess::started, this, &EngineClient::onStarted);
    connect(m_process,
            QOverload<int, QProcess::ExitStatus>::of(&QProcess::finished),
            this,
            &EngineClient::onFinished);
}

EngineClient::~EngineClient()
{
    if (m_process->state() != QProcess::NotRunning) {
        m_process->terminate();
        if (!m_process->waitForFinished(2000))
            m_process->kill();
    }
}

QString EngineClient::defaultEnginePath()
{
    const QString overridePath = qEnvironmentVariable("SMART_LAB_ENGINE");
    if (!overridePath.isEmpty())
        return overridePath;
    const QString dir = QCoreApplication::applicationDirPath();
#ifdef Q_OS_WIN
    return QDir(dir).filePath(QStringLiteral("chemistry-engine.exe"));
#else
    return QDir(dir).filePath(QStringLiteral("chemistry-engine"));
#endif
}

QString EngineClient::defaultDbPath()
{
    QString base = QStandardPaths::writableLocation(QStandardPaths::AppLocalDataLocation);
    if (base.isEmpty())
        base = QDir::homePath() + QStringLiteral("/.smart-chemistry-lab");
    QDir().mkpath(base);
    return QDir(base).filePath(QStringLiteral("smart_chemistry_lab.db"));
}

void EngineClient::setEnginePath(const QString &path)
{
    m_enginePath = path;
    m_process->setProgram(path);
}

void EngineClient::setDbPath(const QString &path)
{
    m_dbPath = path;
}

QString EngineClient::enginePath() const
{
    return m_process->program();
}

QString EngineClient::dbPath() const
{
    return m_dbPath;
}

void EngineClient::startEngine()
{
    if (m_process->state() != QProcess::NotRunning)
        return;
    if (m_process->program().isEmpty())
        m_process->setProgram(defaultEnginePath());

    const QString db = m_dbPath.isEmpty() ? defaultDbPath() : m_dbPath;
    QStringList args;
    args << QStringLiteral("--db") << db;
    m_process->setArguments(args);
    m_process->start();
    emit runningChanged();
}

int EngineClient::sendRequest(const QString &method, const QJsonObject &params)
{
    const int id = m_nextId++;
    QJsonObject request;
    request.insert(QStringLiteral("id"), id);
    request.insert(QStringLiteral("method"), method);
    request.insert(QStringLiteral("params"), params);
    const QByteArray line =
        QJsonDocument(request).toJson(QJsonDocument::Compact) + '\n';

    if (m_process->state() == QProcess::Running) {
        m_process->write(line);
    } else {
        // Buffer until the process is up (startEngine is lazy).
        m_pendingWrites += line;
        startEngine();
    }
    return id;
}

void EngineClient::flushPendingWrites()
{
    if (!m_pendingWrites.isEmpty() && m_process->state() == QProcess::Running) {
        m_process->write(m_pendingWrites);
        m_pendingWrites.clear();
    }
}

void EngineClient::onStarted()
{
    m_startedOnce = true;
    m_ready = true;
    emit readyChanged();
    emit runningChanged();
    flushPendingWrites();
}

void EngineClient::onReadyRead()
{
    m_buffer += m_process->readAllStandardOutput();
    forever {
        const int newline = m_buffer.indexOf('\n');
        if (newline < 0)
            break;
        const QByteArray line = m_buffer.left(newline);
        m_buffer.remove(0, newline + 1);
        if (!line.trimmed().isEmpty())
            handleLine(line);
    }
}

void EngineClient::handleLine(const QByteArray &line)
{
    QJsonParseError parseError;
    const QJsonDocument document = QJsonDocument::fromJson(line, &parseError);
    if (parseError.error != QJsonParseError::NoError || !document.isObject()) {
        emit engineFailed(QStringLiteral("پروتکل موتور نامعتبر است: %1")
                              .arg(QLatin1String(line.left(200))));
        return;
    }
    const QJsonObject object = document.object();
    const int id = object.value(QStringLiteral("id")).toInt();
    if (object.value(QStringLiteral("ok")).toBool()) {
        emit responseReceived(id, object.value(QStringLiteral("result")).toObject());
    } else {
        emit requestFailed(id,
                           object.value(QStringLiteral("error"))
                               .toString(QStringLiteral("خطای نامشخص موتور")));
    }
}

void EngineClient::onFinished(int exitCode, QProcess::ExitStatus status)
{
    const bool wasReady = m_ready;
    m_ready = false;
    emit readyChanged();
    emit runningChanged();
    if (m_startedOnce || wasReady) {
        emit engineFailed(
            QStringLiteral("موتور پایتون متوقف شد (کد خروج: %1)").arg(exitCode));
    }
    Q_UNUSED(status);
}
