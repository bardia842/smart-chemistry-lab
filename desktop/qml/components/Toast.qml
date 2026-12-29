import QtQuick
import QtQuick.Layouts
import SmartChemistryLab 1.0

Rectangle {
    id: root

    property string message: ""
    property string kind: "info"   // info | success | error
    property bool shown: message.length > 0

    signal dismissed()

    function show(text, k) {
        message = text
        kind = k || "info"
        hideTimer.restart()
    }

    Timer {
        id: hideTimer
        interval: 3800
        onTriggered: root.dismissed()
    }

    radius: Theme.radius
    color: Theme.elevated
    border.color: kind === "error" ? Theme.danger : kind === "success" ? Theme.success : Theme.border
    border.width: 1
    implicitHeight: contentRow.implicitHeight + Theme.spMd * 2
    implicitWidth: Math.min(contentRow.implicitWidth + Theme.spLg * 2, 460)
    opacity: shown ? 1 : 0
    visible: opacity > 0.01

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }

    RowLayout {
        id: contentRow
        anchors.centerIn: parent
        spacing: Theme.spSm

        AppIcon {
            name: root.kind === "error" ? "alert" : root.kind === "success" ? "check" : "report"
            color: root.kind === "error" ? Theme.danger : root.kind === "success" ? Theme.success : Theme.primary
            iconSize: 18
        }

        Text {
            text: root.message
            color: Theme.textPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.secondary.size
            wrapMode: Text.WordWrap
            Layout.maximumWidth: 380
        }
    }

    MouseArea {
        anchors.fill: parent
        onClicked: root.dismissed()
    }
}
