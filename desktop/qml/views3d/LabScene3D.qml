import QtQuick
import QtQuick3D
import QtQuick3D.Helpers
import SmartChemistryLab 1.0

// 3D virtual lab: transparent glassware (beaker, burette, Erlenmeyer),
// coloured liquid inside the beaker, animated drops falling from the
// burette tip, bench, stand and a pH meter readout. Built entirely from
// Qt Quick 3D primitives with principled glass material — no external
// model files required. Camera: orbit via WasdController + mouse wheel.
Item {
    id: root

    property string liquidColor: "#f1f3f5"
    property real liquidLevel: 0.25        // 0..1 fraction of beaker height
    property real buretteLevel: 0.85       // 0..1 remaining fraction
    property real addedMl: 0
    property real beakerVolumeMl: 25
    property bool stirrerOn: false
    property bool dropsActive: false
    property real currentPh: 1.0

    signal cameraPresetRequested(string preset)

    Rectangle {
        anchors.fill: parent
        radius: Theme.radius
        color: Theme.dark ? "#0A101F" : "#E8EEF6"
        border.color: Theme.border
        border.width: 1
    }

    View3D {
        id: view3d
        anchors.fill: parent
        camera: orbitCamera

        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Color
            clearColor: Theme.dark ? "#0A101F" : "#E8EEF6"
        }

        DirectionalLight {
            brightness: 0.55
            color: "#FFFFFF"
        }

        DirectionalLight {
            position: Qt.vector3d(60, 120, 70)
            eulerRotation: Qt.vector3d(-45, 35, 0)
            castsShadow: true
            brightness: 1.15
            color: "#FFFFFF"
        }

        DirectionalLight {
            position: Qt.vector3d(-80, 40, -50)
            eulerRotation: Qt.vector3d(-20, -120, 0)
            brightness: 0.35
            color: "#BFD9FF"
        }

        // Qt Quick 3D built-in primitives are 100 units wide; the scene below
        // is authored in "unit" coordinates, so scale the whole world by 0.01.
        Node {
            id: worldRoot
            scale: Qt.vector3d(0.01, 0.01, 0.01)

        // -- bench -------------------------------------------------------------
        Node {
            id: bench
            position: Qt.vector3d(0, -18, 0)

            Model {
                source: "#Cube"
                scale: Qt.vector3d(0.034, 0.0018, 0.022)
                materials: PrincipledMaterial {
                    baseColor: Theme.dark ? "#1C2A45" : "#C9D4E4"
                    roughness: 0.55
                    metalness: 0.25
                }
            }
        }

        // -- stand (rod + base + clamp) -----------------------------------------
        Node {
            id: stand
            position: Qt.vector3d(-8.5, -9, -6)

            Model {
                source: "#Cube"
                position: Qt.vector3d(0, 0.5, 0)
                scale: Qt.vector3d(0.0115, 0.0014, 0.008)
                materials: PrincipledMaterial {
                    baseColor: "#334155"
                    roughness: 0.4
                    metalness: 0.85
                }
            }
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 22, 0)
                scale: Qt.vector3d(0.0009, 0.44, 0.0009)
                materials: PrincipledMaterial {
                    baseColor: "#94A3B8"
                    roughness: 0.3
                    metalness: 0.9
                }
            }
            Model {
                source: "#Cube"
                position: Qt.vector3d(4.2, 39, 0)
                scale: Qt.vector3d(0.084, 0.0022, 0.0022)
                materials: PrincipledMaterial {
                    baseColor: "#94A3B8"
                    roughness: 0.3
                    metalness: 0.9
                }
            }
        }

        // -- burette (vertical glass tube) ----------------------------------------
        Node {
            id: burette
            position: Qt.vector3d(8.5, -9, -6)

            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 30, 0)
                scale: Qt.vector3d(0.0055, 0.3, 0.0055)
                materials: PrincipledMaterial {
                    baseColor: "#DCEBFA"
                    opacity: 0.22
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.08
                    metalness: 0.0
                }
            }
            // burette liquid column (shrinks as base is added)
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 30 - (1 - root.buretteLevel) * 13, 0)
                scale: Qt.vector3d(0.0042, 0.26 * Math.max(root.buretteLevel, 0.001), 0.0042)
                materials: PrincipledMaterial {
                    baseColor: "#7DD3FC"
                    opacity: 0.75
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.15
                }
            }
            // tip
            Model {
                source: "#Cone"
                position: Qt.vector3d(0, 12.5, 0)
                eulerRotation: Qt.vector3d(180, 0, 0)
                scale: Qt.vector3d(0.0032, 0.05, 0.0032)
                materials: PrincipledMaterial {
                    baseColor: "#DCEBFA"
                    opacity: 0.3
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.08
                }
            }
            // stopcock
            Model {
                source: "#Cube"
                position: Qt.vector3d(0, 16.5, 0)
                scale: Qt.vector3d(0.011, 0.0032, 0.0032)
                materials: PrincipledMaterial {
                    baseColor: "#0EA5E9"
                    roughness: 0.35
                    metalness: 0.2
                }
            }
        }

        // falling drop(s) from the burette tip
        Model {
            id: fallingDrop
            source: "#Sphere"
            position: Qt.vector3d(8.5, 10, -6)
            scale: Qt.vector3d(0.0028, 0.0042, 0.0028)
            visible: root.dropsActive
            materials: PrincipledMaterial {
                baseColor: "#7DD3FC"
                opacity: 0.9
                alphaMode: PrincipledMaterial.Blend
            }

            SequentialAnimation {
                id: dropAnim
                running: root.dropsActive
                loops: Animation.Infinite

                NumberAnimation {
                    target: fallingDrop
                    property: "position.y"
                    from: 10
                    to: -4
                    duration: 520
                    easing.type: Easing.InQuad
                }
                PauseAnimation { duration: 120 }
            }
        }

        // -- beaker -------------------------------------------------------------
        Node {
            id: beaker
            position: Qt.vector3d(8.5, -9, -6)

            // glass wall (open cylinder look via thin scaled cylinder, DoubleSided)
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 4.6, 0)
                scale: Qt.vector3d(0.026, 0.092, 0.026)
                materials: PrincipledMaterial {
                    baseColor: "#DCEBFA"
                    opacity: 0.20
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.08
                    metalness: 0.0
                    cullMode: Material.DoubleSided
                }
            }
            // beaker bottom disc
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 0.35, 0)
                scale: Qt.vector3d(0.026, 0.007, 0.026)
                materials: PrincipledMaterial {
                    baseColor: "#DCEBFA"
                    opacity: 0.35
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.12
                }
            }
            // liquid volume (height + colour driven by engine state)
            Model {
                id: liquid
                source: "#Cylinder"
                position: Qt.vector3d(0, 0.6 + 4.4 * root.liquidLevel, 0)
                scale: Qt.vector3d(0.0235, 0.088 * Math.max(root.liquidLevel, 0.001), 0.0235)
                materials: PrincipledMaterial {
                    id: liquidMaterial
                    baseColor: root.liquidColor
                    opacity: 0.82
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.12
                }
                Behavior on position.y { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
                Behavior on scale.y { NumberAnimation { duration: Theme.animNormal; easing.type: Theme.animCurve } }
            }
            // ripple ring on the surface while stirring/adding
            Model {
                source: "#Sphere"
                position: Qt.vector3d(0, 0.7 + 8.8 * root.liquidLevel, 0)
                scale: Qt.vector3d(0.02, 0.001, 0.02)
                visible: root.stirrerOn || root.dropsActive
                materials: PrincipledMaterial {
                    baseColor: "#FFFFFF"
                    opacity: 0.35
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.05
                }
                NumberAnimation on eulerRotation.y {
                    running: root.stirrerOn
                    loops: Animation.Infinite
                    from: 0; to: 360; duration: 1400
                }
            }
        }

        // stirrer bar inside beaker
        Model {
            id: stirBar
            source: "#Cube"
            position: Qt.vector3d(8.5, -6.4, -6)
            scale: Qt.vector3d(0.017, 0.0022, 0.0034)
            materials: PrincipledMaterial {
                baseColor: "#F8FAFC"
                roughness: 0.4
            }
            NumberAnimation on eulerRotation.y {
                running: root.stirrerOn
                loops: Animation.Infinite
                from: 0; to: 360; duration: 900
            }
        }

        // -- Erlenmeyer flask (right side, decorative reagent) ---------------------
        Node {
            id: erlenmeyer
            position: Qt.vector3d(-22, -9, 6)

            Model {
                source: "#Cone"
                position: Qt.vector3d(0, 3.4, 0)
                scale: Qt.vector3d(0.036, 0.068, 0.036)
                materials: PrincipledMaterial {
                    baseColor: "#DCEBFA"
                    opacity: 0.22
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.09
                    cullMode: Material.DoubleSided
                }
            }
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 8.4, 0)
                scale: Qt.vector3d(0.0085, 0.034, 0.0085)
                materials: PrincipledMaterial {
                    baseColor: "#DCEBFA"
                    opacity: 0.25
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.09
                }
            }
            Model {
                source: "#Cone"
                position: Qt.vector3d(0, 2.0, 0)
                scale: Qt.vector3d(0.029, 0.04, 0.029)
                materials: PrincipledMaterial {
                    baseColor: "#A78BFA"
                    opacity: 0.7
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.2
                }
            }
        }

        // -- round flask (left rear) ------------------------------------------------
        Node {
            id: roundFlask
            position: Qt.vector3d(-30, -9, -14)

            Model {
                source: "#Sphere"
                position: Qt.vector3d(0, 4.2, 0)
                scale: Qt.vector3d(0.046, 0.046, 0.046)
                materials: PrincipledMaterial {
                    baseColor: "#DCEBFA"
                    opacity: 0.22
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.09
                }
            }
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 8.6, 0)
                scale: Qt.vector3d(0.0092, 0.034, 0.0092)
                materials: PrincipledMaterial {
                    baseColor: "#DCEBFA"
                    opacity: 0.25
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.09
                }
            }
            Model {
                source: "#Sphere"
                position: Qt.vector3d(0, 3.4, 0)
                scale: Qt.vector3d(0.039, 0.032, 0.039)
                materials: PrincipledMaterial {
                    baseColor: "#34D399"
                    opacity: 0.65
                    alphaMode: PrincipledMaterial.Blend
                    roughness: 0.2
                }
            }
        }

        // -- test tube rack ---------------------------------------------------------
        Node {
            id: rack
            position: Qt.vector3d(24, -9, 10)
            eulerRotation: Qt.vector3d(0, -18, 0)

            Model {
                source: "#Cube"
                position: Qt.vector3d(0, 3.2, 0)
                scale: Qt.vector3d(0.064, 0.0035, 0.017)
                materials: PrincipledMaterial {
                    baseColor: "#7C5A3A"
                    roughness: 0.7
                }
            }
            Model {
                source: "#Cube"
                position: Qt.vector3d(0, 0.4, 0)
                scale: Qt.vector3d(0.064, 0.0035, 0.017)
                materials: PrincipledMaterial {
                    baseColor: "#7C5A3A"
                    roughness: 0.7
                }
            }
            Repeater3D {
                model: 4
                delegate: Node {
                    required property int index
                    position: Qt.vector3d(-2.4 + index * 1.6, 1.2, 0)

                    Model {
                        source: "#Cylinder"
                        position: Qt.vector3d(0, 2.6, 0)
                        scale: Qt.vector3d(0.0072, 0.052, 0.0072)
                        materials: PrincipledMaterial {
                            baseColor: "#DCEBFA"
                            opacity: 0.28
                            alphaMode: PrincipledMaterial.Blend
                            roughness: 0.1
                        }
                    }
                    Model {
                        source: "#Cylinder"
                        position: Qt.vector3d(0, 1.4, 0)
                        scale: Qt.vector3d(0.0058, 0.024, 0.0058)
                        materials: PrincipledMaterial {
                            baseColor: index === 0 ? "#F87171" : index === 1 ? "#FBBF24" : index === 2 ? "#60A5FA" : "#A78BFA"
                            opacity: 0.75
                            alphaMode: PrincipledMaterial.Blend
                            roughness: 0.2
                        }
                    }
                }
            }
        }

        // -- pH meter stand ------------------------------------------------------------
        Node {
            id: phMeter
            position: Qt.vector3d(26, -9, -8)

            Model {
                source: "#Cube"
                position: Qt.vector3d(0, 0.7, 0)
                scale: Qt.vector3d(0.032, 0.014, 0.022)
                materials: PrincipledMaterial {
                    baseColor: "#1E293B"
                    roughness: 0.45
                    metalness: 0.3
                }
            }
            Model {
                source: "#Cube"
                position: Qt.vector3d(0, 1.55, 0)
                scale: Qt.vector3d(0.024, 0.005, 0.016)
                materials: PrincipledMaterial {
                    baseColor: "#0F172A"
                    roughness: 0.2
                    emissiveFactor: Qt.vector3d(0.08, 0.33, 0.18)
                }
            }
        }

        // -- ground shadow catcher -------------------------------------------------------
        Model {
            source: "#Cube"  // thin ground slab (no #Plane primitive in Qt Quick 3D)
            position: Qt.vector3d(0, -9.05, 0)
            scale: Qt.vector3d(0.042, 0.001, 0.03)
            materials: PrincipledMaterial {
                baseColor: Theme.dark ? "#0D1626" : "#D6E0EE"
                roughness: 0.9
            }
        }

        } // worldRoot

        Node {
            id: cameraOrigin
            position: Qt.vector3d(0, 0.12, 0)
            eulerRotation: Qt.vector3d(-24, 32, 0)

            PerspectiveCamera {
                id: orbitCamera
                // Explicit position (not the z: shortcut) so the orbit
                // controller reads the correct initial distance at init.
                position: Qt.vector3d(0, 0, 0.95)
                clipNear: 0.01
                clipFar: 50
            }
        }

        OrbitCameraController {
            id: orbitController
            anchors.fill: parent
            origin: cameraOrigin
            camera: orbitCamera
            xSpeed: 220
            ySpeed: 220
        }
    }

    // pH readout chip (2D overlay, engine values)
    Rectangle {
        anchors.top: parent.top
        anchors.topMargin: Theme.spMd
        anchors.right: parent.right
        anchors.rightMargin: Theme.spMd
        radius: Theme.radiusSm
        color: Theme.surface
        opacity: 0.92
        border.color: Theme.border
        implicitWidth: phRow.implicitWidth + Theme.spMd * 2
        implicitHeight: phRow.implicitHeight + Theme.spSm * 2

        Row {
            id: phRow
            anchors.centerIn: parent
            spacing: Theme.spSm

            Text {
                text: "pH"
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.caption.size
                font.weight: 700
            }
            Text {
                text: root.currentPh.toFixed(2)
                color: Theme.primary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.body.size
                font.weight: 700
            }
            Text {
                text: root.addedMl.toFixed(1) + " mL"
                color: Theme.textMuted
                font.family: Theme.fontFamily
                font.pixelSize: Theme.caption.size
            }
        }
    }

    Text {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.spSm
        anchors.horizontalCenter: parent.horizontalCenter
        text: Theme.tr(" Drag to orbit · Scroll to zoom · Right-drag to pan",
                        "برای چرخش بکشید · برای زوم اسکرول کنید · راست‌کلیک برای جابه‌جایی")
        color: Theme.textMuted
        font.family: Theme.fontFamily
        font.pixelSize: Theme.caption.size
    }

    Component.onCompleted: {
        applyPreset("default")
        console.log("[diag] lab camera pos=" + orbitCamera.position + " scenePos=" + orbitCamera.scenePosition)
    }

    function applyPreset(name) {
        orbitCamera.z = 0.95
        if (name === "front") {
            cameraOrigin.eulerRotation = Qt.vector3d(-12, 0, 0)
        } else if (name === "top") {
            cameraOrigin.eulerRotation = Qt.vector3d(-78, 0, 0)
        } else if (name === "side") {
            cameraOrigin.eulerRotation = Qt.vector3d(-14, 90, 0)
        } else {
            cameraOrigin.eulerRotation = Qt.vector3d(-24, 32, 0)
        }
    }
}
