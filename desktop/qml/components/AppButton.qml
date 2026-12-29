import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Button {
    id: root

    property string variant: "primary"   // primary | secondary | ghost | danger
    property bool isBusy: false

    font.family: Theme.fontFamily
    font.pixelSize: Theme.button.size
    font.weight: Theme.button.weight
    padding: Theme.spSm + 2
    leftPadding: Theme.spLg
    rightPadding: Theme.spLg
    topPadding: Theme.spSm + 1
    bottomPadding: Theme.spSm + 1

    background: Rectangle {
        radius: Theme.radiusSm
        color: {
            if (!root.enabled)
                return Theme.elevated;
            if (root.variant === "danger")
                return root.down ? Theme.danger : (root.hovered ? Theme.danger : Theme.danger);
            if (root.variant === "primary")
                return root.down ? Theme.secondaryColor : (root.hovered ? Theme.secondaryColor : Theme.primary);
            if (root.variant === "ghost")
                return root.down ? Theme.elevated : (root.hovered ? Theme.elevated : "transparent");
            return root.down ? Theme.elevated : (root.hovered ? Theme.elevated : Theme.surface);
        }
        opacity: root.variant === "danger" ? 0.9 : 1.0
        border.color: root.variant === "secondary" ? Theme.borderStrong
                      : root.variant === "ghost" ? "transparent"
                      : "transparent"
        border.width: root.variant === "secondary" ? 1 : 0
        Behavior on color { ColorAnimation { duration: Theme.animFast } }
    }

    contentItem: Row {
        spacing: Theme.spSm
        RowLayoutAnchor: undefined

        Text {
            visible: root.isBusy
            text: "◌"
            color: root.variant === "primary" ? Theme.onPrimary : Theme.textPrimary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.button.size
            anchors.verticalCenter: parent.verticalCenter

            RotationAnimation on rotation {
                running: root.isBusy
                loops: Animation.Infinite
                from: 0; to: 360; duration: 900
            }
        }

        Text {
            text: root.text
            color: {
                if (!root.enabled)
                    return Theme.textMuted;
                if (root.variant === "primary" || root.variant === "danger")
                    return Theme.onPrimary;
                if (root.variant === "ghost")
                    return Theme.primary;
                return Theme.textPrimary;
            }
            font.family: Theme.fontFamily
            font.pixelSize: Theme.button.size
            font.weight: Theme.button.weight
            elide: Text.ElideRight
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
