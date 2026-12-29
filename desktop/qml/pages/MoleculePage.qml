import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    readonly property var molecule: bridge ? bridge.molecule : ({})
    readonly property var atoms: molecule.atoms || []
    readonly property var bonds: molecule.bonds || []

    property string identifier: ""
    property string inputType: "cid"
    property int selectedAtomIndex: -1
    property string selectedAtomDetail: ""
    property string backgroundMode: "dark"
    property string imageSource: ""

    function val(v) {
        return (v === undefined || v === null || v === "") ? "—" : String(v)
    }

    function loadCompound(idText, typeText) {
        if (!idText)
            return
        identifier = idText
        inputType = typeText || "cid"
        molIdField.text = idText
        var idx = molTypeCombo.indexOfValue(inputType)
        if (idx >= 0)
            molTypeCombo.currentIndex = idx
        if (bridge) {
            bridge.fetchMolecule(identifier, inputType)
            bridge.fetchImage2d(identifier, inputType)
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: Theme.spLg

        // ---- Viewer ---------------------------------------------------------------
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.spMd

            AppCard {
                Layout.fillWidth: true
                Layout.fillHeight: true

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spSm

                    Text {
                        text: molecule.title && molecule.title.length > 0
                              ? molecule.title
                              : Theme.tr("3D molecular structure", "ساختار سه‌بعدی مولکول")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.pageTitle.size
                        font.weight: Theme.pageTitle.weight
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }

                    AppComboBox {
                        id: modeCombo
                        Layout.preferredWidth: 190
                        model: [Theme.tr("Ball and stick", "گوی و میله"), Theme.tr("Space filling", "پرکننده فضا"), Theme.tr("Stick", "میله‌ای")]
                        onActivated: function(index) {
                            var modes = ["ballStick", "spaceFilling", "stick"]
                            moleculeScene.applyPreset(modes[index])
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spSm

                    AppTextField {
                        id: molIdField
                        Layout.fillWidth: true
                        label: Theme.tr("Compound (name / CID / formula)", "ترکیب (نام / CID / فرمول)")
                        placeholderText: Theme.tr("e.g. 887 or methanol", "مثلاً 887 یا متانول")
                    }
                    AppComboBox {
                        id: molTypeCombo
                        Layout.preferredWidth: 140
                        label: Theme.tr("Input type", "نوع ورودی")
                        model: ["cid", "name", "formula", "smiles"]
                    }
                    AppButton {
                        text: Theme.tr("Load 3D", "بارگذاری سه‌بعدی")
                        variant: "primary"
                        enabled: molIdField.text.trim().length > 0
                        onClicked: {
                            root.identifier = molIdField.text.trim()
                            root.inputType = molTypeCombo.currentText
                            bridge.fetchMolecule(root.identifier, root.inputType)
                            bridge.fetchImage2d(root.identifier, root.inputType)
                        }
                    }
                }

                MoleculeScene3D {
                    id: moleculeScene
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    atoms: root.atoms
                    bonds: root.bonds

                    onAtomClicked: function(index, element) {
                        root.selectedAtomIndex = index
                        var atom = root.atoms[index]
                        if (atom)
                            root.selectedAtomDetail = Theme.tr("Atom", "اتم") + " #" + index + ": " + element
                                                        + "  (" + Number(atom.x).toFixed(2) + ", "
                                                        + Number(atom.y).toFixed(2) + ", "
                                                        + Number(atom.z).toFixed(2) + " Å)"
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spSm

                    Text {
                        text: Theme.tr("Camera:", "دوربین:")
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.secondary.size
                    }
                    AppButton { text: Theme.tr("Front", "روبرو"); variant: "secondary"; onClicked: moleculeScene.applyPreset("front") }
                    AppButton { text: Theme.tr("Top", "بالا"); variant: "secondary"; onClicked: moleculeScene.applyPreset("top") }
                    AppButton { text: Theme.tr("Side", "کنار"); variant: "secondary"; onClicked: moleculeScene.applyPreset("side") }

                    Item { Layout.fillWidth: true }

                    AppComboBox {
                        id: bgCombo
                        Layout.preferredWidth: 170
                        label: Theme.tr("Background", "پس‌زمینه")
                        model: [Theme.tr("Dark studio", "استودیو تیره"), Theme.tr("Light studio", "استودیو روشن"), Theme.tr("Gradient", "گرادیانی")]
                        onActivated: function(index) {
                            root.backgroundMode = ["dark", "light", "gradient"][index]
                        }
                    }
                }
            }
        }

        // ---- Side panel ---------------------------------------------------------------
        ScrollView {
            id: molSideScroll
            Layout.fillHeight: true
            Layout.preferredWidth: 340
            Layout.minimumWidth: 300
            clip: true

            ColumnLayout {
                width: molSideScroll.width
                spacing: Theme.spLg

                AppCard {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Atom details", "جزئیات اتم")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }

                    Text {
                        text: root.selectedAtomDetail.length > 0
                              ? root.selectedAtomDetail
                              : Theme.tr("Click an atom in the 3D view to inspect it.", "برای بررسی، روی یک اتم در نمای سه‌بعدی کلیک کنید.")
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.body.size
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    Text {
                        text: Theme.tr("Atoms: %1 · Bonds: %2".arg(root.atoms.length).arg(root.bonds.length),
                                        "اتم‌ها: %1 · پیوندها: %2".arg(root.atoms.length).arg(root.bonds.length))
                        color: Theme.textMuted
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.secondary.size
                    }
                }

                AppCard {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("2D structure (PubChem)", "ساختار دوبعدی (PubChem)")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 220
                        radius: Theme.radius
                        color: Theme.dark ? "#FFFFFF" : "#F8FAFC"
                        border.color: Theme.border
                        clip: true

                        Image {
                            anchors.fill: parent
                            anchors.margins: Theme.spMd
                            fillMode: Image.PreserveAspectFit
                            source: root.imageSource
                            visible: root.imageSource.length > 0
                            asynchronous: true
                        }

                        Text {
                            visible: root.imageSource.length === 0
                            anchors.centerIn: parent
                            text: Theme.tr("Load a compound to generate its 2D image.",
                                            "یک ترکیب را بارگذاری کنید تا تصویر دوبعدی آن ساخته شود.")
                            color: Theme.textMuted
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.secondary.size
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.WordWrap
                            width: parent.width - Theme.spLg * 2
                        }
                    }
                }

                AppCard {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Structure data", "داده‌های ساختار")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }

                    GridLayout {
                        columns: 2
                        columnSpacing: Theme.spLg
                        rowSpacing: Theme.spSm
                        Layout.fillWidth: true

                        Text { text: Theme.tr("Identifier", "شناسه"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: root.val(root.identifier); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                        Text { text: Theme.tr("Representation", "نمایش"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: modeCombo.currentText; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size }

                        Text { text: Theme.tr("Background", "پس‌زمینه"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: root.backgroundMode; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size }
                    }
                }
            }
        }
    }

    Connections {
        target: bridge
        function onMoleculeImageReady(dataUrl) { root.imageSource = dataUrl }
        function onMoleculeChanged() {
            if (root.atoms.length > 0 && root.selectedAtomIndex < 0) {
                root.selectedAtomIndex = 0
                var a = root.atoms[0]
                if (a)
                    root.selectedAtomDetail = Theme.tr("Atom", "اتم") + " #0: " + (a.element || "")
            }
        }
    }
}
