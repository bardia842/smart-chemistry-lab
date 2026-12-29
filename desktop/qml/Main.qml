import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

ApplicationWindow {
    id: window

    visible: true
    width: 1440
    height: 900
    minimumWidth: 1080
    minimumHeight: 700
    title: Theme.t("app_title")
    color: Theme.background

    property int currentPage: 0
    property bool sidebarCollapsed: false
    property var visitedPages: [true, false, false, false, false, false, false, false, false]

    // Push host-side theme/locale/fontScale into the Theme singleton. The
    // `bridge` context property resolves here (all pages use it for data),
    // while reading a C++ singleton from inside Theme.qml did not.
    Binding { target: Theme; property: "dark"; value: bridge.dark; when: typeof bridge !== "undefined" }
    Binding { target: Theme; property: "locale"; value: bridge.locale; when: typeof bridge !== "undefined" }
    Binding { target: Theme; property: "fontScale"; value: bridge.fontScale; when: typeof bridge !== "undefined" }

    readonly property var pageDefs: [
        { "key": "dashboard",  "icon": "dashboard", "titleKey": "nav_dashboard" },
        { "key": "lab",        "icon": "flask",     "titleKey": "nav_lab" },
        { "key": "pubchem",    "icon": "book",      "titleKey": "nav_pubchem" },
        { "key": "materials",  "icon": "database",  "titleKey": "nav_materials" },
        { "key": "molecule",   "icon": "molecule",  "titleKey": "nav_molecule" },
        { "key": "assistant",  "icon": "chat",      "titleKey": "nav_assistant" },
        { "key": "history",    "icon": "history",   "titleKey": "nav_history" },
        { "key": "reports",    "icon": "report",    "titleKey": "nav_reports" },
        { "key": "settings",   "icon": "settings",  "titleKey": "nav_settings" }
    ]
    readonly property string currentTitle: Theme.t(pageDefs[currentPage].titleKey)
    readonly property string currentKey: pageDefs[currentPage].key

    function showPageByName(name) {
        for (var i = 0; i < pageDefs.length; i++) {
            if (pageDefs[i].key === name) {
                if (currentPage !== i)
                    currentPage = i
                return
            }
        }
    }

    function qaSeed() {
        if (bridge)
            bridge.qaSeed()
    }

    function markVisited(index) {
        if (!visitedPages[index]) {
            var copy = visitedPages.slice()
            copy[index] = true
            visitedPages = copy
        }
    }

    onCurrentPageChanged: markVisited(currentPage)

    // RTL mirroring for the whole shell (sidebar lands on the right in fa).
    LayoutMirroring.enabled: Theme.rtl
    LayoutMirroring.childrenInherit: true

    Component.onCompleted: {
        if (bridge)
            bridge.startEngine()
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ---- Sidebar -------------------------------------------------------------
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: window.sidebarCollapsed ? 76 : 238
            Behavior on Layout.preferredWidth { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
            color: Theme.surface
            border.color: Theme.border
            border.width: 0

            Rectangle {
                anchors.right: Theme.rtl ? undefined : parent.right
                anchors.left: Theme.rtl ? parent.left : undefined
                width: 1
                height: parent.height
                color: Theme.border
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: Theme.spMd
                spacing: Theme.spSm

                // Brand
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    Layout.preferredHeight: 52

                    Rectangle {
                        width: 40
                        height: 40
                        radius: Theme.radiusSm
                        color: Theme.primary

                        AppIcon {
                            anchors.centerIn: parent
                            name: "flask"
                            color: Theme.textOnPrimary
                            iconSize: 22
                        }
                    }

                    Text {
                        visible: !window.sidebarCollapsed
                        text: Theme.t("app_title")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.subheading.size
                        font.weight: 700
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                        leftPadding: Theme.spSm
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: Theme.border
                }

                // Navigation
                Repeater {
                    model: window.pageDefs

                    delegate: Rectangle {
                        required property int index
                        required property var modelData
                        readonly property bool active: window.currentPage === index

                        Layout.fillWidth: true
                        implicitHeight: 44
                        radius: Theme.radiusSm
                        color: active ? Theme.elevated : (navMouse.hovered ? Theme.elevated : "transparent")
                        opacity: active ? 1 : 0.92

                        Behavior on color { ColorAnimation { duration: Theme.animFast } }

                        // active indicator bar
                        Rectangle {
                            visible: active
                            anchors.left: Theme.rtl ? parent.right : parent.left
                            anchors.verticalCenter: parent.verticalCenter
                            width: 4
                            height: 24
                            radius: 2
                            color: Theme.primary
                        }

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: Theme.spMd
                            anchors.rightMargin: Theme.spMd
                            spacing: Theme.spMd

                            AppIcon {
                                name: modelData.icon
                                color: active ? Theme.primary : Theme.textSecondary
                                iconSize: 20
                            }

                            Text {
                                visible: !window.sidebarCollapsed
                                text: Theme.t(modelData.titleKey)
                                color: active ? Theme.textPrimary : Theme.textSecondary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.body.size
                                font.weight: active ? 700 : 500
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }

                        MouseArea {
                            id: navMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: window.currentPage = index
                        }
                    }
                }

                Item { Layout.fillHeight: true }

                // Engine status
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spSm
                    visible: !window.sidebarCollapsed

                    Rectangle {
                        width: 9
                        height: 9
                        radius: 5
                        color: !bridge ? Theme.textMuted
                              : bridge.engineReady ? Theme.success
                              : bridge.engineError.length > 0 ? Theme.danger : Theme.warning
                    }

                    Text {
                        text: !bridge ? "—"
                              : bridge.engineReady ? Theme.t("engine_connected")
                              : bridge.engineError.length > 0 ? Theme.t("engine_error")
                              : Theme.t("engine_connecting")
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.caption.size
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                }

                // Collapse toggle
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 40
                    radius: Theme.radiusSm
                    color: collapseMouse.hovered ? Theme.elevated : "transparent"

                    Text {
                        anchors.centerIn: parent
                        text: window.sidebarCollapsed ? (Theme.rtl ? "‹" : "›") : (Theme.rtl ? "›" : "‹")
                        color: Theme.textSecondary
                        font.pixelSize: Theme.pageTitle.size
                        font.weight: 700
                    }

                    MouseArea {
                        id: collapseMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: window.sidebarCollapsed = !window.sidebarCollapsed
                    }
                }
            }
        }

        // ---- Content --------------------------------------------------------------
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            // Header bar: title + breadcrumb
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 64
                color: Theme.surface
                border.color: Theme.border
                border.width: 0

                Rectangle {
                    anchors.bottom: parent.bottom
                    width: parent.width
                    height: 1
                    color: Theme.border
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: Theme.spLg
                    anchors.rightMargin: Theme.spLg
                    spacing: Theme.spMd

                    ColumnLayout {
                        spacing: 0
                        Layout.fillWidth: true

                        Text {
                            text: window.currentTitle
                            color: Theme.textPrimary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.pageTitle.size
                            font.weight: Theme.pageTitle.weight
                        }
                        Text {
                            text: Theme.tr("Home", "خانه") + "  /  " + window.currentTitle
                            color: Theme.textMuted
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.caption.size
                        }
                    }

                    // Theme toggle
                    Rectangle {
                        width: 38
                        height: 38
                        radius: Theme.radiusSm
                        color: themeMouse.hovered ? Theme.elevated : "transparent"

                        Text {
                            anchors.centerIn: parent
                            text: Theme.dark ? "☀" : "☾"
                            color: Theme.textSecondary
                            font.pixelSize: 18
                        }

                        MouseArea {
                            id: themeMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: if (bridge) bridge.dark = !bridge.dark
                        }
                    }

                    // Busy indicator
                    RowLayout {
                        visible: bridge && bridge.busy
                        spacing: Theme.spXs

                        Text {
                            id: busySpinner
                            text: "◌"
                            color: Theme.primary
                            font.pixelSize: Theme.body.size
                            RotationAnimation on rotation {
                                running: busySpinner.visible
                                loops: Animation.Infinite
                                from: 0; to: 360; duration: 900
                            }
                        }
                        Text {
                            text: Theme.t("loading")
                            color: Theme.textMuted
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.caption.size
                        }
                    }
                }
            }

            // Pages (lazy-loaded, state preserved once visited)
            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: window.currentPage

                Item {
                    Loader {
                        id: dashboardLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[0]
                        sourceComponent: dashboardComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                    }
                }
                Item {
                    Loader {
                        id: labLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[1]
                        sourceComponent: labComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                    }
                }
                Item {
                    Loader {
                        id: pubchemLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[2]
                        sourceComponent: pubchemComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                    }
                }
                Item {
                    Loader {
                        id: materialsLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[3]
                        sourceComponent: materialsComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                    }
                }
                Item {
                    Loader {
                        id: moleculeLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[4]
                        sourceComponent: moleculeComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                    }
                }
                Item {
                    Loader {
                        id: assistantLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[5]
                        sourceComponent: assistantComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        onLoaded: window.trySeedAssistant()
                    }
                }
                Item {
                    Loader {
                        id: historyLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[6]
                        sourceComponent: historyComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                    }
                }
                Item {
                    Loader {
                        id: reportsLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[7]
                        sourceComponent: reportsComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                    }
                }
                Item {
                    Loader {
                        id: settingsLoader
                        anchors.fill: parent
                        asynchronous: true
                        active: window.visitedPages[8]
                        sourceComponent: settingsComponent
                        opacity: status === Loader.Ready ? 1 : 0
                        scale: status === Loader.Ready ? 1 : 0.985
                        Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                    }
                }
            }
        }
    }

    // Page components
    Component { id: dashboardComponent; DashboardPage { onNavigate: function(page) { window.showPageByName(page) } } }
    Component { id: labComponent; LabPage {} }
    Component { id: pubchemComponent; PubChemPage { onViewMolecule: function(identifier, inputType) {
        window.showPageByName("molecule")
        Qt.callLater(function() {
            if (moleculeLoader.item && moleculeLoader.item.loadCompound)
                moleculeLoader.item.loadCompound(identifier, inputType)
        })
    } } }
    Component { id: materialsComponent; MaterialsPage {} }
    Component { id: moleculeComponent; MoleculePage {} }
    Component { id: assistantComponent; AssistantPage {} }
    Component { id: historyComponent; HistoryPage {} }
    Component { id: reportsComponent; ReportsPage {} }
    Component { id: settingsComponent; SettingsPage {} }

    Toast {
        id: toast
        anchors.right: parent.right
        anchors.rightMargin: Theme.spLg
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.spLg
        z: 100
        onDismissed: message = ""
    }

    function trySeedAssistant() {
        if (!bridge || !assistantLoader.item)
            return
        var md = bridge.aiMarkdown
        if (md && md.length > 0)
            assistantLoader.item.seedQa(Theme.tr("Explain the reaction with its balanced equation",
                                                  "واکنش را با معادله موازنه‌شده توضیح بده"), md)
    }

    Connections {
        target: bridge
        function onOperationFinished(ok, message) {
            toast.show(message, ok ? "success" : "info")
        }
        function onOperationError(message) {
            toast.show(message, "error")
        }
        function onAiResultChanged() {
            window.trySeedAssistant()
        }
    }
}
