#pragma once

#include "engine_client.h"

#include <QHash>
#include <QJsonArray>
#include <QObject>
#include <QSettings>
#include <QString>
#include <QVariantMap>

// Typed facade over EngineClient for QML.
//
// Pages call one Q_INVOKABLE method per engine operation, append messages,
// and observe typed state properties (state object, curve points, molecule
// atoms/bonds, material list, AI markdown, ...) instead of raw JSON.
// Requests that are still in flight are matched to their responses by id.
class AppBridge : public QObject {
    Q_OBJECT
    Q_PROPERTY(bool engineReady READ engineReady NOTIFY engineStateChanged)
    Q_PROPERTY(bool engineRunning READ engineRunning NOTIFY engineStateChanged)
    Q_PROPERTY(QString engineError READ engineError NOTIFY engineStateChanged)
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)

    Q_PROPERTY(QJsonObject labState READ labState NOTIFY labStateChanged)
    Q_PROPERTY(QJsonObject curve READ curve NOTIFY curveChanged)
    Q_PROPERTY(QJsonObject context READ context NOTIFY contextChanged)

    Q_PROPERTY(QJsonArray materials READ materials NOTIFY materialsChanged)
    Q_PROPERTY(QJsonArray experiments READ experiments NOTIFY experimentsChanged)
    Q_PROPERTY(QJsonObject selectedExperiment READ selectedExperiment NOTIFY selectedExperimentChanged)

    Q_PROPERTY(QJsonArray pubchemResults READ pubchemResults NOTIFY pubchemResultsChanged)
    Q_PROPERTY(QJsonObject selectedChemical READ selectedChemical NOTIFY selectedChemicalChanged)
    Q_PROPERTY(QJsonObject selectedSafety READ selectedSafety NOTIFY selectedSafetyChanged)

    Q_PROPERTY(QJsonObject molecule READ molecule NOTIFY moleculeChanged)
    Q_PROPERTY(QJsonObject aiResult READ aiResult NOTIFY aiResultChanged)
    Q_PROPERTY(QString aiMarkdown READ aiMarkdown NOTIFY aiResultChanged)
    Q_PROPERTY(QString aiContextSummary READ aiContextSummary NOTIFY aiResultChanged)
    Q_PROPERTY(bool aiBusy READ aiBusy NOTIFY aiBusyChanged)
    Q_PROPERTY(int chatSessionId READ chatSessionId NOTIFY chatSessionChanged)

    Q_PROPERTY(QJsonObject dashboard READ dashboard NOTIFY dashboardChanged)
    Q_PROPERTY(bool dark READ dark WRITE setDark NOTIFY darkChanged)
    Q_PROPERTY(QString locale READ locale WRITE setLocale NOTIFY localeChanged)
    Q_PROPERTY(double fontScale READ fontScale WRITE setFontScale NOTIFY fontScaleChanged)

public:
    explicit AppBridge(QObject *parent = nullptr);

    bool engineReady() const { return m_engine->ready(); }
    bool engineRunning() const { return m_engine->running(); }
    QString engineError() const { return m_engineError; }
    bool busy() const { return m_busyCount > 0; }

    QJsonObject labState() const { return m_labState; }
    QJsonObject curve() const { return m_curve; }
    QJsonObject context() const { return m_context; }
    QJsonArray materials() const { return m_materials; }
    QJsonArray experiments() const { return m_experiments; }
    QJsonObject selectedExperiment() const { return m_selectedExperiment; }
    QJsonArray pubchemResults() const { return m_pubchemResults; }
    QJsonObject selectedChemical() const { return m_selectedChemical; }
    QJsonObject selectedSafety() const { return m_selectedSafety; }
    QJsonObject molecule() const { return m_molecule; }
    QJsonObject aiResult() const { return m_aiResult; }
    QString aiMarkdown() const { return m_aiResult.value(QStringLiteral("markdown")).toString(); }
    QString aiContextSummary() const { return m_aiResult.value(QStringLiteral("context_summary")).toString(); }
    bool aiBusy() const { return m_aiBusy; }
    int chatSessionId() const { return m_chatSessionId; }
    QJsonObject dashboard() const { return m_dashboard; }

    void setDark(bool dark);
    void setLocale(const QString &locale);
    void setFontScale(double fontScale);
    bool dark() const { return m_dark; }
    QString locale() const { return m_locale; }
    void setLocale(const QString &locale);
    void setFontScale(double scale);
    double fontScale() const { return m_fontScale; }

    EngineClient *engine() const { return m_engine; }

    // Starts the Python engine process (called once by the main window).
    Q_INVOKABLE void startEngine();

    // -- lab ------------------------------------------------------------------
    Q_INVOKABLE void resetLab(const QJsonObject &acid, const QJsonObject &base, const QString &indicator);
    Q_INVOKABLE void addBase(double volumeMl);
    Q_INVOKABLE void addDrops(int drops, double dropMl);
    Q_INVOKABLE void addToEquivalence();
    Q_INVOKABLE void fillBurette();
    Q_INVOKABLE void applyEquipment(const QJsonObject &params);
    Q_INVOKABLE void refreshLabState();
    Q_INVOKABLE void refreshDashboard();

    // -- pubchem ----------------------------------------------------------------
    Q_INVOKABLE void searchPubchem(const QString &query, const QString &inputType);
    Q_INVOKABLE void selectChemical(const QJsonObject &chemical);
    Q_INVOKABLE void addMaterialFromChemical(const QJsonObject &chemical, bool isAcid, bool isBase,
                                             const QVariant &ka, const QVariant &kb, const QString &category);
    Q_INVOKABLE void fetchMolecule(const QString &identifier, const QString &inputType);
    Q_INVOKABLE void fetchImage2d(const QString &identifier, const QString &inputType);

    // -- materials ----------------------------------------------------------------
    Q_INVOKABLE void refreshMaterials();
    Q_INVOKABLE void updateMaterial(int id, const QJsonObject &fields);
    Q_INVOKABLE void deleteMaterial(int id);
    Q_INVOKABLE void importMaterials(const QString &path);
    Q_INVOKABLE void exportMaterials(const QString &path, const QJsonArray &ids);

    // -- ai -----------------------------------------------------------------------
    Q_INVOKABLE void askAi(const QString &question);
    Q_INVOKABLE void newChatSession();
    Q_INVOKABLE void deleteChatSession(int sessionId);

    // -- history / reports / project ------------------------------------------------
    Q_INVOKABLE void refreshHistory();
    Q_INVOKABLE void openExperiment(int id);
    Q_INVOKABLE void deleteExperiment(int id);
    Q_INVOKABLE void saveCurrentExperiment(const QString &name);
    Q_INVOKABLE void exportReport(const QString &kind, const QString &path);
    Q_INVOKABLE void exportHistory(const QString &kind, const QString &path, int id);
    Q_INVOKABLE void saveProject(const QString &path);
    Q_INVOKABLE void loadProject(const QString &path);

    // -- settings ---------------------------------------------------------------------
    Q_INVOKABLE void applyAiSettings(const QJsonObject &params);
    Q_INVOKABLE void applyPubchemSettings(const QJsonObject &params);

    // -- QA / screenshots --------------------------------------------------------------
    Q_INVOKABLE void qaSeed();
    Q_INVOKABLE void setQaMolecule();
    Q_INVOKABLE void setQaAiResult();
    Q_INVOKABLE void setQaChemical();
    Q_INVOKABLE void setThemeAndLocale(bool dark, const QString &locale, double fontScale);

    void setSettings(const QSettings &settings);
    void setTestMode(bool testMode);

signals:
    void engineStateChanged();
    void busyChanged();
    void labStateChanged();
    void curveChanged();
    void contextChanged();
    void materialsChanged();
    void experimentsChanged();
    void selectedExperimentChanged();
    void pubchemResultsChanged();
    void selectedChemicalChanged();
    void selectedSafetyChanged();
    void moleculeChanged();
    void moleculeImageReady(const QString &dataUrl);
    void aiResultChanged();
    void aiBusyChanged();
    void chatSessionChanged();
    void dashboardChanged();
    void darkChanged();
    void localeChanged();
    void fontScaleChanged();
    void operationFinished(bool ok, const QString &message);
    void operationError(const QString &message);

private:
    enum class PendingKind {
        Dashboard,
        LabReset,
        LabAddBase,
        LabDrops,
        LabEquivalence,
        LabFill,
        LabEquipment,
        LabState,
        PubchemSearch,
        PubchemSafety,
        PubchemMolecule,
        PubchemImage2d,
        PubchemAddMaterial,
        MaterialsList,
        MaterialsImport,
        MaterialsExport,
        MaterialsUpdate,
        MaterialsDelete,
        AiAsk,
        AiNewSession,
        AiDeleteSession,
        HistoryList,
        HistoryGet,
        HistoryDelete,
        HistorySave,
        ReportExport,
        ReportExportHistory,
        ProjectSave,
        ProjectLoad,
        SettingsAi,
        SettingsPubchem,
        QaSeed,
    };

    struct Pending {
        PendingKind kind = PendingKind::Dashboard;
        QString context;          // e.g. pubchem input type
        QString identifier;       // pubchem/molecule identifier
        double number = 0.0;      // generic numeric param
        int numberId = 0;         // generic id param
    };

    int send(PendingKind kind, const QString &method, const QJsonObject &params);
    int send(PendingKind kind, const QString &method, const QJsonObject &params, const Pending &extra);
    void handleResult(int id, const QJsonObject &result);
    void handleFailure(int id, const QString &error);
    void applyLabResult(const QJsonObject &result);
    void decrementBusy();
    void persistSettings();

    EngineClient *m_engine = nullptr;
    QHash<int, Pending> m_pending;
    int m_busyCount = 0;
    bool m_aiBusy = false;
    int m_chatSessionId = 0;
    bool m_testMode = false;

    QJsonObject m_labState;
    QJsonObject m_curve;
    QJsonObject m_context;
    QJsonArray m_materials;
    QJsonArray m_experiments;
    QJsonObject m_selectedExperiment;
    QJsonArray m_pubchemResults;
    QJsonObject m_selectedChemical;
    QJsonObject m_selectedSafety;
    QJsonObject m_molecule;
    QJsonObject m_aiResult;
    QJsonObject m_dashboard;

    bool m_dark = true;
    QString m_locale = QStringLiteral("fa");
    double m_fontScale = 1.0;
    QString m_engineError;
};
