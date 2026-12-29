import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import SmartChemistryLab 1.0

Item {
    id: root

    readonly property var aiResult: bridge ? bridge.aiResult : ({})
    readonly property bool aiBusy: bridge ? bridge.aiBusy : false
    readonly property var ctx: bridge ? bridge.context : ({})

    property var messages: []
    property string lastQuestion: ""
    property string qaUserQuestion: ""
    property string qaAiMarkdown: ""
    property bool qaMode: false

    function seedQa(userQ, aiMd) {
        if (qaMode)
            return
        qaMode = true
        qaUserQuestion = userQ
        qaAiMarkdown = aiMd
        messages = [
            { "isUser": true, "body": userQ, "time": nowTime(), "error": false },
            { "isUser": false, "body": aiMd, "time": nowTime(), "error": false }
        ]
        Qt.callLater(function() { chatList.positionViewAtEnd() })
    }

    function num(v, digits) {
        if (v === undefined || v === null || isNaN(Number(v)))
            return "—"
        return Number(v).toFixed(digits === undefined ? 2 : digits)
    }

    function nowTime() {
        var d = new Date()
        function pad(n) { return n < 10 ? "0" + n : "" + n }
        return pad(d.getHours()) + ":" + pad(d.getMinutes()) + ":" + pad(d.getSeconds())
    }

    function appendMessage(isUser, body, isError) {
        var copy = messages.slice()
        copy.push({ "isUser": isUser, "body": body, "time": nowTime(), "error": !!isError })
        messages = copy
        Qt.callLater(function() { chatList.positionViewAtEnd() })
    }

    function sendQuestion() {
        var q = inputField.text.trim()
        if (q.length === 0 || aiBusy)
            return
        lastQuestion = q
        appendMessage(true, q, false)
        inputField.text = ""
        bridge.askAi(q)
    }

    function retryLast() {
        if (lastQuestion.length === 0 || aiBusy)
            return
        appendMessage(true, lastQuestion, false)
        bridge.askAi(lastQuestion)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spLg

        // Header: session controls + live experiment context
        AppCard {
            Layout.fillWidth: true

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spMd

                AppIcon { name: "chat"; color: Theme.primary; iconSize: 22 }

                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true

                    Text {
                        text: Theme.tr("Smart Assistant", "دستیار هوشمند")
                        color: Theme.textPrimary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.section.size
                        font.weight: Theme.section.weight
                    }
                    Text {
                        text: Theme.tr("pH and titration numbers always come from the chemistry engine — never from the language model.",
                                        "اعداد pH و تیتراسیون همیشه از موتور شیمی می‌آیند — نه از مدل زبانی.")
                        color: Theme.textMuted
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.caption.size
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }

                AppButton {
                    text: Theme.tr("New session", "گفتگوی جدید")
                    variant: "secondary"
                    onClicked: {
                        root.messages = []
                        if (bridge)
                            bridge.newChatSession()
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: Theme.border
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spMd

                Text {
                    text: Theme.tr("Live experiment — engine measurements", "آزمایش جاری — اندازه‌گیری‌های موتور")
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                    font.weight: 700
                }

                Item { Layout.fillWidth: true }

                Text {
                    text: (ctx.acid_name || "—") + " " + root.num(ctx.acid_concentration, 3) + " mol/L · "
                          + root.num(ctx.acid_volume_ml, 1) + " mL ← " + (ctx.base_name || "—")
                          + " " + root.num(ctx.base_concentration, 3) + " mol/L"
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.caption.size
                }
            }
        }

        // Chat transcript
        AppCard {
            Layout.fillWidth: true
            Layout.fillHeight: true

            ListView {
                id: chatList
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: root.messages
                spacing: Theme.spMd
                boundsBehavior: Flickable.StopAtBounds

                ScrollBar.vertical: ScrollBar {
                    policy: ScrollBar.AsNeeded
                    visible: parent.contentHeight > parent.height
                }

                delegate: ChatBubble {
                    required property var modelData
                    required property int index
                    width: ListView.view.width
                    isUser: modelData.isUser
                    body: modelData.body || ""
                    timestamp: modelData.time || ""
                    isError: !!modelData.error
                    canRetry: !!modelData.error

                    onRetryRequested: root.retryLast()
                    onCopyRequested: function(text) { clipboardCopy(text) }
                }

                // typing indicator as the last pseudo-item is rendered by the
                // dedicated loading bubble below the list instead.
            }

            ChatBubble {
                visible: root.aiBusy
                Layout.fillWidth: true
                isUser: false
                isLoading: true
                body: ""
            }

            Text {
                visible: root.messages.length === 0 && !root.aiBusy
                text: Theme.tr("Ask about the current experiment, reactions, limiting reactants or safety. Answers include the engine-computed pH.",
                                "درباره آزمایش جاری، واکنش‌ها، واکنش‌دهنده محدودکننده یا ایمنی بپرسید. پاسخ‌ها شامل pH محاسباتی موتور هستند.")
                color: Theme.textMuted
                font.family: Theme.fontFamily
                font.pixelSize: Theme.secondary.size
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
        }

        // Input row: RTL-aware (send button sits at the trailing edge)
        AppCard {
            Layout.fillWidth: true

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spSm

                TextField {
                    id: inputField
                    Layout.fillWidth: true
                    placeholderText: Theme.tr("Type your chemistry question…", "سؤال شیمی خود را بنویسید…")
                    color: Theme.textPrimary
                    placeholderTextColor: Theme.textMuted
                    selectionColor: Theme.primary
                    selectedTextColor: Theme.textOnPrimary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.input.size
                    leftPadding: Theme.spMd
                    rightPadding: Theme.spMd
                    topPadding: Theme.spSm + 3
                    bottomPadding: Theme.spSm + 3
                    enabled: !root.aiBusy

                    background: Rectangle {
                        radius: Theme.radiusSm
                        color: Theme.elevated
                        border.width: inputField.activeFocus ? 2 : 1
                        border.color: inputField.activeFocus ? Theme.primary : Theme.border
                    }

                    Keys.onReturnPressed: root.sendQuestion()
                    Keys.onEnterPressed: root.sendQuestion()
                }

                AppButton {
                    text: Theme.tr("Send", "ارسال")
                    variant: "primary"
                    enabled: inputField.text.trim().length > 0 && !root.aiBusy
                    isBusy: root.aiBusy
                    onClicked: root.sendQuestion()
                }
            }
        }
    }

    function clipboardCopy(text) {
        // QML has no clipboard API without helpers; use a hidden TextEdit trick
        // is unreliable across platforms, so route via the bridge-less fallback:
        // set the input selection copy through a temporary TextEdit.
        var helper = Qt.createQmlObject('import QtQuick; TextEdit { visible: false }', root, "clipHelper")
        helper.text = text
        helper.selectAll()
        helper.copy()
        helper.destroy()
    }

    Connections {
        target: bridge
        function onAiResultChanged() {
            var r = root.aiResult
            if (!r || Object.keys(r).length === 0)
                return
            if (r.markdown !== undefined && r.markdown !== null && String(r.markdown).length > 0) {
                appendMessage(false, String(r.markdown), !r.ok)
                root.lastQuestion = root.lastQuestion || ""
            } else if (r.raw_text) {
                appendMessage(false, String(r.raw_text), !r.ok)
            }
        }
        function onOperationError(message) {
            appendMessage(false, message, true)
        }
    }

    Component.onCompleted: {
        if (bridge)
            bridge.refreshDashboard()
        // QA screenshot seed: if the bridge already holds a markdown result
        // (set by qaSeed), materialise the transcript.
        if (root.qaUserQuestion.length > 0 && root.qaAiMarkdown.length > 0) {
            root.messages = [
                { "isUser": true, "body": root.qaUserQuestion, "time": nowTime(), "error": false },
                { "isUser": false, "body": root.qaAiMarkdown, "time": nowTime(), "error": false }
            ]
        }
    }
}
