#include "app_bridge.h"

#include <QJsonArray>
#include <QJsonValue>
#include <QSettings>

AppBridge::AppBridge(QObject *parent)
    : QObject(parent), m_engine(new EngineClient(this))
{
    connect(m_engine, &EngineClient::responseReceived, this, &AppBridge::handleResult);
    connect(m_engine, &EngineClient::requestFailed, this, &AppBridge::handleFailure);
    connect(m_engine, &EngineClient::readyChanged, this, [this] { emit engineStateChanged(); });
    connect(m_engine, &EngineClient::runningChanged, this, [this] { emit engineStateChanged(); });
    connect(m_engine, &EngineClient::engineFailed, this, [this](const QString &message) {
        m_engineError = message;
        emit engineStateChanged();
        emit operationError(message);
    });
}

void AppBridge::startEngine()
{
    m_engine->startEngine();
}

void AppBridge::setSettings(const QSettings &settings)
{
    m_dark = settings.value(QStringLiteral("ui/dark"), true).toBool();
    m_locale = settings.value(QStringLiteral("ui/locale"), QStringLiteral("fa")).toString();
    m_fontScale = settings.value(QStringLiteral("ui/font_scale"), 1.0).toDouble();
}

void AppBridge::setTestMode(bool testMode)
{
    m_testMode = testMode;
}

void AppBridge::persistSettings()
{
    if (m_testMode)
        return;
    QSettings settings;
    settings.setValue(QStringLiteral("ui/dark"), m_dark);
    settings.setValue(QStringLiteral("ui/locale"), m_locale);
    settings.setValue(QStringLiteral("ui/font_scale"), m_fontScale);
}

void AppBridge::setDark(bool dark)
{
    if (m_dark == dark)
        return;
    m_dark = dark;
    emit darkChanged();
    persistSettings();
}

void AppBridge::setLocale(const QString &locale)
{
    if (m_locale == locale)
        return;
    m_locale = locale;
    emit localeChanged();
    persistSettings();
}

void AppBridge::setFontScale(double fontScale)
{
    const double bounded = qBound(0.85, fontScale, 1.4);
    if (qFuzzyCompare(m_fontScale, bounded))
        return;
    m_fontScale = bounded;
    emit fontScaleChanged();
    persistSettings();
}

void AppBridge::setLocale(const QString &locale)
{
    if (m_locale == locale)
        return;
    m_locale = locale;
    emit localeChanged();
    persistSettings();
}

void AppBridge::setFontScale(double scale)
{
    const double clamped = qBound(0.85, scale, 1.4);
    if (qFuzzyCompare(m_fontScale, clamped))
        return;
    m_fontScale = clamped;
    emit fontScaleChanged();
    persistSettings();
}

int AppBridge::send(PendingKind kind, const QString &method, const QJsonObject &params)
{
    return send(kind, method, params, Pending());
}

int AppBridge::send(PendingKind kind, const QString &method, const QJsonObject &params, const Pending &extra)
{
    Pending pending = extra;
    pending.kind = kind;
    const int id = m_engine->sendRequest(method, params);
    m_pending.insert(id, pending);
    ++m_busyCount;
    emit busyChanged();
    return id;
}

void AppBridge::decrementBusy()
{
    if (m_busyCount > 0) {
        --m_busyCount;
        emit busyChanged();
    }
}

void AppBridge::applyLabResult(const QJsonObject &result)
{
    m_labState = result.value(QStringLiteral("state")).toObject();
    m_curve = result.value(QStringLiteral("curve")).toObject();
    emit labStateChanged();
    emit curveChanged();
}

// ---------------------------------------------------------------------------
// Lab
// ---------------------------------------------------------------------------
void AppBridge::resetLab(const QJsonObject &acid, const QJsonObject &base, const QString &indicator)
{
    QJsonObject params;
    params.insert(QStringLiteral("acid"), acid);
    params.insert(QStringLiteral("base"), base);
    params.insert(QStringLiteral("indicator"), indicator);
    send(PendingKind::LabReset, QStringLiteral("lab.reset"), params);
}

void AppBridge::addBase(double volumeMl)
{
    QJsonObject params;
    params.insert(QStringLiteral("volume_ml"), volumeMl);
    send(PendingKind::LabAddBase, QStringLiteral("lab.addBase"), params);
}

void AppBridge::addDrops(int drops, double dropMl)
{
    QJsonObject params;
    params.insert(QStringLiteral("drops"), drops);
    params.insert(QStringLiteral("drop_ml"), dropMl);
    send(PendingKind::LabDrops, QStringLiteral("lab.drops"), params);
}

void AppBridge::addToEquivalence()
{
    send(PendingKind::LabEquivalence, QStringLiteral("lab.equivalence"), QJsonObject());
}

void AppBridge::fillBurette()
{
    send(PendingKind::LabFill, QStringLiteral("lab.fillBurette"), QJsonObject());
}

void AppBridge::applyEquipment(const QJsonObject &params)
{
    send(PendingKind::LabEquipment, QStringLiteral("lab.equipment"), params);
}

void AppBridge::refreshLabState()
{
    send(PendingKind::LabState, QStringLiteral("lab.state"), QJsonObject());
}

void AppBridge::refreshDashboard()
{
    send(PendingKind::Dashboard, QStringLiteral("dashboard"), QJsonObject());
}

// ---------------------------------------------------------------------------
// PubChem
// ---------------------------------------------------------------------------
void AppBridge::searchPubchem(const QString &query, const QString &inputType)
{
    QJsonObject params;
    params.insert(QStringLiteral("query"), query);
    params.insert(QStringLiteral("input_type"), inputType);
    Pending extra;
    extra.context = inputType;
    send(PendingKind::PubchemSearch, QStringLiteral("pubchem.search"), params, extra);
}

void AppBridge::selectChemical(const QJsonObject &chemical)
{
    m_selectedChemical = chemical;
    emit selectedChemicalChanged();
    const auto cid = chemical.value(QStringLiteral("cid")).toInt();
    if (cid > 0) {
        QJsonObject params;
        params.insert(QStringLiteral("cid"), cid);
        send(PendingKind::PubchemSafety, QStringLiteral("pubchem.safety"), params);
    }
}

void AppBridge::addMaterialFromChemical(const QJsonObject &chemical, bool isAcid, bool isBase,
                                        const QVariant &ka, const QVariant &kb, const QString &category)
{
    QJsonObject params;
    params.insert(QStringLiteral("chemical"), chemical);
    params.insert(QStringLiteral("is_acid"), isAcid);
    params.insert(QStringLiteral("is_base"), isBase);
    if (!ka.isNull())
        params.insert(QStringLiteral("ka"), ka.toDouble());
    if (!kb.isNull())
        params.insert(QStringLiteral("kb"), kb.toDouble());
    params.insert(QStringLiteral("category"), category);
    send(PendingKind::PubchemAddMaterial, QStringLiteral("pubchem.addMaterial"), params);
}

void AppBridge::fetchMolecule(const QString &identifier, const QString &inputType)
{
    QJsonObject params;
    params.insert(QStringLiteral("identifier"), identifier);
    params.insert(QStringLiteral("input_type"), inputType);
    Pending extra;
    extra.identifier = identifier;
    extra.context = inputType;
    send(PendingKind::PubchemMolecule, QStringLiteral("pubchem.molecule"), params, extra);
}

void AppBridge::fetchImage2d(const QString &identifier, const QString &inputType)
{
    QJsonObject params;
    params.insert(QStringLiteral("identifier"), identifier);
    params.insert(QStringLiteral("input_type"), inputType);
    send(PendingKind::PubchemImage2d, QStringLiteral("pubchem.image2d"), params);
}

// ---------------------------------------------------------------------------
// Materials
// ---------------------------------------------------------------------------
void AppBridge::refreshMaterials()
{
    send(PendingKind::MaterialsList, QStringLiteral("materials.list"), QJsonObject());
}

void AppBridge::updateMaterial(int id, const QJsonObject &fields)
{
    QJsonObject params;
    params.insert(QStringLiteral("id"), id);
    params.insert(QStringLiteral("fields"), fields);
    Pending extra;
    extra.numberId = id;
    send(PendingKind::MaterialsUpdate, QStringLiteral("materials.update"), params, extra);
}

void AppBridge::deleteMaterial(int id)
{
    QJsonObject params;
    params.insert(QStringLiteral("id"), id);
    send(PendingKind::MaterialsDelete, QStringLiteral("materials.delete"), params);
}

void AppBridge::importMaterials(const QString &path)
{
    QJsonObject params;
    params.insert(QStringLiteral("path"), path);
    send(PendingKind::MaterialsImport, QStringLiteral("materials.import"), params);
}

void AppBridge::exportMaterials(const QString &path, const QJsonArray &ids)
{
    QJsonObject params;
    params.insert(QStringLiteral("path"), path);
    params.insert(QStringLiteral("ids"), ids);
    send(PendingKind::MaterialsExport, QStringLiteral("materials.export"), params);
}

// ---------------------------------------------------------------------------
// AI
// ---------------------------------------------------------------------------
void AppBridge::askAi(const QString &question)
{
    if (m_aiBusy)
        return;
    m_aiBusy = true;
    emit aiBusyChanged();
    QJsonObject params;
    params.insert(QStringLiteral("question"), question);
    send(PendingKind::AiAsk, QStringLiteral("ai.ask"), params);
}

void AppBridge::newChatSession()
{
    send(PendingKind::AiNewSession, QStringLiteral("ai.newSession"), QJsonObject());
}

void AppBridge::deleteChatSession(int sessionId)
{
    QJsonObject params;
    params.insert(QStringLiteral("session_id"), sessionId);
    send(PendingKind::AiDeleteSession, QStringLiteral("ai.deleteSession"), params);
}

// ---------------------------------------------------------------------------
// History / reports / project
// ---------------------------------------------------------------------------
void AppBridge::refreshHistory()
{
    send(PendingKind::HistoryList, QStringLiteral("history.list"), QJsonObject());
}

void AppBridge::openExperiment(int id)
{
    QJsonObject params;
    params.insert(QStringLiteral("id"), id);
    Pending extra;
    extra.numberId = id;
    send(PendingKind::HistoryGet, QStringLiteral("history.get"), params, extra);
}

void AppBridge::deleteExperiment(int id)
{
    QJsonObject params;
    params.insert(QStringLiteral("id"), id);
    send(PendingKind::HistoryDelete, QStringLiteral("history.delete"), params);
}

void AppBridge::saveCurrentExperiment(const QString &name)
{
    QJsonObject params;
    params.insert(QStringLiteral("name"), name);
    send(PendingKind::HistorySave, QStringLiteral("history.saveCurrent"), params);
}

void AppBridge::exportReport(const QString &kind, const QString &path)
{
    QJsonObject params;
    params.insert(QStringLiteral("kind"), kind);
    params.insert(QStringLiteral("path"), path);
    send(PendingKind::ReportExport, QStringLiteral("reports.export"), params);
}

void AppBridge::exportHistory(const QString &kind, const QString &path, int id)
{
    QJsonObject params;
    params.insert(QStringLiteral("kind"), kind);
    params.insert(QStringLiteral("path"), path);
    params.insert(QStringLiteral("id"), id);
    send(PendingKind::ReportExportHistory, QStringLiteral("reports.exportHistory"), params);
}

void AppBridge::saveProject(const QString &path)
{
    QJsonObject params;
    params.insert(QStringLiteral("path"), path);
    send(PendingKind::ProjectSave, QStringLiteral("project.save"), params);
}

void AppBridge::loadProject(const QString &path)
{
    QJsonObject params;
    params.insert(QStringLiteral("path"), path);
    send(PendingKind::ProjectLoad, QStringLiteral("project.load"), params);
}

// ---------------------------------------------------------------------------
// Settings
// ---------------------------------------------------------------------------
void AppBridge::applyAiSettings(const QJsonObject &params)
{
    send(PendingKind::SettingsAi, QStringLiteral("settings.applyAi"), params);
}

void AppBridge::applyPubchemSettings(const QJsonObject &params)
{
    send(PendingKind::SettingsPubchem, QStringLiteral("settings.applyPubchemBase"), params);
}

// ---------------------------------------------------------------------------
// QA helpers
// ---------------------------------------------------------------------------
void AppBridge::qaSeed()
{
    send(PendingKind::QaSeed, QStringLiteral("qa.seed"), QJsonObject());
}

void AppBridge::setQaMolecule()
{
    // Filled by qaSeed responses; direct setter used by the screenshot CLI.
    m_molecule = m_molecule;
}

void AppBridge::setQaAiResult()
{
    // Filled by qaSeed responses; direct setter used by the screenshot CLI.
}

void AppBridge::setQaChemical()
{
    // Filled by qaSeed responses; direct setter used by the screenshot CLI.
}

void AppBridge::setThemeAndLocale(bool dark, const QString &locale, double fontScale)
{
    m_dark = dark;
    emit darkChanged();
    m_locale = locale;
    emit localeChanged();
    m_fontScale = qBound(0.85, fontScale, 1.4);
    emit fontScaleChanged();
    if (!m_testMode) {
        QSettings settings;
        settings.setValue(QStringLiteral("ui/dark"), m_dark);
        settings.setValue(QStringLiteral("ui/locale"), m_locale);
        settings.setValue(QStringLiteral("ui/font_scale"), m_fontScale);
    }
}

// ---------------------------------------------------------------------------
// Response handling
// ---------------------------------------------------------------------------
void AppBridge::handleResult(int id, const QJsonObject &result)
{
    const auto it = m_pending.find(id);
    if (it == m_pending.end())
        return;
    const Pending pending = it.value();
    m_pending.erase(it);
    decrementBusy();

    switch (pending.kind) {
    case PendingKind::Dashboard:
        m_dashboard = result;
        m_context = result.value(QStringLiteral("context")).toObject();
        m_labState = result.value(QStringLiteral("state")).toObject();
        m_curve = result.value(QStringLiteral("curve")).toObject();
        emit dashboardChanged();
        emit contextChanged();
        emit labStateChanged();
        emit curveChanged();
        break;
    case PendingKind::LabReset:
    case PendingKind::LabAddBase:
    case PendingKind::LabDrops:
    case PendingKind::LabEquivalence:
    case PendingKind::LabFill:
    case PendingKind::LabEquipment:
    case PendingKind::LabState:
        applyLabResult(result);
        break;
    case PendingKind::PubchemSearch: {
        m_pubchemResults = result.value(QStringLiteral("chemicals")).toArray();
        emit pubchemResultsChanged();
        if (!m_pubchemResults.isEmpty())
            selectChemical(m_pubchemResults.first().toObject());
        break;
    }
    case PendingKind::PubchemSafety:
        m_selectedSafety = result.value(QStringLiteral("safety")).toObject();
        emit selectedSafetyChanged();
        break;
    case PendingKind::PubchemMolecule: {
        QJsonObject molecule = result.value(QStringLiteral("molecule")).toObject();
        if (molecule.isEmpty()) {
            emit operationError(QStringLiteral("ساختار سه‌بعدی یافت نشد"));
        } else {
            m_molecule = molecule;
            emit moleculeChanged();
        }
        break;
    }
    case PendingKind::PubchemImage2d: {
        const QString encoded = result.value(QStringLiteral("png_base64")).toString();
        if (!encoded.isEmpty())
            emit moleculeImageReady(QStringLiteral("data:image/png;base64,") + encoded);
        break;
    }
    case PendingKind::PubchemAddMaterial:
        emit operationFinished(true, QStringLiteral("ماده به بانک مواد ذخیره‌شده اضافه شد"));
        refreshMaterials();
        break;
    case PendingKind::MaterialsList:
        m_materials = result.value(QStringLiteral("materials")).toArray();
        emit materialsChanged();
        break;
    case PendingKind::MaterialsUpdate:
        emit operationFinished(true, QStringLiteral("ماده به‌روز شد"));
        refreshMaterials();
        break;
    case PendingKind::MaterialsDelete:
        emit operationFinished(true, QStringLiteral("ماده حذف شد"));
        refreshMaterials();
        break;
    case PendingKind::MaterialsImport: {
        const int count = result.value(QStringLiteral("imported")).toInt();
        emit operationFinished(true, QStringLiteral("%1 ماده وارد شد").arg(count));
        refreshMaterials();
        break;
    }
    case PendingKind::MaterialsExport:
        emit operationFinished(true, QStringLiteral("خروجی مواد ذخیره شد"));
        break;
    case PendingKind::AiAsk: {
        m_aiResult = result;
        const int sessionId =
            result.value(QStringLiteral("session_id")).toInt(m_chatSessionId);
        if (sessionId != m_chatSessionId) {
            m_chatSessionId = sessionId;
            emit chatSessionChanged();
        }
        m_aiBusy = false;
        emit aiResultChanged();
        emit aiBusyChanged();
        break;
    }
    case PendingKind::AiNewSession:
    case PendingKind::AiDeleteSession: {
        const int sessionId =
            result.value(QStringLiteral("session_id")).toInt(m_chatSessionId);
        if (sessionId != m_chatSessionId) {
            m_chatSessionId = sessionId;
            emit chatSessionChanged();
        }
        break;
    }
    case PendingKind::HistoryList: {
        m_experiments = result.value(QStringLiteral("experiments")).toArray();
        emit experimentsChanged();
        // Auto-open the first experiment so the detail pane is populated.
        if (m_selectedExperiment.isEmpty() && !m_experiments.isEmpty()) {
            const int firstId = m_experiments.first().toObject().value(QStringLiteral("id")).toInt();
            if (firstId > 0)
                openExperiment(firstId);
        }
        break;
    }
    case PendingKind::HistoryGet: {
        m_selectedExperiment = result;
        emit selectedExperimentChanged();
        break;
    }
    case PendingKind::HistoryDelete:
        emit operationFinished(true, QStringLiteral("آزمایش حذف شد"));
        refreshHistory();
        break;
    case PendingKind::HistorySave:
        emit operationFinished(true, QStringLiteral("آزمایش ذخیره شد"));
        refreshHistory();
        refreshDashboard();
        break;
    case PendingKind::ReportExport:
    case PendingKind::ReportExportHistory:
        emit operationFinished(true, QStringLiteral("گزارش صادر شد"));
        break;
    case PendingKind::ProjectSave:
        emit operationFinished(true, QStringLiteral("پروژه ذخیره شد"));
        break;
    case PendingKind::ProjectLoad: {
        m_context = result.value(QStringLiteral("context")).toObject();
        applyLabResult(result);
        emit contextChanged();
        emit operationFinished(true, QStringLiteral("پروژه بارگذاری شد"));
        break;
    }
    case PendingKind::SettingsAi:
    case PendingKind::SettingsPubchem:
        emit operationFinished(true, QStringLiteral("تنظیمات اعمال شد"));
        break;
    case PendingKind::QaSeed: {
        m_selectedChemical = result.value(QStringLiteral("chemical")).toObject();
        emit selectedChemicalChanged();
        m_selectedSafety = result.value(QStringLiteral("safety")).toObject();
        emit selectedSafetyChanged();
        m_materials = QJsonArray{result.value(QStringLiteral("material")).toObject()};
        emit materialsChanged();
        m_molecule = result.value(QStringLiteral("molecule")).toObject();
        emit moleculeChanged();
        m_aiResult = result.value(QStringLiteral("ai_result")).toObject();
        emit aiResultChanged();
        refreshHistory();
        refreshDashboard();
        break;
    }
    }
}

void AppBridge::handleFailure(int id, const QString &error)
{
    const auto it = m_pending.find(id);
    if (it == m_pending.end())
        return;
    const Pending pending = it.value();
    m_pending.erase(it);
    decrementBusy();
    if (pending.kind == PendingKind::AiAsk) {
        m_aiBusy = false;
        emit aiBusyChanged();
    }
    emit operationError(error);
}
