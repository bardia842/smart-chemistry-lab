import QtQuick
import QtQuick.Layouts
import SmartChemistryLab 1.0

AppCard {
    id: root

    property string title: ""
    property string subtitle: ""

    ColumnLayout {
        Layout.fillWidth: true
        spacing: Theme.spXs

        Text {
            visible: root.title.length > 0
            text: root.title
            color: Theme.textPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.section.size
            font.weight: Theme.section.weight
            Layout.fillWidth: true
        }

        Text {
            visible: root.subtitle.length > 0
            text: root.subtitle
            color: Theme.textMuted
            font.family: Theme.fontFamily
            font.pixelSize: Theme.caption.size
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
    }

    default property alias extraContent: spacer.data
    Item {
        id: spacer
        Layout.fillWidth: true
    }
}
