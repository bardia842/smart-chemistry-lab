import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Dialog {
    id: root

    property string titleText: ""
    property string confirmText: Theme.t("save")
    property string cancelText: Theme.t("cancel")
    property bool confirmEnabled: true
    default property alias contentData: contentHolder.data
    signal confirmed()

    modal: true
    anchors.centerIn: parent
    width: Math.min(560, parent ? parent.width * 0.88 : 560)
    padding: 0

    background: Rectangle {
        radius: Theme.radiusLg
        color: Theme.surface
        border.color: Theme.border
        border.width: 1
    }

    header: Rectangle {
        height: 52
        color: "transparent"

        Text {
            anchors.left: parent.left
            anchors.leftMargin: Theme.spLg
            anchors.verticalCenter: parent.verticalCenter
            text: root.titleText
            color: Theme.textPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.section.size
            font.weight: Theme.section.weight
        }

        Rectangle {
            anchors.bottom: parent.bottom
            width: parent.width
            height: 1
            color: Theme.border
        }
    }

    ColumnLayout {
        id: contentHolder
        width: parent.width
        spacing: Theme.spMd
    }

    footer: RowLayout {
        anchors.right: parent.right
        anchors.rightMargin: Theme.spLg
        anchors.bottomMargin: Theme.spMd
        spacing: Theme.spSm

        AppButton {
            text: root.cancelText
            variant: "secondary"
            onClicked: root.reject()
        }

        AppButton {
            text: root.confirmText
            variant: "primary"
            enabled: root.confirmEnabled
            onClicked: {
                root.confirmed()
                root.accept()
            }
        }
    }
}
