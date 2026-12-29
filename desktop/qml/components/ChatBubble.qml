import QtQuick
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    property bool isUser: false
    property string body: ""
    property string timestamp: ""
    property bool isError: false
    property bool isLoading: false
    property bool canRetry: false

    signal retryRequested()
    signal copyRequested(string text)

    implicitHeight: bubble.implicitHeight + (timestampRow.visible ? 18 : 0)
    // The parent anchors us: user messages hug the trailing (left in RTL)
    // edge, assistant messages hug the leading edge. In RTL layout the
    // start edge is the right side, so the assistant bubble sits right and
    // the user bubble sits left — matching the required chat convention.
    width: Math.min(implicitWidth, parent ? parent.width * 0.82 : implicitWidth)
    implicitWidth: bubbleContent.implicitWidth + Theme.spLg * 2

    ColumnLayout {
        id: bubbleHolder
        anchors.fill: parent
        spacing: Theme.spXs

        Rectangle {
            id: bubble
            Layout.alignment: root.isUser ? Qt.AlignRight : Qt.AlignLeft
            Layout.maximumWidth: root.width
            radius: root.isUser ? Theme.radiusLg : Theme.radiusLg
            color: root.isUser ? Theme.primary : Theme.elevated
            border.color: root.isUser ? "transparent" : Theme.border
            border.width: root.isUser ? 0 : 1
            implicitHeight: bubbleContent.implicitHeight + Theme.spMd * 2
            implicitWidth: bubbleContent.implicitWidth + Theme.spLg * 2

            ColumnLayout {
                id: bubbleContent
                anchors.fill: parent
                anchors.margins: Theme.spMd
                spacing: Theme.spSm

                RowLayout {
                    visible: root.isLoading
                    spacing: Theme.spSm

                    Text {
                        text: "◌"
                        color: Theme.primary
                        font.pixelSize: Theme.body.size
                        RotationAnimation on rotation {
                            running: root.isLoading
                            loops: Animation.Infinite
                            from: 0; to: 360; duration: 900
                        }
                    }

                    Text {
                        text: Theme.tr("Assistant is thinking…", "دستیار در حال فکرکردن است…")
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.secondary.size
                    }
                }

                Text {
                    visible: root.isUser && !root.isLoading
                    text: root.body
                    color: Theme.textOnPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.body.size
                    wrapMode: Text.WordWrap
                    Layout.maximumWidth: root.width - Theme.spLg * 2
                }

                MarkdownView {
                    visible: !root.isUser && !root.isLoading
                    Layout.fillWidth: true
                    markdown: root.body
                }

                RowLayout {
                    visible: !root.isUser && !root.body.length === 0
                    spacing: Theme.spXs

                    AppButton {
                        visible: root.body.length > 0
                        text: Theme.t("copy")
                        variant: "ghost"
                        onClicked: root.copyRequested(root.body)
                    }

                    AppButton {
                        visible: root.canRetry || root.isError
                        text: Theme.t("retry")
                        variant: "ghost"
                        onClicked: root.retryRequested()
                    }
                }
            }
        }

        RowLayout {
            id: timestampRow
            visible: root.timestamp.length > 0
            Layout.alignment: root.isUser ? Qt.AlignRight : Qt.AlignLeft
            spacing: Theme.spSm

            Text {
                text: root.timestamp
                color: Theme.textMuted
                font.family: Theme.fontFamily
                font.pixelSize: Theme.caption.size
            }
        }
    }
}
