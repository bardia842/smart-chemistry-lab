import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    readonly property var ctx: bridge ? bridge.context : ({})
    readonly property var state: bridge ? bridge.labState : ({})
    readonly property var curve: bridge ? bridge.curve : ({})

    property string lastExportPath: ""
    property string statusMessage: ""

    function num(v, digits) {
        if (v === undefined || v === null || isNaN(Number(v)))
            return "—"
        return Number(v).toFixed(digits === undefined ? 2 : digits)
    }

    function exportWith(kind, path) {
        if (!path || path.trim().length === 0) {
            root.statusMessage = Theme.tr("Enter a destination path first.", "ابتدا مسیر مقصد را وارد کنید.")
            return
        }
        var finalPath = path.trim()
        var ext = kind === "excel" ? "xlsx" : kind === "chartpng" ? "png" : kind
        if (!finalPath.toLowerCase().endsWith("." + ext))
            finalPath = finalPath + "." + ext
        root.lastExportPath = finalPath
        bridge.exportReport(kind, finalPath)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spLg

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spLg

            // Live experiment summary
            AppCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1.2

                Text {
                    text: Theme.tr("Current experiment summary", "خلاصه آزمایش جاری")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.section.size
                    font.weight: Theme.section.weight
                }

                GridLayout {
                    columns: 2
                    columnSpacing: Theme.spXl
                    rowSpacing: Theme.spSm
                    Layout.fillWidth: true

                    Text { text: Theme.tr("Acid", "اسید"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: (ctx.acid_name || "—") + " · " + root.num(ctx.acid_concentration, 3) + " mol/L · " + root.num(ctx.acid_volume_ml, 1) + " mL"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                    Text { text: Theme.tr("Base", "باز"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: (ctx.base_name || "—") + " · " + root.num(ctx.base_concentration, 3) + " mol/L"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                    Text { text: Theme.tr("Added volume", "حجم افزوده"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: root.num(ctx.base_volume_ml, 2) + " mL"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                    Text { text: "pH"; color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: root.num(state.ph, 3); color: Theme.primary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 700 }

                    Text { text: Theme.tr("Equivalence point", "نقطه هم‌ارزی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: root.num(ctx.equivalence_volume_ml, 2) + " mL · pH " + root.num(state.equivalence_ph, 2); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                    Text { text: Theme.tr("Indicator", "شناساگر"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: root.val(ctx.indicator); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.body.size }

                    Text { text: Theme.tr("Temperature", "دما"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: root.num(ctx.temperature_c, 1) + " °C"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }
                }

                TitrationChart {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 190
                    volumes: curve.volumes || []
                    phValues: curve.ph || []
                    equivalenceMl: curve.equivalence_ml || 0
                    equivalencePh: curve.equivalence_ph || 0
                }
            }

            // Export panel
            AppCard {
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Text {
                    text: Theme.tr("Export current experiment", "خروجی آزمایش جاری")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.section.size
                    font.weight: Theme.section.weight
                }
                Text {
                    text: Theme.tr("Reports are generated by the Python engine from real titration data.",
                                    "گزارش‌ها توسط موتور پایتون و از داده‌های واقعی تیتراسیون ساخته می‌شوند.")
                    color: Theme.textMuted
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                AppComboBox {
                    id: kindCombo
                    Layout.fillWidth: true
                    label: Theme.tr("Report type", "نوع گزارش")
                    model: ["pdf", "json", "csv", "excel", "chartpng"]
                    currentIndex: 0
                }

                AppTextField {
                    id: pathField
                    Layout.fillWidth: true
                    label: Theme.tr("Destination path", "مسیر مقصد")
                    placeholderText: "C:\\Reports\\titration"
                    helperText: Theme.tr("Extension is added automatically.", "پسوند فایل به‌صورت خودکار افزوده می‌شود.")
                }

                AppButton {
                    text: Theme.t("export")
                    variant: "primary"
                    Layout.fillWidth: true
                    onClicked: root.exportWith(kindCombo.currentText, pathField.text)
                }

                Text {
                    visible: root.statusMessage.length > 0
                    text: root.statusMessage
                    color: Theme.warning
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: Theme.border
                }

                Text {
                    text: Theme.tr("Project file", "فایل پروژه")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.subheading.size
                    font.weight: Theme.subheading.weight
                }
                Text {
                    text: Theme.tr("Save or reopen the full experiment state as a portable project file.",
                                    "وضعیت کامل آزمایش را به‌صورت فایل پروژه قابل‌حمل ذخیره یا باز کنید.")
                    color: Theme.textMuted
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spSm

                    AppButton {
                        text: Theme.tr("Save project", "ذخیره پروژه")
                        variant: "secondary"
                        Layout.fillWidth: true
                        onClicked: projectSaveDialog.open()
                    }
                    AppButton {
                        text: Theme.tr("Open project", "بازکردن پروژه")
                        variant: "ghost"
                        Layout.fillWidth: true
                        onClicked: projectLoadDialog.open()
                    }
                }
            }
        }

        AppCard {
            Layout.fillWidth: true

            Text {
                text: Theme.tr("Export formats", "قالب‌های خروجی")
                color: Theme.textPrimary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.section.size
                font.weight: Theme.section.weight
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spMd

                Repeater {
                    model: [
                        { "kind": "pdf", "fa": "گزارش PDF علمی با نمودار و خلاصه دستیار", "en": "Scientific PDF report with chart + assistant summary" },
                        { "kind": "json", "fa": "داده ساخت‌یافته آزمایش (JSON)", "en": "Structured experiment data (JSON)" },
                        { "kind": "csv", "fa": "جدول نقاط تیتراسیون (CSV)", "en": "Titration points table (CSV)" },
                        { "kind": "excel", "fa": "کاربرگ اکسل با داده و نمودار", "en": "Excel workbook with data + chart" },
                        { "kind": "chartpng", "fa": "تصویر نمودار تیتراسیون (PNG)", "en": "Titration chart image (PNG)" }
                    ]

                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true
                        implicitHeight: 92
                        radius: Theme.radius
                        color: Theme.elevated
                        border.color: kindCombo.currentText === modelData.kind ? Theme.primary : Theme.border
                        border.width: kindCombo.currentText === modelData.kind ? 2 : 1

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: Theme.spMd
                            spacing: Theme.spXs

                            Text {
                                text: modelData.kind.toUpperCase()
                                color: Theme.primary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.subheading.size
                                font.weight: 700
                            }
                            Text {
                                text: Theme.rtl ? modelData.fa : modelData.en
                                color: Theme.textSecondary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.caption.size
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: kindCombo.currentIndex = index
                        }
                    }
                }
            }
        }
    }

    AppDialog {
        id: projectSaveDialog
        titleText: Theme.tr("Save project file", "ذخیره فایل پروژه")
        confirmText: Theme.t("save")

        AppTextField {
            id: projectSavePathField
            Layout.fillWidth: true
            label: Theme.tr("Destination path", "مسیر مقصد")
            placeholderText: "C:\\Projects\\titration.sclproj.json"
        }

        onConfirmed: {
            var path = projectSavePathField.text.trim()
            if (path.length > 0)
                bridge.saveProject(path)
        }
    }

    AppDialog {
        id: projectLoadDialog
        titleText: Theme.tr("Open project file", "بازکردن فایل پروژه")
        confirmText: Theme.t("open")

        AppTextField {
            id: projectLoadPathField
            Layout.fillWidth: true
            label: Theme.tr("Project file path", "مسیر فایل پروژه")
            placeholderText: "C:\\Projects\\titration.sclproj.json"
        }

        onConfirmed: {
            var path = projectLoadPathField.text.trim()
            if (path.length > 0)
                bridge.loadProject(path)
        }
    }

    function val(v) {
        return (v === undefined || v === null || v === "") ? "—" : String(v)
    }

    Component.onCompleted: if (bridge) bridge.refreshDashboard()

    Connections {
        target: bridge
        function onOperationFinished(ok, message) {
            root.statusMessage = message
        }
    }
}
