#include "app_bridge.h"
#include "engine_client.h"

#include <QCommandLineOption>
#include <QCommandLineParser>
#include <QDebug>
#include <QFontDatabase>
#include <QGuiApplication>
#include <QImage>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQmlEngine>
#include <QQuickStyle>
#include <QQuickWindow>
#include <QTimer>

namespace {

void registerBundledFonts()
{
    const QStringList fontFiles = {
        QStringLiteral(":/fonts/Vazirmatn-Regular.ttf"),
        QStringLiteral(":/fonts/Vazirmatn-Medium.ttf"),
        QStringLiteral(":/fonts/Vazirmatn-SemiBold.ttf"),
        QStringLiteral(":/fonts/Vazirmatn-Bold.ttf"),
    };
    for (const QString &file : fontFiles) {
        const int id = QFontDatabase::addApplicationFont(file);
        if (id >= 0) {
            const QStringList families =
                QFontDatabase::applicationFontFamilies(id);
            if (!families.isEmpty()) {
                QFont font = QGuiApplication::font();
                font.setFamily(families.first());
                QGuiApplication::setFont(font);
            }
        }
    }
}

} // namespace

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setOrganizationName(QStringLiteral("SmartChemistryLab"));
    QGuiApplication::setApplicationName(QStringLiteral("Smart Chemistry Lab"));
    QGuiApplication::setApplicationVersion(QStringLiteral("2.0.0"));
    QQuickStyle::setStyle(QStringLiteral("Basic"));

    QCommandLineParser parser;
    parser.setApplicationDescription(QStringLiteral("Smart Chemistry Lab desktop"));
    parser.addHelpOption();
    parser.addVersionOption();

    const QCommandLineOption screenshotOption(
        QStringList{QStringLiteral("screenshot")},
        QCoreApplication::translate("main", "Capture a PNG screenshot of the named page and exit"),
        QStringLiteral("file"));
    parser.addOption(screenshotOption);

    const QCommandLineOption pageOption(
        QStringList{QStringLiteral("page")},
        QCoreApplication::translate("main", "Page to show in screenshot mode (dashboard|lab|pubchem|materials|molecule|assistant|history|reports|settings)"),
        QStringLiteral("name"));
    parser.addOption(pageOption);

    const QCommandLineOption themeOption(
        QStringList{QStringLiteral("theme")},
        QCoreApplication::translate("main", "dark|light (screenshot mode)"),
        QStringLiteral("name"), QStringLiteral("dark"));
    parser.addOption(themeOption);

    const QCommandLineOption localeOption(
        QStringList{QStringLiteral("locale")},
        QCoreApplication::translate("main", "fa|en (screenshot mode)"),
        QStringLiteral("name"), QStringLiteral("fa"));
    parser.addOption(localeOption);

    const QCommandLineOption dbOption(
        QStringList{QStringLiteral("db")},
        QCoreApplication::translate("main", "SQLite database path for the Python engine"),
        QStringLiteral("path"));
    parser.addOption(dbOption);

    const QCommandLineOption fontScaleOption(
        QStringList{QStringLiteral("font-scale")},
        QCoreApplication::translate("main", "UI font scale 0.85-1.4 (screenshot mode)"),
        QStringLiteral("scale"), QStringLiteral("1.0"));
    parser.addOption(fontScaleOption);

    parser.process(app);

    const bool screenshotMode = parser.isSet(screenshotOption);
    const QString screenshotPath = parser.value(screenshotOption);
    const double fontScale = parser.value(fontScaleOption).toDouble();

    registerBundledFonts();

    AppBridge bridge;
    bridge.setTestMode(screenshotMode || parser.isSet(dbOption));

    QSettings settings;
    bridge.setSettings(settings);

    if (!parser.value(dbOption).isEmpty())
        bridge.engine()->setDbPath(parser.value(dbOption));

    if (screenshotMode) {
        bool ok = false;
        const double scale = parser.value(fontScaleOption).toDouble(&ok);
        bridge.setThemeAndLocale(parser.value(themeOption) == QStringLiteral("light") ? false : true,
                                 parser.value(localeOption), ok ? scale : 1.0);
    }

    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("bridge"), &bridge);
    // The Theme singleton lives in its own context where the `bridge`
    // context property is not reliably visible, so also register the bridge
    // as a typed QML singleton (referenced as `Bridge` from Theme.qml).
    qmlRegisterType<AppBridge>("SmartChemistryLab", 1, 0, "AppBridge");
    qmlRegisterSingletonInstance(&bridge, "SmartChemistryLab", 1, 0, "Bridge");
    qDebug() << "[diag] bridge.dark=" << bridge.dark()
             << "bridge.locale=" << bridge.locale()
             << "bridge.fontScale=" << bridge.fontScale();

    // The QML module files keep their source-relative path below the module
    // URI directory (e.g. /qt/qml/SmartChemistryLab/qml/Main.qml). Try the
    // known candidates so startup is robust across Qt resource layouts.
    const QStringList urlCandidates = {
        QStringLiteral("qrc:/qt/qml/SmartChemistryLab/qml/Main.qml"),
        QStringLiteral("qrc:/qt/qml/SmartChemistryLab/Main.qml"),
        QStringLiteral("qrc:/SmartChemistryLab/qml/Main.qml"),
        QStringLiteral("qrc:/SmartChemistryLab/Main.qml"),
    };
    QObject::connect(
        &engine, &QQmlApplicationEngine::objectCreationFailed, &app,
        []() { QCoreApplication::exit(-1); }, Qt::QueuedConnection);
    for (const QString &candidate : urlCandidates) {
        engine.load(QUrl(candidate));
        if (!engine.rootObjects().isEmpty()) {
            qDebug() << "Loaded QML from" << candidate;
            break;
        }
    }

    if (engine.rootObjects().isEmpty())
        return -1;

    if (screenshotMode) {
        QObject *root = engine.rootObjects().first();
        const QString pageName = parser.value(pageOption).isEmpty()
                                     ? QStringLiteral("dashboard")
                                     : parser.value(pageOption);
        QMetaObject::invokeMethod(root, "showPageByName",
                                  Q_ARG(QVariant, QVariant(pageName)));
        QMetaObject::invokeMethod(root, "qaSeed");
        // Wait for the engine + first paint, then grab the window.
        QTimer::singleShot(4500, &app, [&]() {
            // Ensure the target page is visible and painted.
            QMetaObject::invokeMethod(root, "showPageByName",
                                      Q_ARG(QVariant, QVariant(pageName)));
            QTimer::singleShot(700, &app, [&]() {
                QQuickWindow *window = qobject_cast<QQuickWindow *>(root);
                if (window) {
                    const QImage image = window->grabWindow();
                    const bool saved = image.save(screenshotPath);
                    QCoreApplication::exit(saved ? 0 : 2);
                } else {
                    QCoreApplication::exit(3);
                }
            });
        });
    }

    return app.exec();
}
