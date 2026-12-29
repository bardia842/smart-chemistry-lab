import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    property bool applying: false

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spLg

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spLg

            // Appearance
            AppCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1

                Text {
                    text: Theme.tr("Appearance", "ظاهر رابط کاربری")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.section.size
                    font.weight: Theme.section.weight
                }

                AppSwitch {
                    id: darkSwitch
                    text: Theme.tr("Dark theme", "تم تیره")
                    checked: bridge ? bridge.dark : true
                    Layout.fillWidth: true
                    onToggledByUser: function(checked) { if (bridge) bridge.dark = checked }
                }

                AppComboBox {
                    id: localeCombo
                    Layout.fillWidth: true
                    label: Theme.tr("Interface language", "زبان رابط کاربری")
                    model: ["fa", "en"]
                    currentIndex: (bridge && bridge.locale === "en") ? 1 : 0
                    onActivated: function(index) { if (bridge) bridge.locale = index === 1 ? "en" : "fa" }
                }

                AppSlider {
                    id: fontScaleSlider
                    Layout.fillWidth: true
                    label: Theme.tr("Font size scale", "مقیاس اندازه قلم")
                    from: 0.85
                    to: 1.4
                    stepSize: 0.05
                    format: "float"
                    value: bridge ? bridge.fontScale : 1.0
                    onMoved: if (bridge) bridge.fontScale = value
                }

                Text {
                    text: Theme.tr("Vazirmatn is bundled with the application (SIL Open Font License 1.1) — no runtime font download.",
                                    "فونت وزیرمتن همراه برنامه توزیع می‌شود (مجوز SIL OFL 1.1) — بدون دانلود هنگام اجرا.")
                    color: Theme.textMuted
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }

            // AI settings
            AppCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1.3

                Text {
                    text: Theme.tr("Smart assistant", "دستیار هوشمند")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.section.size
                    font.weight: Theme.section.weight
                }
                Text {
                    text: Theme.tr("Direct API mode talks to an OpenAI-compatible endpoint. Leave the key empty to keep the current credential.",
                                    "حالت API مستقیم با یک نقطه پایانی سازگار با OpenAI صحبت می‌کند. برای حفظ کلید فعلی آن را خالی بگذارید.")
                    color: Theme.textMuted
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                AppComboBox {
                    id: aiModeCombo
                    Layout.fillWidth: true
                    label: Theme.tr("Mode", "حالت")
                    model: ["auto", "direct", "guest", "local", "off"]
                }

                AppTextField {
                    id: aiUrlField
                    Layout.fillWidth: true
                    label: Theme.tr("API URL", "نشانی API")
                    placeholderText: "https://api.openai.com/v1/chat/completions"
                }
                AppTextField {
                    id: aiKeyField
                    Layout.fillWidth: true
                    label: Theme.tr("API key", "کلید API")
                    placeholderText: "sk-…"
                    echoMode: TextInput.Password
                }
                AppTextField {
                    id: aiModelField
                    Layout.fillWidth: true
                    label: Theme.tr("Model", "مدل")
                    placeholderText: "gpt-4o-mini"
                }

                AppButton {
                    text: Theme.tr("Apply AI settings", "اعمال تنظیمات دستیار")
                    variant: "primary"
                    Layout.fillWidth: true
                    isBusy: root.applying
                    onClicked: {
                        root.applying = true
                        bridge.applyAiSettings({
                            "ai_mode": aiModeCombo.currentText,
                            "ai_url": aiUrlField.text.trim(),
                            "ai_key": aiKeyField.text.trim(),
                            "ai_model": aiModelField.text.trim()
                        })
                        aiKeyField.text = ""
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spLg

            // PubChem settings
            AppCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1.2

                Text {
                    text: Theme.tr("PubChem connection", "اتصال PubChem")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.section.size
                    font.weight: Theme.section.weight
                }
                Text {
                    text: Theme.tr("Override the PUG REST base URL (advanced). Leave empty for the official PubChem endpoint.",
                                    "آدرس پایه PUG REST را تغییر دهید (پیشرفته). برای نقطه رسمی PubChem خالی بگذارید.")
                    color: Theme.textMuted
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                AppTextField {
                    id: pubchemBaseField
                    Layout.fillWidth: true
                    label: Theme.tr("Base URL", "نشانی پایه")
                    placeholderText: "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
                }

                AppButton {
                    text: Theme.tr("Apply PubChem settings", "اعمال تنظیمات PubChem")
                    variant: "secondary"
                    Layout.fillWidth: true
                    onClicked: bridge.applyPubchemSettings({ "base_url": pubchemBaseField.text.trim() })
                }
            }

            // About / engine info
            AppCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1

                Text {
                    text: Theme.tr("About", "درباره برنامه")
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

                    Text { text: Theme.tr("Frontend", "رابط کاربری"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: "C++ · Qt 6 · Qt Quick / QML"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.body.size; font.weight: 600 }

                    Text { text: Theme.tr("Chemistry engine", "موتور شیمی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text {
                        text: {
                            if (!bridge || !bridge.engineReady)
                                return Theme.t("engine_connecting")
                            return Theme.t("engine_connected")
                        }
                        color: bridge && bridge.engineReady ? Theme.success : Theme.warning
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.body.size
                        font.weight: 600
                    }

                    Text { text: Theme.tr("Font", "قلم"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: "Vazirmatn (OFL 1.1, bundled)"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.body.size }

                    Text { text: Theme.tr("Offline mode", "حالت آفلاین"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                    Text { text: Theme.tr("Titrations, materials and reports work fully offline; PubChem and AI need a connection.",
                                          "تیتراسیون، مواد و گزارش‌ها کاملاً آفلاین کار می‌کنند؛ PubChem و دستیار نیاز به اتصال دارند.")
                              color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.body.size; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }

                Text {
                    text: bridge && bridge.engineError && bridge.engineError.length > 0 ? bridge.engineError : ""
                    visible: text.length > 0
                    color: Theme.danger
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
        }
    }

    Connections {
        target: bridge
        function onOperationFinished(ok, message) {
            root.applying = false
        }
        function onOperationError(message) {
            root.applying = false
        }
    }
}
