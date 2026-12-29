import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    readonly property var experiments: bridge ? bridge.experiments : []
    readonly property var selected: bridge ? bridge.selectedExperiment : ({})
    property var selectedRow: null
    property string filterText: ""

    function val(v) {
        return (v === undefined || v === null || v === "") ? "—" : String(v)
    }
    function num(v, digits) {
        if (v === undefined || v === null || isNaN(Number(v)))
            return "—"
        return Number(v).toFixed(digits === undefined ? 2 : digits)
    }
    function filtered() {
        if (filterText.length === 0)
            return experiments
        var q = filterText.toLowerCase()
        return experiments.filter(function(e) {
            return (e.name || "").toLowerCase().indexOf(q) >= 0
                || ((e.context && e.context.acid_name) || "").toLowerCase().indexOf(q) >= 0
        })
    }
    function pointsAsVolumes(points) {
        var out = []
        if (!points)
            return out
        for (var i = 0; i < points.length; i++)
            if (points[i] && points[i].length >= 2)
                out.push(Number(points[i][0]))
        return out
    }
    function pointsAsPh(points) {
        var out = []
        if (!points)
            return out
        for (var i = 0; i < points.length; i++)
            if (points[i] && points[i].length >= 2)
                out.push(Number(points[i][1]))
        return out
    }

    RowLayout {
        anchors.fill: parent
        spacing: Theme.spLg

        // ---- Experiment list ---------------------------------------------------
        AppCard {
            Layout.fillHeight: true
            Layout.preferredWidth: 1.2
            Layout.fillWidth: true

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spMd

                ColumnLayout {
                    spacing: Theme.spXs
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Experiment history", "تاریخچه آزمایش‌ها")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }
                    Text {
                        text: experiments.length + " " + Theme.tr("saved experiment(s)", "آزمایش ذخیره‌شده")
                        color: Theme.textMuted
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.caption.size
                    }
                }

                AppTextField {
                    id: filterField
                    Layout.preferredWidth: 200
                    placeholderText: Theme.t("search")
                    onTextEdited: root.filterText = text
                }

                AppButton {
                    text: Theme.tr("Refresh", "به‌روزرسانی")
                    variant: "secondary"
                    onClicked: bridge.refreshHistory()
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: Theme.border
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spMd

                Text { text: Theme.tr("Name", "نام"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.fillWidth: true }
                Text { text: Theme.tr("Date", "تاریخ"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 160 }
                Text { text: Theme.tr("Points", "نقاط"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 60; horizontalAlignment: Text.AlignHCenter }
                Text { text: Theme.tr("Last pH", "آخرین pH"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 90; horizontalAlignment: Text.AlignHCenter }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: Theme.border
            }

            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: root.filtered()
                boundsBehavior: Flickable.StopAtBounds

                ScrollBar.vertical: ScrollBar {
                    policy: ScrollBar.AsNeeded
                    visible: parent.contentHeight > parent.height
                }

                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    width: ListView.view.width
                    height: 52
                    radius: Theme.radiusSm
                    color: (root.selectedRow && root.selectedRow.id === modelData.id)
                           ? Theme.elevated : (index % 2 === 0 ? "transparent" : Theme.elevated)

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: Theme.spMd
                        anchors.rightMargin: Theme.spMd
                        spacing: Theme.spMd

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1

                            Text {
                                text: root.val(modelData.name)
                                color: Theme.textPrimary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.body.size
                                font.weight: 600
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            Text {
                                text: ((modelData.context && modelData.context.acid_name) || "—") + " ← "
                                      + ((modelData.context && modelData.context.base_name) || "—")
                                color: Theme.textMuted
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.caption.size
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }

                        Text { text: root.val(modelData.created_at); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; Layout.preferredWidth: 160 }
                        Text { text: String(modelData.points_count !== undefined ? modelData.points_count : "—"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; Layout.preferredWidth: 60; horizontalAlignment: Text.AlignHCenter }
                        Text { text: modelData.last_ph !== undefined && modelData.last_ph !== null ? root.num(modelData.last_ph, 2) : "—"; color: Theme.primary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 700; Layout.preferredWidth: 90; horizontalAlignment: Text.AlignHCenter }
                    }

                    MouseArea {
                        anchors.fill: parent
                        onClicked: {
                            root.selectedRow = modelData
                            bridge.openExperiment(modelData.id)
                        }
                    }
                }
            }

            Text {
                visible: root.filtered().length === 0
                text: Theme.tr("No experiments found. Save one from the virtual lab page.",
                                "آزمایشی یافت نشد. از صفحه آزمایشگاه مجازی یک آزمایش ذخیره کنید.")
                color: Theme.textMuted
                font.family: Theme.fontFamily
                font.pixelSize: Theme.secondary.size
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
            }
        }

        // ---- Detail -------------------------------------------------------------
        AppCard {
            Layout.fillHeight: true
            Layout.preferredWidth: 1
            Layout.minimumWidth: 340

            Text {
                text: (selected.project && selected.project.name) || Theme.tr("Experiment details", "جزئیات آزمایش")
                color: Theme.textPrimary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.pageTitle.size
                font.weight: Theme.pageTitle.weight
                elide: Text.ElideRight
                Layout.fillWidth: true
            }

            Text {
                text: ((selected.context && selected.context.acid_name) || "—") + " ← " + ((selected.context && selected.context.base_name) || "—")
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.body.size
            }

            GridLayout {
                columns: 2
                columnSpacing: Theme.spXl
                rowSpacing: Theme.spSm
                Layout.fillWidth: true

                Text { text: Theme.tr("Acid concentration", "غلظت اسید"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                Text { text: root.num(selected.context ? selected.context.acid_concentration : null, 3) + " mol/L"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                Text { text: Theme.tr("Acid volume", "حجم اسید"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                Text { text: root.num(selected.context ? selected.context.acid_volume_ml : null, 1) + " mL"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                Text { text: Theme.tr("Base concentration", "غلظت باز"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                Text { text: root.num(selected.context ? selected.context.base_concentration : null, 3) + " mol/L"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                Text { text: Theme.tr("Indicator", "شناساگر"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                Text { text: root.val(selected.context ? selected.context.indicator : null); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.body.size }

                Text { text: Theme.tr("Measured points", "نقاط اندازه‌گیری"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                Text { text: String((selected.points || []).length); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }
            }

            TitrationChart {
                Layout.fillWidth: true
                Layout.fillHeight: true
                volumes: root.pointsAsVolumes(selected.points)
                phValues: root.pointsAsPh(selected.points)
                equivalenceMl: selected.context ? (selected.context.equivalence_volume_ml || 0) : 0
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spSm

                AppButton {
                    text: Theme.tr("Export JSON", "خروجی JSON")
                    variant: "secondary"
                    enabled: selected.project !== undefined
                    onClicked: historyExportDialog.open()
                }
                AppButton {
                    text: Theme.tr("Export CSV", "خروجی CSV")
                    variant: "secondary"
                    enabled: selected.project !== undefined
                    onClicked: historyExportDialog.open()
                }

                Item { Layout.fillWidth: true }

                AppButton {
                    text: Theme.t("delete")
                    variant: "danger"
                    enabled: selected.project !== undefined
                    onClicked: deleteHistoryDialog.open()
                }
            }
        }
    }

    AppDialog {
        id: historyExportDialog
        titleText: Theme.tr("Export experiment", "خروجی آزمایش")
        confirmText: Theme.t("export")

        AppComboBox {
            id: historyKindCombo
            Layout.fillWidth: true
            label: Theme.tr("Format", "قالب")
            model: ["json", "csv"]
        }
        AppTextField {
            id: historyPathField
            Layout.fillWidth: true
            label: Theme.tr("Destination path", "مسیر مقصد")
            placeholderText: "C:\\data\\experiment.json"
        }

        onConfirmed: {
            var path = historyPathField.text.trim()
            if (path.length === 0 || !selected.project)
                return
            var ext = historyKindCombo.currentText
            if (!path.toLowerCase().endsWith("." + ext))
                path = path + "." + ext
            bridge.exportHistory(ext, path, selected.project.id)
        }
    }

    AppDialog {
        id: deleteHistoryDialog
        titleText: Theme.tr("Delete experiment", "حذف آزمایش")
        confirmText: Theme.t("delete")

        Text {
            text: selected.project && selected.project.name
                  ? Theme.tr("Delete \"%1\" permanently?".arg(selected.project.name),
                             "\"%1\" برای همیشه حذف شود؟".arg(selected.project.name))
                  : ""
            color: Theme.textPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.body.size
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        onConfirmed: if (selected.project) bridge.deleteExperiment(selected.project.id)
    }

    Component.onCompleted: if (bridge) bridge.refreshHistory()

    Connections {
        target: bridge
        function onSelectedExperimentChanged() {
            if (selected.project)
                root.selectedRow = selected.project
            if (selected.project && listCurrentIndex(root.experiments, selected.project.id) >= 0) {}
        }
    }

    function listCurrentIndex(arr, id) {
        for (var i = 0; i < arr.length; i++)
            if (arr[i].id === id)
                return i
        return -1
    }
}
