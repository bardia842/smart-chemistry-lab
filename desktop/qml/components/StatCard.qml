import QtQuick
import QtQuick.Layouts
import SmartChemistryLab 1.0

Rectangle {
    id: root

    property string title: ""
    property string value: ""
    property string subtitle: ""
    property string icon: ""
    property color accentColor: Theme.primary

    radius: Theme.radiusLg
    color: Theme.surface
    border.color: Theme.border
    border.width: 1
    implicitHeight: 108

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.spLg
        spacing: Theme.spXs

        RowLayout {
            spacing: Theme.spSm
            Layout.fillWidth: true

            AppIcon {
                visible: root.icon.length > 0
                name: root.icon
                color: root.accentColor
                iconSize: 18
            }

            Text {
                text: root.title
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.caption.size
                font.weight: 600
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }

        Text {
            text: root.value
            color: Theme.textPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.pageTitle.size
            font.weight: 700
            elide: Text.ElideRight
            Layout.fillWidth: true
        }

        Text {
            visible: root.subtitle.length > 0
            text: root.subtitle
            color: Theme.textMuted
            font.family: Theme.fontFamily
            font.pixelSize: Theme.caption.size
            elide: Text.ElideRight
            Layout.fillWidth: true
        }
    }
}
