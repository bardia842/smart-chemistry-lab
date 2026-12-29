import QtQuick
import SmartChemistryLab 1.0

Canvas {
    id: root

    property string name: ""
    property color color: Theme.textPrimary
    property int iconSize: 20

    implicitWidth: iconSize
    implicitHeight: iconSize

    onNameChanged: requestPaint()
    onColorChanged: requestPaint()
    onIconSizeChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        ctx.strokeStyle = root.color
        ctx.fillStyle = root.color
        ctx.lineWidth = Math.max(1.4, width * 0.08)
        ctx.lineCap = "round"
        ctx.lineJoin = "round"
        var w = width
        var h = height

        function circle(cx, cy, r) {
            ctx.beginPath()
            ctx.arc(cx, cy, r, 0, Math.PI * 2)
            ctx.stroke()
        }
        function dot(cx, cy, r) {
            ctx.beginPath()
            ctx.arc(cx, cy, r, 0, Math.PI * 2)
            ctx.fill()
        }
        function line(x1, y1, x2, y2) {
            ctx.beginPath()
            ctx.moveTo(x1, y1)
            ctx.lineTo(x2, y2)
            ctx.stroke()
        }
        function rect(x, y, rw, rh, r) {
            ctx.beginPath()
            ctx.moveTo(x + r, y)
            ctx.lineTo(x + rw - r, y)
            ctx.arcTo(x + rw, y, x + rw, y + r, r)
            ctx.lineTo(x + rw, y + rh - r)
            ctx.arcTo(x + rw, y + rh, x + rw - r, y + rh, r)
            ctx.lineTo(x + r, y + rh)
            ctx.arcTo(x, y + rh, x, y + r, r)
            ctx.lineTo(x, y + r)
            ctx.arcTo(x, y, x + rw, y, r)
            ctx.closePath()
            ctx.stroke()
        }

        switch (root.name) {
        case "dashboard":
            rect(w * 0.12, h * 0.12, w * 0.34, h * 0.34, w * 0.06)
            rect(w * 0.54, h * 0.12, w * 0.34, h * 0.34, w * 0.06)
            rect(w * 0.12, h * 0.54, w * 0.34, h * 0.34, w * 0.06)
            rect(w * 0.54, h * 0.54, w * 0.34, h * 0.34, w * 0.06)
            break
        case "flask":
            line(w * 0.38, h * 0.10, w * 0.62, h * 0.10)
            line(w * 0.43, h * 0.12, w * 0.43, h * 0.42)
            line(w * 0.57, h * 0.12, w * 0.57, h * 0.42)
            line(w * 0.43, h * 0.42, w * 0.20, h * 0.82)
            line(w * 0.57, h * 0.42, w * 0.80, h * 0.82)
            line(w * 0.20, h * 0.82, w * 0.80, h * 0.82)
            dot(w * 0.45, h * 0.68, w * 0.045)
            dot(w * 0.58, h * 0.60, w * 0.035)
            break
        case "book":
            line(w * 0.78, h * 0.16, w * 0.24, h * 0.16)
            line(w * 0.24, h * 0.84, w * 0.78, h * 0.84)
            line(w * 0.24, h * 0.16, w * 0.24, h * 0.84)
            line(w * 0.24, h * 0.16, w * 0.34, h * 0.24)
            line(w * 0.34, h * 0.84, w * 0.24, h * 0.76)
            break
        case "database":
            var cx = w * 0.5
            var cy1 = h * 0.28
            var cy2 = h * 0.72
            ctx.beginPath()
            ctx.ellipse(cx - w * 0.34, cy1 - h * 0.12, w * 0.68, h * 0.24)
            ctx.stroke()
            line(w * 0.16, cy1, w * 0.16, cy2)
            line(w * 0.84, cy1, w * 0.84, cy2)
            ctx.beginPath()
            ctx.arc(cx, cy2, w * 0.34, 0, Math.PI)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(cx, (cy1 + cy2) / 2, w * 0.34, 0, Math.PI)
            ctx.stroke()
            break
        case "molecule":
            circle(w * 0.34, h * 0.36, w * 0.17)
            circle(w * 0.66, h * 0.62, w * 0.14)
            circle(w * 0.68, h * 0.24, w * 0.09)
            line(w * 0.46, h * 0.44, w * 0.57, h * 0.54)
            line(w * 0.48, h * 0.28, w * 0.61, h * 0.24)
            break
        case "chat":
            rect(w * 0.14, h * 0.18, w * 0.72, h * 0.52, w * 0.10)
            line(w * 0.32, h * 0.70, w * 0.28, h * 0.86)
            line(w * 0.28, h * 0.86, w * 0.50, h * 0.70)
            dot(w * 0.34, h * 0.44, w * 0.045)
            dot(w * 0.50, h * 0.44, w * 0.045)
            dot(w * 0.66, h * 0.44, w * 0.045)
            break
        case "history":
            circle(w * 0.5, h * 0.5, w * 0.36)
            line(w * 0.5, h * 0.5, w * 0.5, h * 0.32)
            line(w * 0.5, h * 0.5, w * 0.64, h * 0.58)
            break
        case "report":
            rect(w * 0.24, h * 0.12, w * 0.52, h * 0.76, w * 0.05)
            line(w * 0.36, h * 0.36, w * 0.64, h * 0.36)
            line(w * 0.36, h * 0.50, w * 0.64, h * 0.50)
            line(w * 0.36, h * 0.64, w * 0.56, h * 0.64)
            break
        case "settings":
            circle(w * 0.5, h * 0.5, w * 0.14)
            for (var i = 0; i < 8; i++) {
                var a = i * Math.PI / 4
                line(w * 0.5 + Math.cos(a) * w * 0.22, h * 0.5 + Math.sin(a) * h * 0.22,
                     w * 0.5 + Math.cos(a) * w * 0.36, h * 0.5 + Math.sin(a) * h * 0.36)
            }
            break
        case "chevron-down":
            line(w * 0.25, h * 0.38, w * 0.5, h * 0.64)
            line(w * 0.5, h * 0.64, w * 0.75, h * 0.38)
            break
        case "chevron-left":
            line(w * 0.62, h * 0.25, w * 0.38, h * 0.5)
            line(w * 0.38, h * 0.5, w * 0.62, h * 0.75)
            break
        case "chevron-right":
            line(w * 0.38, h * 0.25, w * 0.62, h * 0.5)
            line(w * 0.62, h * 0.5, w * 0.38, h * 0.75)
            break
        case "plus":
            line(w * 0.5, h * 0.22, w * 0.5, h * 0.78)
            line(w * 0.22, h * 0.5, w * 0.78, h * 0.5)
            break
        case "trash":
            line(w * 0.22, h * 0.28, w * 0.78, h * 0.28)
            line(w * 0.38, h * 0.28, w * 0.40, h * 0.84)
            line(w * 0.62, h * 0.28, w * 0.60, h * 0.84)
            line(w * 0.40, h * 0.84, w * 0.60, h * 0.84)
            line(w * 0.42, h * 0.28, w * 0.45, h * 0.14)
            line(w * 0.58, h * 0.28, w * 0.55, h * 0.14)
            line(w * 0.45, h * 0.14, w * 0.55, h * 0.14)
            break
        case "search":
            circle(w * 0.42, h * 0.42, w * 0.24)
            line(w * 0.60, h * 0.60, w * 0.82, h * 0.82)
            break
        case "copy":
            rect(w * 0.30, h * 0.30, w * 0.52, h * 0.58, w * 0.06)
            rect(w * 0.18, h * 0.12, w * 0.52, h * 0.58, w * 0.06)
            break
        case "download":
            line(w * 0.5, h * 0.14, w * 0.5, h * 0.62)
            line(w * 0.34, h * 0.48, w * 0.5, h * 0.66)
            line(w * 0.66, h * 0.48, w * 0.5, h * 0.66)
            line(w * 0.22, h * 0.82, w * 0.78, h * 0.82)
            break
        case "upload":
            line(w * 0.5, h * 0.66, w * 0.5, h * 0.18)
            line(w * 0.34, h * 0.32, w * 0.5, h * 0.14)
            line(w * 0.66, h * 0.32, w * 0.5, h * 0.14)
            line(w * 0.22, h * 0.82, w * 0.78, h * 0.82)
            break
        case "save":
            rect(w * 0.18, h * 0.16, w * 0.64, h * 0.68, w * 0.05)
            rect(w * 0.32, h * 0.16, w * 0.36, h * 0.26, w * 0.03)
            rect(w * 0.32, h * 0.58, w * 0.36, h * 0.26, w * 0.03)
            break
        case "send":
            line(w * 0.16, h * 0.50, w * 0.84, h * 0.20)
            line(w * 0.84, h * 0.20, w * 0.62, h * 0.84)
            line(w * 0.62, h * 0.84, w * 0.50, h * 0.58)
            line(w * 0.50, h * 0.58, w * 0.16, h * 0.50)
            break
        case "close":
            line(w * 0.28, h * 0.28, w * 0.72, h * 0.72)
            line(w * 0.72, h * 0.28, w * 0.28, h * 0.72)
            break
        case "alert":
            line(w * 0.5, h * 0.20, w * 0.20, h * 0.78)
            line(w * 0.5, h * 0.20, w * 0.80, h * 0.78)
            line(w * 0.20, h * 0.78, w * 0.80, h * 0.78)
            line(w * 0.5, h * 0.44, w * 0.5, h * 0.62)
            dot(w * 0.5, h * 0.70, w * 0.035)
            break
        case "check":
            line(w * 0.20, h * 0.52, w * 0.42, h * 0.74)
            line(w * 0.42, h * 0.74, w * 0.80, h * 0.28)
            break
        case "drop":
            ctx.beginPath()
            ctx.moveTo(w * 0.5, h * 0.12)
            ctx.bezierCurveTo(w * 0.5, h * 0.12, w * 0.24, h * 0.46, w * 0.24, h * 0.62)
            ctx.bezierCurveTo(w * 0.24, h * 0.80, w * 0.35, h * 0.88, w * 0.5, h * 0.88)
            ctx.bezierCurveTo(w * 0.65, h * 0.88, w * 0.76, h * 0.80, w * 0.76, h * 0.62)
            ctx.bezierCurveTo(w * 0.76, h * 0.46, w * 0.5, h * 0.12, w * 0.5, h * 0.12)
            ctx.stroke()
            break
        case "beaker":
            line(w * 0.30, h * 0.16, w * 0.70, h * 0.16)
            line(w * 0.36, h * 0.18, w * 0.36, h * 0.78)
            line(w * 0.64, h * 0.18, w * 0.64, h * 0.78)
            line(w * 0.36, h * 0.78, w * 0.64, h * 0.78)
            line(w * 0.36, h * 0.52, w * 0.64, h * 0.52)
            break
        case "flask-round":
            circle(w * 0.5, h * 0.62, w * 0.30)
            line(w * 0.42, h * 0.14, w * 0.42, h * 0.40)
            line(w * 0.58, h * 0.14, w * 0.58, h * 0.40)
            line(w * 0.38, h * 0.14, w * 0.62, h * 0.14)
            break
        default:
            circle(w * 0.5, h * 0.5, w * 0.30)
            break
        }
    }
}
