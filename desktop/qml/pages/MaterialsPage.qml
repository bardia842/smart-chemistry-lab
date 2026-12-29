import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    readonly property var materials: bridge ? bridge.materials : []
    property var selectedMaterial: null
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
            return materials
        var q = filterText.toLowerCase()
        return materials.filter(function(m) {
            return (m.name || "").toLowerCase().indexOf(q) >= 0
                || (m.formula || "").toLowerCase().indexOf(q) >= 0
                || (m.category || "").toLowerCase().indexOf(q) >= 0
        })
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spLg

        AppCard {
            Layout.fillWidth: true

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spMd

                ColumnLayout {
                    spacing: Theme.spXs
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Saved materials", "مواد ذخیره‌شده")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }
                    Text {
                        text: Theme.tr("Local chemical bank — synced from PubChem searches and manual imports.",
                                        "بانک محلی مواد شیمیایی — هم‌گام با جستجوهای PubChem و ورود دستی داده.")
                        color: Theme.textMuted
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.caption.size
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }

                AppTextField {
                    id: filterField
                    Layout.preferredWidth: 220
                    placeholderText: Theme.t("search")
                    onTextEdited: root.filterText = text
                }

                AppButton {
                    text: Theme.t("import")
                    variant: "secondary"
                    onClicked: importDialog.open()
                }
                AppButton {
                    text: Theme.t("export")
                    variant: "secondary"
                    onClicked: exportDialog.open()
                }
            }
        }

        AppCard {
            Layout.fillWidth: true
            Layout.fillHeight: true

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spMd

                Text { text: Theme.tr("Name", "نام"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 200; Layout.minimumWidth: 140 }
                Text { text: Theme.tr("Formula", "فرمول"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 120 }
                Text { text: Theme.tr("Molar mass", "جرم مولی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 120 }
                Text { text: Theme.tr("Category", "دسته"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 110 }
                Text { text: Theme.tr("Source", "منبع"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 100 }
                Text { text: Theme.tr("Type", "نوع"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 110 }
                Item { Layout.fillWidth: true }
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
                    height: 48
                    radius: Theme.radiusSm
                    color: (root.selectedMaterial && root.selectedMaterial.id === modelData.id)
                           ? Theme.elevated : (index % 2 === 0 ? "transparent" : Theme.elevated)

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: Theme.spMd
                        anchors.rightMargin: Theme.spMd
                        spacing: Theme.spMd

                        Text { text: root.val(modelData.name); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.table.size; font.weight: 600; elide: Text.ElideRight; Layout.preferredWidth: 200; Layout.minimumWidth: 140 }
                        Text { text: root.val(modelData.formula); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; Layout.preferredWidth: 120 }
                        Text { text: modelData.molar_mass !== undefined && modelData.molar_mass !== null ? root.num(modelData.molar_mass, 3) + (Theme.rtl ? " گرم بر مول" : " g/mol") : "—"; color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; Layout.preferredWidth: 120 }
                        Text { text: root.val(modelData.category); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.table.size; Layout.preferredWidth: 110 }
                        Text { text: root.val(modelData.source); color: Theme.textMuted; font.family: Theme.fontFamily; font.pixelSize: Theme.table.size; Layout.preferredWidth: 100 }

                        RowLayout {
                            Layout.preferredWidth: 110
                            spacing: Theme.spXs

                            Rectangle {
                                visible: modelData.is_acid
                                radius: Theme.radiusPill
                                color: Theme.danger
                                opacity: 0.16
                                implicitWidth: acidText.implicitWidth + Theme.spMd
                                implicitHeight: 22
                                Text {
                                    id: acidText
                                    anchors.centerIn: parent
                                    text: Theme.tr("Acid", "اسید")
                                    color: Theme.danger
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.caption.size
                                    font.weight: 700
                                }
                            }
                            Rectangle {
                                visible: modelData.is_base
                                radius: Theme.radiusPill
                                color: Theme.info
                                opacity: 0.16
                                implicitWidth: baseText.implicitWidth + Theme.spMd
                                implicitHeight: 22
                                Text {
                                    id: baseText
                                    anchors.centerIn: parent
                                    text: Theme.tr("Base", "باز")
                                    color: Theme.info
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.caption.size
                                    font.weight: 700
                                }
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            Layout.alignment: Qt.AlignRight
                            spacing: Theme.spXs

                            AppButton {
                                text: Theme.t("edit")
                                variant: "ghost"
                                onClicked: {
                                    root.selectedMaterial = modelData
                                    editNameField.text = modelData.name || ""
                                    editFormulaField.text = modelData.formula || ""
                                    editCategoryCombo.currentIndex = Math.max(0, editCategoryCombo.indexOfValue(modelData.category || "other"))
                                    editDialog.open()
                                }
                            }
                            AppButton {
                                text: Theme.t("delete")
                                variant: "danger"
                                onClicked: {
                                    root.selectedMaterial = modelData
                                    deleteDialog.open()
                                }
                            }
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        z: -1
                        onClicked: root.selectedMaterial = modelData
                    }
                }
            }

            Text {
                visible: root.filtered().length === 0
                text: Theme.tr("No materials match. Add chemicals from the PubChem page or import a CSV/JSON file.",
                                "ماده‌ای مطابق یافت نشد. از صفحه PubChem ماده اضافه کنید یا فایل CSV/JSON وارد کنید.")
                color: Theme.textMuted
                font.family: Theme.fontFamily
                font.pixelSize: Theme.secondary.size
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
            }
        }
    }

    // ---- Edit dialog ------------------------------------------------------------
    AppDialog {
        id: editDialog
        titleText: Theme.tr("Edit material", "ویرایش ماده")
        confirmText: Theme.t("save")
        confirmEnabled: editNameField.text.trim().length > 0

        AppTextField {
            id: editNameField
            Layout.fillWidth: true
            label: Theme.tr("Name", "نام")
        }
        AppTextField {
            id: editFormulaField
            Layout.fillWidth: true
            label: Theme.tr("Formula", "فرمول")
        }
        AppComboBox {
            id: editCategoryCombo
            Layout.fillWidth: true
            label: Theme.tr("Category", "دسته")
            model: ["acid", "base", "salt", "solvent", "indicator", "other"]
        }

        onConfirmed: {
            if (!root.selectedMaterial)
                return
            bridge.updateMaterial(root.selectedMaterial.id, {
                "name": editNameField.text.trim(),
                "formula": editFormulaField.text.trim(),
                "category": editCategoryCombo.currentText
            })
        }
    }

    AppDialog {
        id: deleteDialog
        titleText: Theme.tr("Delete material", "حذف ماده")
        confirmText: Theme.t("delete")

        Text {
            text: root.selectedMaterial && root.selectedMaterial.name
                  ? Theme.tr("Delete \"%1\" permanently?".arg(root.selectedMaterial.name),
                             "\"%1\" برای همیشه حذف شود؟".arg(root.selectedMaterial.name))
                  : ""
            color: Theme.textPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.body.size
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        onConfirmed: if (root.selectedMaterial) bridge.deleteMaterial(root.selectedMaterial.id)
    }

    AppDialog {
        id: importDialog
        titleText: Theme.tr("Import materials", "ورود مواد")
        confirmText: Theme.t("import")

        AppTextField {
            id: importPathField
            Layout.fillWidth: true
            label: Theme.tr("CSV or JSON file path", "مسیر فایل CSV یا JSON")
            placeholderText: "C:\\data\\materials.csv"
        }
        Text {
            text: Theme.tr("Expected columns: name, formula, molar_mass, category, is_acid, is_base, ka, kb.",
                            "ستون‌های مورد انتظار: name، formula، molar_mass، category، is_acid، is_base، ka، kb")
            color: Theme.textMuted
            font.family: Theme.fontFamily
            font.pixelSize: Theme.caption.size
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        onConfirmed: if (importPathField.text.trim().length > 0) bridge.importMaterials(importPathField.text.trim())
    }

    AppDialog {
        id: exportDialog
        titleText: Theme.tr("Export materials", "خروجی مواد")
        confirmText: Theme.t("export")

        AppComboBox {
            id: exportFormatCombo
            Layout.fillWidth: true
            label: Theme.tr("Format", "قالب")
            model: ["json", "csv", "xlsx"]
            currentIndex: 0
        }
        AppTextField {
            id: exportPathField
            Layout.fillWidth: true
            label: Theme.tr("Destination path", "مسیر مقصد")
            placeholderText: "C:\\data\\materials.json"
        }

        onConfirmed: {
            var path = exportPathField.text.trim()
            if (path.length === 0)
                return
            var ext = exportFormatCombo.currentText
            if (!path.toLowerCase().endsWith("." + ext))
                path = path + "." + ext
            bridge.exportMaterials(path, [])
        }
    }

    Component.onCompleted: if (bridge) bridge.refreshMaterials()
}
