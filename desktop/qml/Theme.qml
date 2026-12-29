pragma Singleton
import QtQuick

QtObject {
    id: root

    // -- mode inputs ----------------------------------------------------------
    // Defaults match the host defaults; Main.qml binds these three properties
    // to the C++ bridge (the `bridge` context property, which is visible in
    // Main.qml but NOT reliably visible inside this singleton's own context,
    // and importing our own module from here proved unreliable as well).
    property bool dark: true
    property string locale: "fa"
    property real fontScale: 1.0
    property bool rtl: locale === "fa"

    Component.onCompleted: console.log("[diag] Theme dark=" + dark + " locale=" + locale + " fontScale=" + fontScale)

    // -- palette (dark / light) ---------------------------------------------------
    readonly property color primary:    dark ? "#38BDF8" : "#0284C7"
    readonly property color secondaryColor: dark ? "#A78BFA" : "#7C3AED"
    readonly property color accent:     dark ? "#2DD4BF" : "#0D9488"
    readonly property color background: dark ? "#0B1220" : "#F1F5F9"
    readonly property color surface:    dark ? "#111B2E" : "#FFFFFF"
    readonly property color elevated:   dark ? "#16233C" : "#F8FAFC"
    readonly property color border:     dark ? "#22314F" : "#CBD5E1"
    readonly property color borderStrong: dark ? "#31456B" : "#94A3B8"
    readonly property color textPrimary:   dark ? "#E2E8F0" : "#0F172A"
    readonly property color textSecondary: dark ? "#94A3B8" : "#475569"
    readonly property color textMuted:     dark ? "#64748B" : "#94A3B8"
    readonly property color success: dark ? "#34D399" : "#059669"
    readonly property color warning: dark ? "#FBBF24" : "#D97706"
    readonly property color danger:  dark ? "#F87171" : "#DC2626"
    readonly property color info:    dark ? "#60A5FA" : "#2563EB"
    readonly property color textOnPrimary: "#FFFFFF"

    // -- typography (docs/TYPOGRAPHY.md) -------------------------------------------
    readonly property string fontFamily: "Vazirmatn"
    readonly property string monoFamily: "Cascadia Mono, Consolas, monospace"

    property QtObject display: QtObject {
        property int size: Math.round(28 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 700
    }
    property QtObject pageTitle: QtObject {
        property int size: Math.round(22 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 700
    }
    property QtObject section: QtObject {
        property int size: Math.round(13 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 700
    }
    property QtObject subheading: QtObject {
        property int size: Math.round(12 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 600
    }
    property QtObject body: QtObject {
        property int size: Math.round(13 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 400
    }
    property QtObject secondary: QtObject {
        property int size: Math.round(12 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 400
    }
    property QtObject caption: QtObject {
        property int size: Math.round(11 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 400
    }
    property QtObject input: QtObject {
        property int size: Math.round(13 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 400
    }
    property QtObject button: QtObject {
        property int size: Math.round(12.5 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 600
    }
    property QtObject table: QtObject {
        property int size: Math.round(12.5 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 400
    }
    property QtObject scientific: QtObject {
        property int size: Math.round(13 * root.fontScale)
        property string family: root.fontFamily
        property int weight: 500
    }
    property QtObject code: QtObject {
        property int size: Math.round(12.5 * root.fontScale)
        property string family: root.monoFamily
        property int weight: 400
    }

    // -- spacing / radii --------------------------------------------------------------
    readonly property int spXs: 4
    readonly property int spSm: 8
    readonly property int spMd: 12
    readonly property int spLg: 16
    readonly property int spXl: 24
    readonly property int spXxl: 32

    readonly property int radiusSm: 6
    readonly property int radius: 10
    readonly property int radiusLg: 14
    readonly property int radiusPill: 999

    // -- motion -------------------------------------------------------------------------
    readonly property int animFast: 120
    readonly property int animNormal: 220
    readonly property int animSlow: 360
    readonly property var animCurve: Easing.OutCubic

    // -- locale helpers -------------------------------------------------------------------
    readonly property var fa: ({
        "app_title": "آزمایشگاه شیمی هوشمند",
        "nav_dashboard": "داشبورد",
        "nav_lab": "آزمایشگاه مجازی",
        "nav_pubchem": "بانک PubChem",
        "nav_materials": "مواد ذخیره‌شده",
        "nav_molecule": "ساختار سه‌بعدی مولکول",
        "nav_assistant": "دستیار هوشمند",
        "nav_history": "تاریخچه آزمایش‌ها",
        "nav_reports": "گزارش‌ها و خروجی‌ها",
        "nav_settings": "تنظیمات",
        "collapse_sidebar": "جمع‌کردن نوار کناری",
        "expand_sidebar": "بازکردن نوار کناری",
        "engine_connected": "موتور شیمی متصل است",
        "engine_connecting": "در حال اتصال به موتور شیمی…",
        "engine_error": "اتصال به موتور شیمی برقرار نشد",
        "save": "ذخیره", "cancel": "انصراف", "delete": "حذف", "edit": "ویرایش",
        "search": "جستجو", "loading": "در حال بارگذاری…", "close": "بستن",
        "retry": "تلاش دوباره", "copy": "کپی", "add": "افزودن",
        "export": "خروجی", "import": "ورود داده", "open": "بازکردن",
        "cid_label": "شناسه در PubChem (CID)",
        "tpsa_label": "مساحت قطبی سطحی (TPSA)"
    })
    readonly property var en: ({
        "app_title": "Smart Chemistry Lab",
        "nav_dashboard": "Dashboard",
        "nav_lab": "Virtual Lab",
        "nav_pubchem": "PubChem Bank",
        "nav_materials": "Saved Materials",
        "nav_molecule": "3D Molecular Structure",
        "nav_assistant": "Smart Assistant",
        "nav_history": "Experiment History",
        "nav_reports": "Reports & Exports",
        "nav_settings": "Settings",
        "collapse_sidebar": "Collapse sidebar",
        "expand_sidebar": "Expand sidebar",
        "engine_connected": "Chemistry engine connected",
        "engine_connecting": "Connecting to chemistry engine…",
        "engine_error": "Could not connect to the chemistry engine",
        "save": "Save", "cancel": "Cancel", "delete": "Delete", "edit": "Edit",
        "search": "Search", "loading": "Loading…", "close": "Close",
        "retry": "Retry", "copy": "Copy", "add": "Add",
        "export": "Export", "import": "Import", "open": "Open",
        "cid_label": "PubChem CID",
        "tpsa_label": "Polar surface area (TPSA)"
    })

    function t(key) {
        var dict = rtl ? fa : en;
        return dict[key] !== undefined ? dict[key] : key;
    }
    function tr(enText, faText) {
        return rtl ? faText : enText;
    }
}
