import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    signal navigate(string page)

    readonly property var dash: bridge ? bridge.dashboard : ({})
    readonly property var ctx: bridge ? bridge.context : ({})
    readonly property var state: bridge ? bridge.labState : ({})
    readonly property var curve: bridge ? bridge.curve : ({})

    function num(v, digits) {
        if (v === undefined || v === null || isNaN(Number(v)))
            return "—"
        return Number(v).toFixed(digits === undefined ? 2 : digits)
    }

    ScrollView {
        id: dashScroll
        anchors.fill: parent
        clip: true

        ColumnLayout {
            width: dashScroll.width
            spacing: Theme.spLg

            // Title block
            ColumnLayout {
                Layout.fillWidth: true
                spacing: Theme.spXs

                Text {
                    text: Theme.tr("Smart Chemistry Lab", "آزمایشگاه شیمی هوشمند")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.display.size
                    font.weight: Theme.display.weight
                }
                Text {
                    text: Theme.tr("Live titration workspace backed by the Python chemistry engine.",
                                    "محیط تیتراسیون زنده با پشتیبانی موتور شیمی پایتون")
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.secondary.size
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                }
            }

            // Stat cards
            GridLayout {
                Layout.fillWidth: true
                columns: 4
                rowSpacing: Theme.spMd
                columnSpacing: Theme.spMd

                StatCard {
                    Layout.fillWidth: true
                    title: Theme.tr("Current pH", "pH فعلی")
                    value: num(state.ph, 2)
                    subtitle: (ctx.indicator || "") + " · " + num(ctx.temperature_c, 1) + " °C"
                    icon: "flask"
                    accentColor: Theme.primary
                }
                StatCard {
                    Layout.fillWidth: true
                    title: Theme.tr("Saved materials", "مواد ذخیره‌شده")
                    value: String(dash.materials_count !== undefined ? dash.materials_count : "—")
                    subtitle: Theme.tr("chemical database", "بانک مواد شیمیایی")
                    icon: "database"
                    accentColor: Theme.accent
                }
                StatCard {
                    Layout.fillWidth: true
                    title: Theme.tr("Cached PubChem chemicals", "ترکیب‌های کش‌شده PubChem")
                    value: String(dash.chemicals_count !== undefined ? dash.chemicals_count : "—")
                    subtitle: "PubChem"
                    icon: "book"
                    accentColor: Theme.secondaryColor
                }
                StatCard {
                    Layout.fillWidth: true
                    title: Theme.tr("Saved experiments", "آزمایش‌های ذخیره‌شده")
                    value: String(dash.experiments_count !== undefined ? dash.experiments_count : "—")
                    subtitle: Theme.tr("in history", "در تاریخچه")
                    icon: "history"
                    accentColor: Theme.warning
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spLg

                // Current experiment summary
                AppCard {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1

                    Text {
                        text: Theme.tr("Current experiment", "آزمایش جاری")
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
                        Text { text: (ctx.acid_name || "—") + "  ·  " + num(ctx.acid_concentration, 3) + " mol/L  ·  " + num(ctx.acid_volume_ml, 1) + " mL"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                        Text { text: Theme.tr("Base (burette)", "باز (بورت)"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: (ctx.base_name || "—") + "  ·  " + num(ctx.base_concentration, 3) + " mol/L"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                        Text { text: Theme.tr("Added volume", "حجم افزوده"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: num(ctx.base_volume_ml, 2) + " mL"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                        Text { text: Theme.tr("Equivalence point", "نقطه هم‌ارزی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: num(ctx.equivalence_volume_ml, 2) + " mL  ·  pH " + num(state.equivalence_ph, 2); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }

                        Text { text: Theme.tr("Beaker volume", "حجم محلول در بشر"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: num(state.beaker_volume_ml, 1) + " mL"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }
                    }

                    RowLayout {
                        spacing: Theme.spSm
                        Layout.fillWidth: true

                        AppButton {
                            text: Theme.tr("Open virtual lab", "بازکردن آزمایشگاه مجازی")
                            variant: "primary"
                            onClicked: root.navigate("lab")
                        }
                        AppButton {
                            text: Theme.tr("Ask the assistant", "پرسش از دستیار")
                            variant: "secondary"
                            onClicked: root.navigate("assistant")
                        }
                    }
                }

                // Mini titration curve
                AppCard {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1

                    Text {
                        text: Theme.tr("Titration curve", "منحنی تیتراسیون")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }

                    TitrationChart {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 210
                        volumes: curve.volumes || []
                        phValues: curve.ph || []
                        equivalenceMl: curve.equivalence_ml || 0
                        equivalencePh: curve.equivalence_ph || 0
                    }
                }
            }

            // Recent experiments
            AppCard {
                Layout.fillWidth: true

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Recent experiments", "آزمایش‌های اخیر")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                        Layout.fillWidth: true
                    }

                    AppButton {
                        text: Theme.tr("View history", "مشاهده تاریخچه")
                        variant: "ghost"
                        onClicked: root.navigate("history")
                    }
                }

                Repeater {
                    model: dash.recent_experiments || []

                    delegate: Rectangle {
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        implicitHeight: 44
                        radius: Theme.radiusSm
                        color: index % 2 === 0 ? Theme.elevated : "transparent"

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: Theme.spMd
                            anchors.rightMargin: Theme.spMd
                            spacing: Theme.spMd

                            Text {
                                text: modelData.name || "—"
                                color: Theme.textPrimary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.body.size
                                font.weight: 600
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            Text {
                                text: (modelData.acid_name || "") + " ← " + (modelData.base_name || "")
                                color: Theme.textSecondary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.secondary.size
                            }
                            Text {
                                text: modelData.created_at || ""
                                color: Theme.textMuted
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.caption.size
                            }
                        }
                    }
                }

                Text {
                    visible: !(dash.recent_experiments && dash.recent_experiments.length)
                    text: Theme.tr("No saved experiments yet. Run a titration in the virtual lab and save it.",
                                    "هنوز آزمایشی ذخیره نشده است. در آزمایشگاه مجازی تیتراسیون انجام دهید و ذخیره کنید.")
                    color: Theme.textMuted
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.secondary.size
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                }
            }
        }
    }

    Component.onCompleted: if (bridge) bridge.refreshDashboard()
}
