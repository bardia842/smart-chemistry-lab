import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    signal viewMolecule(string identifier, string inputType)

    readonly property var results: bridge ? bridge.pubchemResults : []
    readonly property var chemical: bridge ? bridge.selectedChemical : ({})
    readonly property var safety: bridge ? bridge.selectedSafety : ({})
    property var selectedRow: null
    property string detailTab: "overview"

    function num(v, digits) {
        if (v === undefined || v === null || isNaN(Number(v)))
            return "—"
        return Number(v).toFixed(digits === undefined ? 2 : digits)
    }
    function val(v) {
        return (v === undefined || v === null || v === "") ? "—" : String(v)
    }

    RowLayout {
        anchors.fill: parent
        spacing: Theme.spLg

        // ---- Search + results ------------------------------------------------------
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredWidth: 1.15
            spacing: Theme.spLg

            AppCard {
                Layout.fillWidth: true

                Text {
                    text: Theme.tr("Search PubChem", "جستجو در PubChem")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.section.size
                    font.weight: Theme.section.weight
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spSm

                    AppTextField {
                        id: queryField
                        Layout.fillWidth: true
                        label: Theme.tr("Name, formula, SMILES or CID", "نام، فرمول، SMILES یا CID")
                        placeholderText: Theme.tr("e.g. methanol, C6H12O6, 887", "مثلاً متانول، C6H12O6، 887")
                    }

                    AppComboBox {
                        id: inputTypeCombo
                        Layout.preferredWidth: 150
                        label: Theme.tr("Input type", "نوع ورودی")
                        model: ["auto", "name", "cid", "formula", "smiles"]
                    }

                    AppButton {
                        text: Theme.t("search")
                        variant: "primary"
                        enabled: queryField.text.trim().length > 0
                        onClicked: bridge.searchPubchem(queryField.text.trim(), inputTypeCombo.currentText)
                    }
                }

                Text {
                    text: Theme.tr("Results are fetched live from PubChem PUG REST and cached in the local database.",
                                    "نتایج به‌صورت زنده از PubChem دریافت و در پایگاه داده محلی کش می‌شوند.")
                    color: Theme.textMuted
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }

            AppCard {
                Layout.fillWidth: true
                Layout.fillHeight: true

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Search results", "نتایج جستجو")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                        Layout.fillWidth: true
                    }

                    Text {
                        text: results.length + " " + Theme.tr("compound(s)", "ترکیب")
                        color: Theme.textMuted
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.caption.size
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: Theme.border
                }

                // Header row
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spMd

                    Text { text: Theme.tr("Name", "نام"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 190; Layout.minimumWidth: 130 }
                    Text { text: Theme.tr("Formula", "فرمول"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 110 }
                    Text { text: Theme.t("cid_label"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 100 }
                    Text { text: Theme.tr("Molar mass", "جرم مولی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.preferredWidth: 110 }
                    Text { text: "SMILES"; color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.caption.size; font.weight: 700; Layout.fillWidth: true }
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
                    model: results
                    boundsBehavior: Flickable.StopAtBounds

                    ScrollBar.vertical: ScrollBar {
                        policy: ScrollBar.AsNeeded
                        visible: parent.contentHeight > parent.height
                    }

                    delegate: Rectangle {
                        required property var modelData
                        required property int index
                        width: ListView.view.width
                        height: 46
                        radius: Theme.radiusSm
                        color: root.selectedRow === modelData || (chemical.cid !== undefined && chemical.cid === modelData.cid)
                               ? Theme.elevated : (index % 2 === 0 ? "transparent" : Theme.elevated)
                        opacity: root.selectedRow === modelData ? 1 : 0.92

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: Theme.spMd
                            anchors.rightMargin: Theme.spMd
                            spacing: Theme.spMd

                            Text { text: root.val(modelData.name); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.table.size; font.weight: 600; elide: Text.ElideRight; Layout.preferredWidth: 190; Layout.minimumWidth: 130 }
                            Text { text: root.val(modelData.formula); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; Layout.preferredWidth: 110 }
                            Text { text: root.val(modelData.cid); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; Layout.preferredWidth: 100 }
                            Text { text: modelData.molar_mass_g_mol !== undefined ? root.num(modelData.molar_mass_g_mol, 3) + " g/mol" : "—"; color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; Layout.preferredWidth: 110 }
                            Text { text: root.val(modelData.smiles); color: Theme.textMuted; font.family: Theme.monoFamily; font.pixelSize: Theme.caption.size; elide: Text.ElideRight; Layout.fillWidth: true }
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                root.selectedRow = modelData
                                bridge.selectChemical(modelData)
                            }
                        }
                    }
                }

                Text {
                    visible: results.length === 0
                    text: Theme.tr("No results yet — search for a compound above.", "هنوز نتیجه‌ای نیست؛ یک ترکیب جستجو کنید.")
                    color: Theme.textMuted
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.secondary.size
                    Layout.fillWidth: true
                }
            }
        }

        // ---- Detail panel ------------------------------------------------------------
        AppCard {
            Layout.fillHeight: true
            Layout.preferredWidth: 1.35
            Layout.minimumWidth: 360

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spSm

                Text {
                    text: chemical.name || Theme.tr("Compound details", "جزئیات ترکیب")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.pageTitle.size
                    font.weight: Theme.pageTitle.weight
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }

                Rectangle {
                    visible: chemical.cid !== undefined && chemical.cid !== null
                    radius: Theme.radiusPill
                    color: Theme.elevated
                    border.color: Theme.border
                    implicitWidth: cidText.implicitWidth + Theme.spMd * 2
                    implicitHeight: cidText.implicitHeight + Theme.spXs * 2

                    Text {
                        id: cidText
                        anchors.centerIn: parent
                        text: "CID " + root.val(chemical.cid)
                        color: Theme.primary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.caption.size
                        font.weight: 700
                    }
                }
            }

            // Tabs
            RowLayout {
                spacing: Theme.spXs
                Layout.fillWidth: true

                Repeater {
                    model: [
                        { "key": "overview", "fa": "نمای کلی", "en": "Overview" },
                        { "key": "structure", "fa": "ساختار", "en": "Structure" },
                        { "key": "safety", "fa": "ایمنی", "en": "Safety" },
                        { "key": "synonyms", "fa": "نام‌های دیگر", "en": "Synonyms" }
                    ]

                    delegate: Rectangle {
                        required property var modelData
                        radius: Theme.radiusSm
                        implicitWidth: tabText.implicitWidth + Theme.spLg
                        implicitHeight: 34
                        color: root.detailTab === modelData.key ? Theme.primary : "transparent"

                        Text {
                            id: tabText
                            anchors.centerIn: parent
                            text: Theme.rtl ? modelData.fa : modelData.en
                            color: root.detailTab === modelData.key ? Theme.textOnPrimary : Theme.textSecondary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.secondary.size
                            font.weight: 600
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: root.detailTab = modelData.key
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: Theme.border
            }

            ScrollView {
                id: pubDetailScroll
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true

                ColumnLayout {
                    width: pubDetailScroll.width
                    spacing: Theme.spMd

                    // Overview tab
                    ColumnLayout {
                        visible: root.detailTab === "overview"
                        spacing: Theme.spSm
                        Layout.fillWidth: true

                        GridLayout {
                            columns: 2
                            columnSpacing: Theme.spXl
                            rowSpacing: Theme.spSm
                            Layout.fillWidth: true

                            Text { text: Theme.tr("IUPAC name", "نام IUPAC"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.iupac_name); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.body.size; wrapMode: Text.WordWrap; Layout.fillWidth: true }

                            Text { text: Theme.tr("Molecular formula", "فرمول مولکولی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.formula); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 700 }

                            Text { text: Theme.tr("Molar mass", "جرم مولی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: chemical.molar_mass_g_mol !== undefined ? root.num(chemical.molar_mass_g_mol, 3) + " g/mol" : "—"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                            Text { text: "CAS"; color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.cas); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.code.size }

                            Text { text: Theme.tr("Canonical SMILES", "SMILES کانونی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.smiles); color: Theme.textPrimary; font.family: Theme.monoFamily; font.pixelSize: Theme.caption.size; wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }

                            Text { text: Theme.tr("Isomeric SMILES", "SMILES ایزومری"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.isomeric_smiles); color: Theme.textPrimary; font.family: Theme.monoFamily; font.pixelSize: Theme.caption.size; wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }

                            Text { text: Theme.t("tpsa_label"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: chemical.tpsa !== undefined ? root.num(chemical.tpsa, 2) + " Å²" : "—"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size }

                            Text { text: Theme.tr("Hydrogen bond donors", "دهنده‌های پیوند هیدروژنی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.h_bond_donors); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size }

                            Text { text: Theme.tr("Hydrogen bond acceptors", "پذیرنده‌های پیوند هیدروژنی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.h_bond_acceptors); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size }

                            Text { text: Theme.tr("Heavy atoms", "اتم‌های سنگین"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.heavy_atoms); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size }

                            Text { text: Theme.tr("Formal charge", "بار رسمی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.charge); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size }

                            Text { text: Theme.tr("Exact mass", "جرم دقیق"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: chemical.exact_mass !== undefined ? root.num(chemical.exact_mass, 4) : "—"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size }
                        }
                    }

                    // Structure tab
                    ColumnLayout {
                        visible: root.detailTab === "structure"
                        spacing: Theme.spMd
                        Layout.fillWidth: true

                        Text {
                            text: Theme.tr("2D structure image is generated by PubChem and shown in the 3D viewer page.",
                                            "تصویر ساختار دوبعدی توسط PubChem ساخته می‌شود و در صفحه نمایشگر سه‌بعدی نمایش داده می‌شود.")
                            color: Theme.textMuted
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.caption.size
                            wrapMode: Text.WordWrap
                            Layout.fillWidth: true
                        }

                        GridLayout {
                            columns: 2
                            columnSpacing: Theme.spXl
                            rowSpacing: Theme.spSm
                            Layout.fillWidth: true

                            Text { text: "InChI"; color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.inchi); color: Theme.textPrimary; font.family: Theme.monoFamily; font.pixelSize: Theme.caption.size; wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }

                            Text { text: "InChIKey"; color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                            Text { text: root.val(chemical.inchikey); color: Theme.textPrimary; font.family: Theme.monoFamily; font.pixelSize: Theme.caption.size; wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                        }

                        RowLayout {
                            spacing: Theme.spSm
                            Layout.fillWidth: true

                            AppButton {
                                text: Theme.tr("View 3D structure", "مشاهده ساختار سه‌بعدی")
                                variant: "primary"
                                enabled: chemical.cid !== undefined && chemical.cid !== null
                                onClicked: {
                                    var id = inputTypeCombo.currentText === "cid" || chemical.cid ? String(chemical.cid) : (chemical.name || "")
                                    root.viewMolecule(id, "cid")
                                }
                            }
                        }
                    }

                    // Safety tab
                    ColumnLayout {
                        visible: root.detailTab === "safety"
                        spacing: Theme.spSm
                        Layout.fillWidth: true

                        Text {
                            visible: !safety.available
                            text: Theme.tr("Safety data is not available for this compound yet. It will be fetched from PubChem on demand.",
                                            "داده ایمنی این ترکیب هنوز در دسترس نیست و هنگام نیاز از PubChem واکشی می‌شود.")
                            color: Theme.textMuted
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.secondary.size
                            wrapMode: Text.WordWrap
                            Layout.fillWidth: true
                        }

                        Repeater {
                            model: safety.hazards || []

                            delegate: RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: Theme.spSm

                                AppIcon { name: "alert"; color: Theme.warning; iconSize: 16 }
                                Text {
                                    text: String(modelData)
                                    color: Theme.textPrimary
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.body.size
                                    wrapMode: Text.WordWrap
                                    Layout.fillWidth: true
                                }
                            }
                        }

                        Repeater {
                            model: safety.ghs || []

                            delegate: RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: Theme.spSm

                                AppIcon { name: "alert"; color: Theme.danger; iconSize: 16 }
                                Text {
                                    text: String(modelData)
                                    color: Theme.textPrimary
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.body.size
                                    wrapMode: Text.WordWrap
                                    Layout.fillWidth: true
                                }
                            }
                        }
                    }

                    // Synonyms tab
                    ColumnLayout {
                        visible: root.detailTab === "synonyms"
                        spacing: Theme.spXs
                        Layout.fillWidth: true

                        Repeater {
                            model: chemical.synonyms || []

                            delegate: Text {
                                required property var modelData
                                text: "•  " + String(modelData)
                                color: Theme.textPrimary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.body.size
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }
                        }

                        Text {
                            visible: !(chemical.synonyms && chemical.synonyms.length)
                            text: "—"
                            color: Theme.textMuted
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.secondary.size
                        }
                    }
                }
            }

            // Add to materials
            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: Theme.border
            }

            RowLayout {
                spacing: Theme.spMd
                Layout.fillWidth: true

                AppSwitch {
                    id: isAcidSwitch
                    text: Theme.tr("Acid", "اسید")
                }
                AppSwitch {
                    id: isBaseSwitch
                    text: Theme.tr("Base", "باز")
                }

                AppComboBox {
                    id: categoryCombo
                    Layout.preferredWidth: 160
                    model: ["acid", "base", "salt", "solvent", "indicator", "other"]
                    currentIndex: 5
                }

                Item { Layout.fillWidth: true }

                AppButton {
                    text: Theme.tr("Add to saved materials", "افزودن به مواد ذخیره‌شده")
                    variant: "primary"
                    enabled: chemical.cid !== undefined || chemical.name !== undefined
                    onClicked: {
                        bridge.addMaterialFromChemical(chemical, isAcidSwitch.checked, isBaseSwitch.checked,
                                                        null, null, categoryCombo.currentText)
                        bridge.refreshMaterials()
                    }
                }
            }
        }
    }
}
