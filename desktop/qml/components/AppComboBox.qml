import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

ColumnLayout {
    id: root

    property alias label: labelText.text
    property alias model: combo.model
    property alias currentIndex: combo.currentIndex
    property alias currentText: combo.currentText
    property alias currentValue: combo.currentValue
    property string helperText: ""
    property string errorText: ""
    property bool valid: true
    signal activated(var index)

    spacing: Theme.spXs

    Text {
        id: labelText
        visible: text.length > 0
        color: Theme.textSecondary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.caption.size
        Layout.fillWidth: true
    }

    ComboBox {
        id: combo
        Layout.fillWidth: true
        font.family: Theme.fontFamily
        font.pixelSize: Theme.input.size
        padding: Theme.spSm + 1
        leftPadding: Theme.spMd
        rightPadding: Theme.spMd
        onActivated: function(index) { root.activated(index) }

        background: Rectangle {
            radius: Theme.radiusSm
            color: Theme.elevated
            border.width: combo.activeFocus ? 2 : 1
            border.color: root.errorText.length > 0 ? Theme.danger
                          : combo.activeFocus ? Theme.primary : Theme.border
        }

        indicator: Text {
            text: "▾"
            color: Theme.textSecondary
            font.pixelSize: Theme.caption.size
            anchors.right: parent.right
            anchors.rightMargin: Theme.spMd
            anchors.verticalCenter: parent.verticalCenter
        }

        contentItem: Text {
            text: combo.displayText
            color: Theme.textPrimary
            font: combo.font
            leftPadding: Theme.spMd
            rightPadding: Theme.spXl
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }

        popup: Popup {
            y: combo.height + Theme.spXs
            width: combo.width
            implicitHeight: Math.min(contentItem.implicitHeight + Theme.spMd, 320)
            padding: Theme.spXs
            modal: false

            background: Rectangle {
                radius: Theme.radius
                color: Theme.elevated
                border.color: Theme.border
                border.width: 1
            }

            contentItem: ListView {
                clip: true
                model: combo.popup.visible ? combo.delegateModel : null
                currentIndex: combo.highlightedIndex
                boundsBehavior: Flickable.StopAtBounds

                ScrollBar.vertical: ScrollBar {
                    policy: ScrollBar.AsNeeded
                    visible: parent.contentHeight > parent.height
                }

                delegate: ItemDelegate {
                    width: ListView.view.width
                    text: modelData
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.input.size
                    highlighted: ListView.isCurrentItem
                    background: Rectangle {
                        color: highlighted ? Theme.primary : (hovered ? Theme.surface : "transparent")
                    }
                    contentItem: Text {
                        text: modelData
                        color: highlighted ? Theme.textOnPrimary : Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.input.size
                        verticalAlignment: Text.AlignVCenter
                        leftPadding: Theme.spMd
                    }
                }
            }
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

    function indexOfValue(v) {
        var m = combo.model
        if (!m)
            return -1
        for (var i = 0; i < m.length; i++) {
            var item = m[i]
            var val = item
            if (item && typeof item === "object")
                val = item.value !== undefined ? item.value : item.text
            if (val === v)
                return i
        }
        return -1
    }

    function validate() {
        valid = combo.currentIndex >= 0
        return valid
    }
}
