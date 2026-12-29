import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

ColumnLayout {
    id: root

    property alias label: labelText.text
    property alias value: slider.value
    property alias from: slider.from
    property alias to: slider.to
    property alias stepSize: slider.stepSize
    property string unit: ""
    property string helperText: ""
    property string format: ""
    signal moved()

    spacing: Theme.spXs

    RowLayout {
        Layout.fillWidth: true

        Text {
            id: labelText
            color: Theme.textSecondary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.caption.size
            Layout.fillWidth: true
        }

        Text {
            text: {
                var shown = slider.value
                if (root.format === "int")
                    shown = Math.round(shown)
                else if (format.length > 0)
                    shown = Number(shown).toFixed(2)
                return shown + (root.unit.length > 0 ? " " + root.unit : "")
            }
            color: Theme.textPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.caption.size
            font.weight: 600
        }
    }

    Slider {
        id: slider
        Layout.fillWidth: true
        onMoved: root.moved()

        background: Rectangle {
            x: slider.leftPadding
            y: slider.topPadding + slider.availableHeight / 2 - height / 2
            implicitWidth: 200
            implicitHeight: 4
            width: slider.availableWidth
            height: 4
            radius: 2
            color: Theme.border

            Rectangle {
                width: slider.visualPosition * parent.width
                height: parent.height
                radius: 2
                color: Theme.primary
            }
        }

        handle: Rectangle {
            x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
            y: slider.topPadding + slider.availableHeight / 2 - height / 2
            implicitWidth: 18
            implicitHeight: 18
            radius: 9
            color: slider.pressed ? Theme.primary : Theme.surface
            border.color: Theme.primary
            border.width: 2
        }
    }

    Text {
        visible: root.helperText.length > 0
        text: root.helperText
        color: Theme.textMuted
        font.family: Theme.fontFamily
        font.pixelSize: Theme.caption.size
        Layout.fillWidth: true
    }
}
