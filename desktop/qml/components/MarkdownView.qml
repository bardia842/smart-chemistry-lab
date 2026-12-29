import QtQuick
import QtQuick.Layouts
import SmartChemistryLab 1.0

// Structured Markdown rendering for assistant messages.
//
// The block splitter understands fenced code blocks (```) which a plain
// Text cannot style; everything else is delegated to Qt's native CommonMark
// renderer (Text.MarkdownText since Qt 5.14: headings, emphasis, lists,
// tables, task lists, links, blockquotes, inline code).
Item {
    id: root

    property string markdown: ""
    property bool compact: false

    implicitWidth: col.implicitWidth
    implicitHeight: col.implicitHeight

    // Split markdown into blocks: { kind: "code"|"text", text: "..." }
    function splitBlocks(src) {
        var result = []
        if (!src)
            return result
        var lines = String(src).split("\n")
        var buffer = []
        var inCode = false
        var codeLang = ""
        function flushText() {
            if (buffer.length > 0) {
                result.push({ "kind": "text", "text": buffer.join("\n") })
                buffer = []
            }
        }
        for (var i = 0; i < lines.length; i++) {
            var line = lines[i]
            var fence = line.match(/^\s*```(.*)$/)
            if (fence && !inCode) {
                flushText()
                inCode = true
                codeLang = (fence[1] || "").trim()
                buffer = []
            } else if (fence && inCode) {
                result.push({ "kind": "code", "lang": codeLang, "text": buffer.join("\n") })
                buffer = []
                inCode = false
            } else {
                buffer.push(line)
            }
        }
        if (inCode)
            result.push({ "kind": "code", "lang": codeLang, "text": buffer.join("\n") })
        else
            flushText()
        return result
    }

    ColumnLayout {
        id: col
        anchors.fill: parent
        spacing: Theme.spSm

        Repeater {
            model: root.splitBlocks(root.markdown)

            delegate: Item {
                required property var modelData
                Layout.fillWidth: true
                implicitHeight: blockLoader.implicitHeight

                Loader {
                    id: blockLoader
                    anchors.fill: parent
                    sourceComponent: modelData.kind === "code" ? codeBlock : textBlock
                    onLoaded: {
                        if (item)
                            item.blockText = modelData.text
                    }
                }

                Component {
                    id: textBlock

                    Text {
                        property string blockText: ""
                        width: parent ? parent.width : 0
                        text: blockText
                        textFormat: Text.MarkdownText
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: root.compact ? Theme.secondary.size : Theme.body.size
                        wrapMode: Text.WordWrap
                        onLinkActivated: function(link) { Qt.openUrlExternally(link) }
                    }
                }

                Component {
                    id: codeBlock

                    Rectangle {
                        property string blockText: ""
                        radius: Theme.radiusSm
                        color: Theme.elevated
                        border.color: Theme.border
                        border.width: 1
                        implicitHeight: codeText.implicitHeight + Theme.spMd * 2
                        width: parent ? parent.width : 0

                        Text {
                            id: codeText
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: Theme.spMd
                            text: parent.blockText
                            color: Theme.textPrimary
                            font.family: Theme.monoFamily
                            font.pixelSize: Theme.code.size
                            wrapMode: Text.WrapAnywhere
                            textFormat: Text.PlainText
                        }
                    }
                }
            }
        }
    }
}
