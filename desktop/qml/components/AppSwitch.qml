import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

RowLayout {
    id: root

    property alias text: labelText.text
    property alias checked: toggle.checked
    signal toggledByUser(var checked)

    spacing: Theme.spSm

    Switch {
        id: toggle

        indicator: Rectangle {
            implicitWidth: 44
            implicitHeight: 24
            radius: 12
            color: toggle.checked ? Theme.primary : Theme.border
            border.color: toggle.checked ? Theme.primary : Theme.borderStrong
            border.width: 1

            Rectangle {
                width: 18
                height: 18
                radius: 9
                anchors.verticalCenter: parent.verticalCenter
                x: toggle.checked ? parent.width - width - 3 : 3
                color: Theme.textOnPrimary
                Behavior on x { NumberAnimation { duration: Theme.animFast; easing.type: Theme.animCurve } }
            }
        }

        background: Item {}

        onToggled: root.toggledByUser(toggle.checked)
    }

    Text {
        id: labelText
        color: Theme.textPrimary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.body.size
        Layout.fillWidth: true
    }
}
