import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    readonly property var ctx: bridge ? bridge.context : ({})
    readonly property var state: bridge ? bridge.labState : ({})
    readonly property var curve: bridge ? bridge.curve : ({})

    property int dropCount: 1
    property real dropVolumeMl: 0.05
    property bool equipmentLoaded: false

    function num(v, digits) {
        if (v === undefined || v === null || isNaN(Number(v)))
            return "—"
        return Number(v).toFixed(digits === undefined ? 2 : digits)
    }

    function refreshEquipmentControls() {
        if (!bridge)
            return
        indicatorCombo.currentIndex = Math.max(0, indicatorCombo.indexOfValue(ctx.indicator || "universal"))
        temperatureSlider.value = Number(ctx.temperature_c || 25)
        stirrerSwitch.checked = !!ctx.stirrer_on
        stirrerSlider.value = Number(ctx.stirrer_rpm || 0)
        hotplateSwitch.checked = !!ctx.hotplate_on
        hotplateSlider.value = Number(ctx.hotplate_temperature_c || 25)
        equipmentLoaded = true
    }

    function applyEquipment() {
        if (!bridge || !equipmentLoaded)
            return
        bridge.applyEquipment({
            "indicator": indicatorCombo.currentValue,
            "temperature_c": temperatureSlider.value,
            "stirrer_on": stirrerSwitch.checked,
            "stirrer_rpm": Math.round(stirrerSlider.value),
            "hotplate_on": hotplateSwitch.checked,
            "hotplate_temperature_c": hotplateSlider.value
        })
    }

    RowLayout {
        anchors.fill: parent
        spacing: Theme.spLg

        // ---- Left column: setup + equipment (logical groups) ---------------------
        ScrollView {
            id: labSetupScroll
            Layout.fillHeight: true
            Layout.preferredWidth: 330
            Layout.minimumWidth: 300
            clip: true

            ColumnLayout {
                width: labSetupScroll.width
                spacing: Theme.spLg

                AppCard {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Experiment setup", "تنظیم آزمایش")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }
                    Text {
                        text: Theme.tr("Changes here rebuild the simulation through the engine.",
                                        "تغییرات این بخش شبیه‌سازی را از طریق موتور بازسازی می‌کند.")
                        color: Theme.textMuted
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.caption.size
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    AppTextField {
                        id: acidNameField
                        Layout.fillWidth: true
                        label: Theme.tr("Acid name", "نام اسید")
                        placeholderText: "HCl"
                    }
                    AppTextField {
                        id: acidConcField
                        Layout.fillWidth: true
                        label: Theme.tr("Acid concentration", "غلظت اسید")
                        placeholderText: "0.100"
                        numeric: true
                        from: 0.0001
                        to: 10
                        unit: "mol/L"
                        helperText: Theme.tr("Valid range 0.0001 – 10 mol/L", "محدوده معتبر ۰٫۰۰۰۱ تا ۱۰ mol/L")
                    }
                    AppTextField {
                        id: acidVolumeField
                        Layout.fillWidth: true
                        label: Theme.tr("Acid volume", "حجم اسید")
                        placeholderText: "25.0"
                        numeric: true
                        from: 0.1
                        to: 500
                        unit: "mL"
                        helperText: Theme.tr("Valid range 0.1 – 500 mL", "محدوده معتبر ۰٫۱ تا ۵۰۰ mL")
                    }
                    AppTextField {
                        id: baseNameField
                        Layout.fillWidth: true
                        label: Theme.tr("Base name (burette)", "نام باز (بورت)")
                        placeholderText: "NaOH"
                    }
                    AppTextField {
                        id: baseConcField
                        Layout.fillWidth: true
                        label: Theme.tr("Base concentration", "غلظت باز")
                        placeholderText: "0.100"
                        numeric: true
                        from: 0.0001
                        to: 10
                        unit: "mol/L"
                        helperText: Theme.tr("Valid range 0.0001 – 10 mol/L", "محدوده معتبر ۰٫۰۰۰۱ تا ۱۰ mol/L")
                    }

                    AppSlider {
                        id: addVolumeSlider
                        Layout.fillWidth: true
                        label: Theme.tr("Base to add now", "حجم باز قابل افزودن")
                        from: 0.1
                        to: 100
                        stepSize: 0.1
                        unit: "mL"
                        format: "float"
                        value: 1.0
                    }

                    RowLayout {
                        spacing: Theme.spSm
                        Layout.fillWidth: true

                        AppButton {
                            text: Theme.tr("Reset experiment", "شروع مجدد آزمایش")
                            variant: "secondary"
                            Layout.fillWidth: true
                            onClicked: root.resetExperiment()
                        }
                        AppButton {
                            text: Theme.tr("Add", "افزودن")
                            variant: "primary"
                            Layout.fillWidth: true
                            onClicked: {
                                if (addVolumeSlider.validate !== undefined) {}
                                bridge.addBase(addVolumeSlider.value)
                            }
                        }
                    }

                    RowLayout {
                        spacing: Theme.spSm
                        Layout.fillWidth: true

                        AppTextField {
                            id: dropsField
                            Layout.fillWidth: true
                            label: Theme.tr("Drops", "قطره")
                            text: "1"
                            numeric: true
                            from: 1
                            to: 200
                            helperText: Theme.tr("1 – 200 drops", "۱ تا ۲۰۰ قطره")
                        }
                        AppTextField {
                            id: dropMlField
                            Layout.fillWidth: true
                            label: Theme.tr("Volume per drop", "حجم هر قطره")
                            text: "0.05"
                            numeric: true
                            from: 0.001
                            to: 1
                            unit: "mL"
                        }
                    }

                    RowLayout {
                        spacing: Theme.spSm
                        Layout.fillWidth: true

                        AppButton {
                            text: Theme.tr("Add drops", "افزودن قطره")
                            variant: "secondary"
                            Layout.fillWidth: true
                            onClicked: {
                                if (dropsField.validate() && dropMlField.validate())
                                    bridge.addDrops(Math.round(dropsField.valueAsNumber()), dropMlField.valueAsNumber())
                            }
                        }
                        AppButton {
                            text: Theme.tr("To equivalence", "تا نقطه هم‌ارزی")
                            variant: "secondary"
                            Layout.fillWidth: true
                            onClicked: bridge.addToEquivalence()
                        }
                    }

                    AppButton {
                        text: Theme.tr("Fill burette (50 mL)", "پرکردن بورت (۵۰ mL)")
                        variant: "ghost"
                        Layout.fillWidth: true
                        onClicked: bridge.fillBurette()
                    }
                }

                AppCard {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Equipment", "تجهیزات آزمایشگاه")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }

                    AppComboBox {
                        id: indicatorCombo
                        Layout.fillWidth: true
                        label: Theme.tr("Indicator", "شناساگر")
                        model: ["universal", "phenolphthalein", "methyl_orange", "litmus"]
                        onActivated: root.applyEquipment()
                    }

                    AppSlider {
                        id: temperatureSlider
                        Layout.fillWidth: true
                        label: Theme.tr("Solution temperature", "دمای محلول")
                        from: 0
                        to: 100
                        stepSize: 0.5
                        unit: "°C"
                        format: "float"
                        onMoved: root.applyEquipment()
                    }

                    AppSwitch {
                        id: stirrerSwitch
                        text: Theme.tr("Magnetic stirrer", "همزن مغناطیسی")
                        Layout.fillWidth: true
                        onToggledByUser: root.applyEquipment()
                    }
                    AppSlider {
                        id: stirrerSlider
                        Layout.fillWidth: true
                        label: Theme.tr("Stirrer speed", "سرعت همزن")
                        from: 0
                        to: 1500
                        stepSize: 10
                        unit: "rpm"
                        format: "int"
                        enabled: stirrerSwitch.checked
                        onMoved: if (stirrerSwitch.checked) root.applyEquipment()
                    }

                    AppSwitch {
                        id: hotplateSwitch
                        text: Theme.tr("Hotplate", "هیتر صفحه‌ای")
                        Layout.fillWidth: true
                        onToggledByUser: root.applyEquipment()
                    }
                    AppSlider {
                        id: hotplateSlider
                        Layout.fillWidth: true
                        label: Theme.tr("Hotplate temperature", "دمای هیتر")
                        from: 25
                        to: 320
                        stepSize: 1
                        unit: "°C"
                        format: "int"
                        enabled: hotplateSwitch.checked
                        onMoved: if (hotplateSwitch.checked) root.applyEquipment()
                    }
                }

                AppCard {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Simulation status", "وضعیت شبیه‌سازی")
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

                        Text { text: "pH"; color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: root.num(state.ph, 3); color: Theme.primary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 700 }
                        Text { text: Theme.tr("Burette remaining", "باقی‌مانده بورت"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: root.num(state.burette_remaining_ml, 2) + " mL"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }
                        Text { text: Theme.tr("Beaker volume", "حجم بشر"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: root.num(state.beaker_volume_ml, 2) + " mL"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }
                        Text { text: Theme.tr("Equivalence", "نقطه هم‌ارزی"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: root.num(curve.equivalence_ml, 2) + " mL · pH " + root.num(curve.equivalence_ph, 2); color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }
                        Text { text: Theme.tr("Indicator colour", "رنگ شناساگر"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }

                        RowLayout {
                            spacing: Theme.spSm
                            Rectangle {
                                width: 18
                                height: 18
                                radius: 4
                                color: state.indicator_color || "#f1f3f5"
                                border.color: Theme.borderStrong
                                border.width: 1
                            }
                            Text {
                                text: state.indicator_color || "—"
                                color: Theme.textPrimary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.scientific.size
                            }
                        }

                        Text { text: Theme.tr("Temperature", "دما"); color: Theme.textSecondary; font.family: Theme.fontFamily; font.pixelSize: Theme.secondary.size }
                        Text { text: root.num(state.temperature_c, 1) + " °C"; color: Theme.textPrimary; font.family: Theme.fontFamily; font.pixelSize: Theme.scientific.size; font.weight: 600 }
                    }

                    AppButton {
                        text: Theme.tr("Save experiment", "ذخیره آزمایش")
                        variant: "primary"
                        Layout.fillWidth: true
                        onClicked: saveDialog.open()
                    }
                }
            }
        }

        // ---- Right: 3D scene + curve -----------------------------------------------
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.spLg

            AppCard {
                Layout.fillWidth: true
                Layout.preferredHeight: parent.height * 0.55

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("3D virtual laboratory", "آزمایشگاه مجازی سه‌بعدی")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                        Layout.fillWidth: true
                    }

                    AppComboBox {
                        id: cameraCombo
                        Layout.preferredWidth: 180
                        model: [Theme.tr("Perspective", "نمای پرسپکتیو"), Theme.tr("Front", "نما از روبه‌رو"),
                                Theme.tr("Top", "نما از بالا"), Theme.tr("Side", "نما از کنار")]
                        onActivated: function(index) {
                            var presets = ["perspective", "front", "top", "side"]
                            labScene.applyPreset(presets[index])
                        }
                    }
                }

                LabScene3D {
                    id: labScene
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    liquidColor: state.solution_color || "#f1f3f5"
                    liquidLevel: Math.min(1, Math.max(0.02, Number(state.beaker_volume_ml || 25) / 75))
                    buretteLevel: Math.min(1, Math.max(0, Number(state.burette_remaining_ml || 50) / 50))
                    addedMl: Number(ctx.base_volume_ml || 0)
                    stirrerOn: !!state.stirrer_on
                    dropsActive: bridge ? (bridge.busy && addVolumeSlider.value > 0) : false
                    currentPh: Number(state.ph || 1)
                }
            }

            AppCard {
                Layout.fillWidth: true
                Layout.fillHeight: true

                Text {
                    text: Theme.tr("Titration curve", "منحنی تیتراسیون")
                    color: Theme.textPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.section.size
                    font.weight: Theme.section.weight
                }

                TitrationChart {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    volumes: curve.volumes || []
                    phValues: curve.ph || []
                    equivalenceMl: curve.equivalence_ml || 0
                    equivalencePh: curve.equivalence_ph || 0
                }
            }
        }
    }

    AppDialog {
        id: saveDialog
        titleText: Theme.tr("Save experiment", "ذخیره آزمایش")
        confirmText: Theme.t("save")

        AppTextField {
            id: experimentNameField
            Layout.fillWidth: true
            label: Theme.tr("Experiment name", "نام آزمایش")
            placeholderText: Theme.tr("e.g. HCl + NaOH titration", "مثلاً تیتراسیون HCl با NaOH")
        }

        onConfirmed: {
            bridge.saveCurrentExperiment(experimentNameField.text.trim() || undefined)
            experimentNameField.text = ""
        }
    }

    function resetExperiment() {
        if (!acidConcField.validate() || !acidVolumeField.validate() || !baseConcField.validate())
            return
        var acidConc = acidConcField.valueAsNumber()
        var acidVol = acidVolumeField.valueAsNumber()
        var baseConc = baseConcField.valueAsNumber()
        bridge.resetLab({
            "name": acidNameField.text.trim() || "اسید",
            "concentration": isNaN(acidConc) ? 0.1 : acidConc,
            "volume_ml": isNaN(acidVol) ? 25.0 : acidVol,
            "kind": "strong",
            "kas": [],
            "protons": 1
        }, {
            "name": baseNameField.text.trim() || "باز",
            "concentration": isNaN(baseConc) ? 0.1 : baseConc,
            "kind": "strong",
            "kb": null,
            "hydroxides": 1
        }, indicatorCombo.currentValue || "universal")
        bridge.refreshDashboard()
    }

    Component.onCompleted: {
        if (bridge) {
            bridge.refreshDashboard()
            // Seed setup fields from the current engine context (first paint).
            acidNameField.text = ctx.acid_name || ""
            acidConcField.text = ctx.acid_concentration !== undefined ? String(ctx.acid_concentration) : ""
            acidVolumeField.text = ctx.acid_volume_ml !== undefined ? String(ctx.acid_volume_ml) : ""
            baseNameField.text = ctx.base_name || ""
            baseConcField.text = ctx.base_concentration !== undefined ? String(ctx.base_concentration) : ""
        }
    }

    Connections {
        target: bridge
        function onContextChanged() {
            if (bridge) {
                acidNameField.text = ctx.acid_name || acidNameField.text
                if (ctx.acid_concentration !== undefined && acidConcField.text.length === 0)
                    acidConcField.text = String(ctx.acid_concentration)
                if (ctx.acid_volume_ml !== undefined && acidVolumeField.text.length === 0)
                    acidVolumeField.text = String(ctx.acid_volume_ml)
                baseNameField.text = ctx.base_name || baseNameField.text
                if (ctx.base_concentration !== undefined && baseConcField.text.length === 0)
                    baseConcField.text = String(ctx.base_concentration)
            }
            root.refreshEquipmentControls()
        }
        function onLabStateChanged() { root.refreshEquipmentControls() }
    }
}
