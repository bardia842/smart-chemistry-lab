import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

ColumnLayout {
    id: root

    property alias text: field.text
    property alias placeholderText: field.placeholderText
    property alias label: labelText.text
    property string helperText: ""
    property string errorText: ""
    property bool numeric: false
    property real from: -Infinity
    property real to: Infinity
    property string unit: ""
    property bool valid: true
    property alias echoMode: field.echoMode
    signal edited()

    spacing: Theme.spXs

    Text {
        id: labelText
        visible: text.length > 0
        color: Theme.textSecondary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.caption.size
        Layout.fillWidth: true
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.spXs

        TextField {
            id: field
            Layout.fillWidth: true
            color: Theme.textPrimary
            placeholderTextColor: Theme.textMuted
            selectionColor: Theme.primary
            selectedTextColor: Theme.textOnPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.input.size
            leftPadding: Theme.spMd
            rightPadding: Theme.spMd
            topPadding: Theme.spSm + 2
            bottomPadding: Theme.spSm + 2
            onTextEdited: root.edited()

            background: Rectangle {
                radius: Theme.radiusSm
                color: Theme.elevated
                border.width: field.activeFocus ? 2 : 1
                border.color: {
                    if (root.errorText.length > 0)
                        return Theme.danger;
                    if (field.activeFocus)
                        return Theme.primary;
                    return Theme.border;
                }
                Behavior on border.color { ColorAnimation { duration: Theme.animFast } }
            }
        }

        Text {
            visible: root.unit.length > 0
            text: root.unit
            color: Theme.textSecondary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.caption.size
        }
    }

    Text {
        visible: root.helperText.length > 0 || root.errorText.length > 0
        text: root.errorText.length > 0 ? root.errorText : root.helperText
        color: root.errorText.length > 0 ? Theme.danger : Theme.textMuted
        font.family: Theme.fontFamily
        font.pixelSize: Theme.caption.size
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }

    function validate() {
        valid = true
        errorText = ""
        if (!numeric)
            return true
        var raw = field.text.trim().replace("٫", ".").replace("٬", "").replace(",", ".")
        if (raw.length === 0) {
            valid = true
            return true
        }
        var value = Number(raw)
        if (isNaN(value)) {
            valid = false
            errorText = Theme.tr("Enter a number", "یک عدد وارد کنید")
            return false
        }
        if (value < from || value > to) {
            valid = false
            errorText = Theme.tr("Value must be between %1 and %2".arg(from).arg(to),
                                   "مقدار باید بین %1 تا %2 باشد".arg(from).arg(to))
            return false
        }
        return true
    }

    function valueAsNumber() {
        validate()
        var raw = field.text.trim().replace("٫", ".").replace("٬", "").replace(",", ".")
        var value = Number(raw)
        return isNaN(value) ? NaN : value
    }

    Connections {
        target: field
        function onTextEdited() { root.validate() }
    }
}
