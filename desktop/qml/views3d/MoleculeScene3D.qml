import QtQuick
import QtQuick3D
import QtQuick3D.Helpers
import SmartChemistryLab 1.0

// 3D molecular structure viewer. Atoms are CPK-coloured spheres scaled by
// covalent radius; bonds are cylinders oriented between atom pairs.
// Coordinates come from the engine (PubChem SDF via bridge.molecule).
Item {
    id: root

    property var atoms: []      // [{element, x, y, z}, ...]
    property var bonds: []      // [{a, b, order}, ...]
    property string mode: "ballStick"   // ballStick | spaceFilling | stick
    property bool labelsVisible: false

    signal atomClicked(int index, string element)

    readonly property real sceneScale: 8

    function elementColor(el) {
        switch ((el || "").toUpperCase()) {
        case "H": return "#F8FAFC"
        case "C": return "#334155"
        case "N": return "#2563EB"
        case "O": return "#DC2626"
        case "S": return "#EAB308"
        case "P": return "#F97316"
        case "CL": return "#22C55E"
        case "BR": return "#991B1B"
        case "F": return "#A5F3FC"
        case "I": return "#7E22CE"
        case "NA": return "#8B5CF6"
        case "CA": return "#A1A1AA"
        case "FE": return "#EA580C"
        case "MG": return "#65A30D"
        case "ZN": return "#64748B"
        default: return "#EC4899"
        }
    }

    function elementRadius(el) {
        switch ((el || "").toUpperCase()) {
        case "H": return 0.32
        case "C": return 0.55
        case "N": return 0.52
        case "O": return 0.50
        case "S": return 0.72
        case "P": return 0.70
        case "CL": return 0.72
        case "BR": return 0.80
        default: return 0.58
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: Theme.radius
        color: Theme.dark ? "#0A101F" : "#E8EEF6"
        border.color: Theme.border
        border.width: 1
    }

    View3D {
        anchors.fill: parent
        camera: molCamera

        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Color
            clearColor: Theme.dark ? "#0A101F" : "#E8EEF6"
            ambientLight: DirectionalLight { brightness: 0.5 }
        }

        DirectionalLight {
            position: Qt.vector3d(40, 80, 60)
            eulerRotation: Qt.vector3d(-40, 30, 0)
            brightness: 1.2
            castsShadow: true
            shadowMapQuality: Light.ShadowMapQualityHigh
        }
        DirectionalLight {
            position: Qt.vector3d(-60, 10, -40)
            eulerRotation: Qt.vector3d(-10, -130, 0)
            brightness: 0.4
            color: "#BFD9FF"
        }

        Node {
            id: moleculeRoot
            position: Qt.vector3d(0, 0, 0)

            // scale SDF angstrom coordinates to scene units
            scale: Qt.vector3d(root.sceneScale, root.sceneScale, root.sceneScale)

            Repeater3D {
                model: root.atoms

                delegate: Node {
                    required property var modelData
                    required property int index
                    readonly property real ax: modelData.x || 0
                    readonly property real ay: modelData.y || 0
                    readonly property real az: modelData.z || 0
                    readonly property string el: modelData.element || "C"
                    readonly property real r: root.elementRadius(el)
                    readonly property real displayR: root.mode === "spaceFilling" ? r * 1.9 : r

                    position: Qt.vector3d(ax, ay, az)

                    Model {
                        source: "#Sphere"
                        scale: Qt.vector3d(displayR, displayR, displayR)
                        materials: PrincipledMaterial {
                            baseColor: root.elementColor(el)
                            roughness: el === "H" ? 0.25 : 0.35
                            metalness: 0.05
                        }
                        MouseArea {
                            anchors.fill: parent
                            onClicked: root.atomClicked(index, el)
                        }
                    }
                }
            }

            Repeater3D {
                model: root.mode === "spaceFilling" ? [] : root.bonds

                delegate: Node {
                    required property var modelData
                    readonly property var atomA: root.atoms[modelData.a]
                    readonly property var atomB: root.atoms[modelData.b]
                    readonly property var pa: atomA ? Qt.vector3d(atomA.x || 0, atomA.y || 0, atomA.z || 0) : Qt.vector3d(0, 0, 0)
                    readonly property var pb: atomB ? Qt.vector3d(atomB.x || 0, atomB.y || 0, atomB.z || 0) : Qt.vector3d(0, 0, 0)
                    readonly property real len: pa.distanceTo(pb)
                    readonly property real order: modelData.order || 1
                    readonly property real radius: root.mode === "stick" ? 0.15 : 0.085

                    position: Qt.vector3d((pa.x + pb.x) / 2, (pa.y + pb.y) / 2, (pa.z + pb.z) / 2)

                    // orient cylinder Y axis along the bond direction
                    quaternion: {
                        var dir = pb.minus(pa)
                        var up = Qt.vector3d(0, 1, 0)
                        var axis = up.crossProduct(dir)
                        var axisLen = axis.length()
                        if (axisLen < 0.0001 || len < 0.0001)
                            return Qt.quaternion(1, 0, 0, 0)
                        axis = axis.divided(axisLen)
                        var angle = Math.acos(Math.max(-1, Math.min(1, up.dotProduct(dir.divided(len)))))
                        // Qt Quick 3D quaternion axis-angle helper:
                        return Qt.quaternion(Math.cos(angle / 2),
                                             axis.x * Math.sin(angle / 2),
                                             axis.y * Math.sin(angle / 2),
                                             axis.z * Math.sin(angle / 2))
                    }

                    Model {
                        source: "#Cylinder"
                        scale: Qt.vector3d(radius, len, radius)
                        materials: PrincipledMaterial {
                            baseColor: "#94A3B8"
                            roughness: 0.35
                            metalness: 0.35
                        }
                    }

                    // second strand for double bonds
                    Model {
                        visible: order >= 2 && root.mode !== "stick"
                        source: "#Cylinder"
                        position: Qt.vector3d(0.14, 0, 0)
                        scale: Qt.vector3d(radius * 0.8, len * 0.94, radius * 0.8)
                        materials: PrincipledMaterial {
                            baseColor: "#94A3B8"
                            roughness: 0.35
                            metalness: 0.35
                        }
                    }
                }
            }
        }

        PerspectiveCamera {
            id: molCamera
            position: Qt.vector3d(0, 6, 42)
            eulerRotation: Qt.vector3d(-12, 0, 0)
            clipNear: 0.1
            clipFar: 500
        }

        OrbitCameraController {
            anchors.fill: parent
            camera: molCamera
            panSpeed: 0.6
            rotateSpeed: 0.45
            zoomSpeed: 0.12
            xSpeed: 220
            ySpeed: 220
            smoothEnabled: true
        }
    }

    Text {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.spSm
        anchors.horizontalCenter: parent.horizontalCenter
        text: Theme.tr("Drag to rotate · Scroll to zoom · Right-drag to pan · Click an atom",
                        "برای چرخش بکشید · برای زوم اسکرول کنید · راست‌کلیک برای جابه‌جایی · روی اتم کلیک کنید")
        color: Theme.textMuted
        font.family: Theme.fontFamily
        font.pixelSize: Theme.caption.size
    }

    function applyPreset(name) {
        if (name === "ballStick") {
            mode = "ballStick"
        } else if (name === "spaceFilling") {
            mode = "spaceFilling"
        } else if (name === "stick") {
            mode = "stick"
        } else if (name === "front") {
            molCamera.position = Qt.vector3d(0, 4, 42)
            molCamera.eulerRotation = Qt.vector3d(-8, 0, 0)
        } else if (name === "top") {
            molCamera.position = Qt.vector3d(0, 44, 6)
            molCamera.eulerRotation = Qt.vector3d(-78, 0, 0)
        } else if (name === "side") {
            molCamera.position = Qt.vector3d(42, 5, 0)
            molCamera.eulerRotation = Qt.vector3d(-10, 90, 0)
        }
    }
}
