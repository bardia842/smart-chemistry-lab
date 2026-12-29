import QtQuick
import QtQuick.Shapes
import SmartChemistryLab 1.0

// Titration curve chart built with QtQuick Shapes (no Qt Charts dependency).
// Data comes from the engine (bridge.curve): volumes[] and ph[] arrays plus
// the equivalence point. Hover shows the nearest measured point.
Item {
    id: root

    property var volumes: []
    property var phValues: []
    property real equivalenceMl: 0
    property real equivalencePh: 0
    property real hoverX: -1
    property real hoverPh: -1

    signal pointHovered(real volumeMl, real ph)

    implicitHeight: 300

    readonly property real padLeft: 44
    readonly property real padRight: 16
    readonly property real padTop: 16
    readonly property real padBottom: 36

    function xFor(v) {
        var maxV = Math.max(volumes.length ? volumes[volumes.length - 1] : 1, 1)
        return padLeft + (v / maxV) * (width - padLeft - padRight)
    }
    function yFor(p) {
        var maxP = 14
        return height - padBottom - (p / maxP) * (height - padTop - padBottom)
    }

    function buildPathData() {
        if (!volumes || volumes.length === 0)
            return ""
        var path = ""
        for (var i = 0; i < volumes.length; i++) {
            path += (i === 0 ? "M " : "L ") + xFor(volumes[i]).toFixed(1) + " " + yFor(phValues[i]).toFixed(1) + " "
        }
        return path
    }

    // Plot background
    Rectangle {
        anchors.fill: parent
        radius: Theme.radius
        color: Theme.elevated
        border.color: Theme.border
        border.width: 1
    }

    // Grid lines + axis labels
    Repeater {
        model: 8
        delegate: Item {
            required property int index
            readonly property real phv: index * 2
            readonly property real yPos: root.yFor(phv)

            Rectangle {
                x: root.padLeft
                y: yPos
                width: root.width - root.padLeft - root.padRight
                height: 1
                color: index === 0 ? Theme.borderStrong : Theme.border
                opacity: index === 0 ? 1 : 0.45
            }

            Text {
                x: 4
                y: yPos - 8
                width: root.padLeft - 10
                horizontalAlignment: Text.AlignRight
                text: phv
                color: Theme.textMuted
                font.family: Theme.fontFamily
                font.pixelSize: Theme.caption.size
            }
        }
    }

    // X axis ticks
    Repeater {
        model: volumes && volumes.length ? 6 : 0
        delegate: Text {
            required property int index
            readonly property real frac: index / 5
            readonly property real v: volumes.length ? volumes[volumes.length - 1] * frac : 0
            x: root.xFor(v) - 14
            y: root.height - root.padBottom + 8
            width: 28
            horizontalAlignment: Text.AlignHCenter
            text: v.toFixed(0)
            color: Theme.textMuted
            font.family: Theme.fontFamily
            font.pixelSize: Theme.caption.size
        }
    }

    // Equivalence marker
    Rectangle {
        visible: root.equivalenceMl > 0
        x: root.xFor(root.equivalenceMl)
        y: root.padTop
        width: 1
        height: root.height - root.padTop - root.padBottom
        color: Theme.warning
        opacity: 0.7

        Text {
            x: 4
            y: 0
            text: Theme.tr("Equivalence", "نقطه هم‌ارزی") + " " + root.equivalenceMl.toFixed(2) + " mL"
            color: Theme.warning
            font.family: Theme.fontFamily
            font.pixelSize: Theme.caption.size
            font.weight: 600
        }
    }

    // Curve (Canvas 2D: ShapePath has no pathData property in Qt 6 QML,
    // so the polyline is stroked directly on a canvas)
    Canvas {
        id: curveCanvas
        anchors.fill: parent
        antialiasing: true

        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.clearRect(0, 0, width, height)
            if (!volumes || volumes.length < 2)
                return
            var baseY = height - padBottom
            // filled area under the curve
            ctx.beginPath()
            for (var i = 0; i < volumes.length; i++) {
                var px = xFor(volumes[i]), py = yFor(phValues[i])
                if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py)
            }
            ctx.lineTo(xFor(volumes[volumes.length - 1]), baseY)
            ctx.lineTo(xFor(volumes[0]), baseY)
            ctx.closePath()
            ctx.fillStyle = Qt.rgba(Theme.primary.r, Theme.primary.g, Theme.primary.b, 0.12)
            ctx.fill()
            // stroked curve
            ctx.beginPath()
            for (var j = 0; j < volumes.length; j++) {
                var qx = xFor(volumes[j]), qy = yFor(phValues[j])
                if (j === 0) ctx.moveTo(qx, qy); else ctx.lineTo(qx, qy)
            }
            ctx.strokeStyle = Theme.primary.toString()
            ctx.lineWidth = 2.2
            ctx.lineJoin = "round"
            ctx.lineCap = "round"
            ctx.stroke()
        }
    }

    // Hover marker
    Rectangle {
        visible: root.hoverX >= 0
        x: root.xFor(root.hoverX) - 4
        y: root.yFor(root.hoverPh) - 4
        width: 8
        height: 8
        radius: 4
        color: Theme.primary
        border.color: Theme.surface
        border.width: 1
    }

    Text {
        visible: root.hoverX >= 0
        x: Math.min(Math.max(root.xFor(root.hoverX) + 10, root.padLeft), root.width - 150)
        y: Math.max(root.yFor(root.hoverPh) - 28, 2)
        text: root.hoverX.toFixed(2) + " mL · pH " + root.hoverPh.toFixed(2)
        color: Theme.textPrimary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.caption.size
        font.weight: 600
    }

    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        onPositionChanged: function(mouse) {
            if (!root.volumes || root.volumes.length === 0) {
                root.hoverX = -1
                return
            }
            var maxV = Math.max(root.volumes[root.volumes.length - 1], 1)
            var frac = (mouse.x - root.padLeft) / Math.max(1, root.width - root.padLeft - root.padRight)
            frac = Math.max(0, Math.min(1, frac))
            var targetV = frac * maxV
            var best = 0
            var bestDist = 1e18
            for (var i = 0; i < root.volumes.length; i++) {
                var d = Math.abs(root.volumes[i] - targetV)
                if (d < bestDist) {
                    bestDist = d
                    best = i
                }
            }
            root.hoverX = root.volumes[best]
            root.hoverPh = root.phValues[best]
            root.pointHovered(root.hoverX, root.hoverPh)
        }
        onExited: root.hoverX = -1
    }

    Component.onCompleted: rebuild()
    onVolumesChanged: rebuild()
    onWidthChanged: rebuild()
    onHeightChanged: rebuild()

    function rebuild() {
        curveCanvas.requestPaint()
    }

    Connections {
        target: Theme
        function onDarkChanged() { curveCanvas.requestPaint() }
    }
}
