import QtQuick
import QtQuick.Layouts
import SmartChemistryLab 1.0

Rectangle {
    id: root

    property var padding: Theme.spLg
    default property alias content: inner.data

    radius: Theme.radiusLg
    color: Theme.surface
    border.color: Theme.border
    border.width: 1
    // Report a size hint derived from the content so parent layouts size
    // the card to its contents instead of collapsing it to zero height.
    implicitWidth: inner.implicitWidth + padding * 2
    implicitHeight: inner.implicitHeight + padding * 2

    ColumnLayout {
        id: inner
        anchors.fill: parent
        anchors.margins: root.padding
        spacing: Theme.spMd
    }
}
