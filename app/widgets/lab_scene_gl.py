import math

import numpy as np
from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QMatrix4x4, QPainter, QSurfaceFormat, QVector3D, QVector4D
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from app.styles.theme import FONT_FAMILY

try:
    from OpenGL import GL
except Exception:
    GL = None

_VERT = """
#version 330 core
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNorm;
uniform mat4 uMVP;
uniform mat4 uModel;
out vec3 vNorm;
out vec3 vWorld;
void main()
{
    vec4 wp = uModel * vec4(aPos, 1.0);
    vWorld = wp.xyz;
    vNorm = mat3(uModel) * aNorm;
    gl_Position = uMVP * wp;
}
"""

_FRAG = """
#version 330 core
uniform vec4 uColor;
uniform vec3 uLightDir;
uniform vec3 uCamPos;
in vec3 vNorm;
in vec3 vWorld;
out vec4 fragColor;
void main()
{
    vec3 n = normalize(vNorm);
    vec3 l = normalize(uLightDir);
    vec3 v = normalize(uCamPos - vWorld);
    float diff = max(dot(n, l), 0.0);
    vec3 hv = normalize(l + v);
    float spec = pow(max(dot(n, hv), 0.0), 48.0) * 0.35;
    float fres = pow(1.0 - max(dot(n, v), 0.0), 2.0);
    vec3 col = uColor.rgb * (0.38 + 0.72 * diff) + spec;
    float alpha = uColor.a;
    if (uColor.a < 0.9) {
        alpha = clamp(alpha + fres * 0.20, 0.0, 1.0);
    }
    fragColor = vec4(col, alpha);
}
"""

_VERT_ES1 = """
attribute vec3 aPos;
attribute vec3 aNorm;
uniform mat4 uMVP;
uniform mat4 uModel;
varying vec3 vNorm;
varying vec3 vWorld;
void main()
{
    vec4 wp = uModel * vec4(aPos, 1.0);
    vWorld = wp.xyz;
    vNorm = mat3(uModel[0].xyz, uModel[1].xyz, uModel[2].xyz) * aNorm;
    gl_Position = uMVP * wp;
}
"""

_FRAG_ES1 = """
precision highp float;
uniform vec4 uColor;
uniform vec3 uLightDir;
uniform vec3 uCamPos;
varying vec3 vNorm;
varying vec3 vWorld;
void main()
{
    vec3 n = normalize(vNorm);
    vec3 l = normalize(uLightDir);
    vec3 v = normalize(uCamPos - vWorld);
    float diff = max(dot(n, l), 0.0);
    vec3 hv = normalize(l + v);
    float spec = pow(max(dot(n, hv), 0.0), 48.0) * 0.35;
    float fres = pow(1.0 - max(dot(n, v), 0.0), 2.0);
    vec3 col = uColor.rgb * (0.38 + 0.72 * diff) + spec;
    float alpha = uColor.a;
    if (uColor.a < 0.9) {
        alpha = clamp(alpha + fres * 0.20, 0.0, 1.0);
    }
    gl_FragColor = vec4(col, alpha);
}
"""


def _lathe(profile, segments=48):
    rings = len(profile)
    positions = []
    normals = []
    indices = []
    for i, (r, y) in enumerate(profile):
        if i == 0:
            tr, ty = profile[1][0] - r, profile[1][1] - y
        elif i == rings - 1:
            tr, ty = r - profile[i - 1][0], y - profile[i - 1][1]
        else:
            tr = profile[i + 1][0] - profile[i - 1][0]
            ty = profile[i + 1][1] - profile[i - 1][1]
        for j in range(segments):
            theta = 2.0 * math.pi * j / segments
            c, s = math.cos(theta), math.sin(theta)
            positions.append((r * c, y, r * s))
            nx, ny, nz = c * ty, -r * tr, s * ty
            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            if length < 1e-9:
                normals.append((0.0, 1.0 if ty >= 0 else -1.0, 0.0))
            else:
                normals.append((nx / length, ny / length, nz / length))
    for i in range(rings - 1):
        for j in range(segments):
            j2 = (j + 1) % segments
            a = i * segments + j
            b = i * segments + j2
            c = (i + 1) * segments + j
            d = (i + 1) * segments + j2
            indices.extend([a, c, b, b, c, d])
    verts = np.zeros((len(positions), 6), dtype=np.float32)
    verts[:, :3] = np.array(positions, dtype=np.float32)
    verts[:, 3:] = np.array(normals, dtype=np.float32)
    return verts, np.array(indices, dtype=np.uint32)


def _cylinder(r_bottom, r_top, height, segments=48, caps=True):
    if caps:
        profile = [(0.0, 0.0), (r_bottom, 0.0), (r_top, height), (0.0, height)]
    else:
        profile = [(r_bottom, 0.0), (r_top, height)]
    return _lathe(profile, segments)


def _torus(radius, tube, segments=44, tube_segments=12):
    positions = []
    normals = []
    indices = []
    for i in range(segments):
        u = 2.0 * math.pi * i / segments
        cu, su = math.cos(u), math.sin(u)
        for j in range(tube_segments):
            v = 2.0 * math.pi * j / tube_segments
            cv, sv = math.cos(v), math.sin(v)
            ring_r = radius + tube * cv
            positions.append((ring_r * cu, tube * sv, ring_r * su))
            normals.append((cv * cu, sv, cv * su))
    for i in range(segments):
        for j in range(tube_segments):
            i2 = (i + 1) % segments
            j2 = (j + 1) % tube_segments
            a = i * tube_segments + j
            b = i2 * tube_segments + j
            c = i * tube_segments + j2
            d = i2 * tube_segments + j2
            indices.extend([a, b, c, b, d, c])
    verts = np.zeros((len(positions), 6), dtype=np.float32)
    verts[:, :3] = np.array(positions, dtype=np.float32)
    verts[:, 3:] = np.array(normals, dtype=np.float32)
    return verts, np.array(indices, dtype=np.uint32)


def _box():
    faces = [
        ((0, 0, 1), [(-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)]),
        ((0, 0, -1), [(.5, -.5, -.5), (-.5, -.5, -.5), (-.5, .5, -.5), (.5, .5, -.5)]),
        ((1, 0, 0), [(.5, -.5, .5), (.5, -.5, -.5), (.5, .5, -.5), (.5, .5, .5)]),
        ((-1, 0, 0), [(-.5, -.5, -.5), (-.5, -.5, .5), (-.5, .5, .5), (-.5, .5, -.5)]),
        ((0, 1, 0), [(-.5, .5, .5), (.5, .5, .5), (.5, .5, -.5), (-.5, .5, -.5)]),
        ((0, -1, 0), [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, -.5, .5), (-.5, -.5, .5)]),
    ]
    positions = []
    normals = []
    indices = []
    for normal, quad in faces:
        base = len(positions)
        for point in quad:
            positions.append(point)
            normals.append(normal)
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    verts = np.zeros((len(positions), 6), dtype=np.float32)
    verts[:, :3] = np.array(positions, dtype=np.float32)
    verts[:, 3:] = np.array(normals, dtype=np.float32)
    return verts, np.array(indices, dtype=np.uint32)


def _sphere(segments=18, rings=12):
    profile = []
    for i in range(rings + 1):
        phi = math.pi * i / rings
        profile.append((max(math.sin(phi), 0.0), -math.cos(phi)))
    profile.reverse()
    return _lathe(profile, segments)


def _t(x, y, z):
    m = np.eye(4)
    m[0, 3], m[1, 3], m[2, 3] = x, y, z
    return m


def _s(x, y, z):
    m = np.eye(4)
    m[0, 0], m[1, 1], m[2, 2] = x, y, z
    return m


def _rx(deg):
    a = math.radians(deg)
    m = np.eye(4)
    m[1, 1], m[1, 2] = math.cos(a), -math.sin(a)
    m[2, 1], m[2, 2] = math.sin(a), math.cos(a)
    return m


def _ry(deg):
    a = math.radians(deg)
    m = np.eye(4)
    m[0, 0], m[0, 2] = math.cos(a), math.sin(a)
    m[2, 0], m[2, 2] = -math.sin(a), math.cos(a)
    return m


def _rz(deg):
    a = math.radians(deg)
    m = np.eye(4)
    m[0, 0], m[0, 1] = math.cos(a), -math.sin(a)
    m[1, 0], m[1, 1] = math.sin(a), math.cos(a)
    return m


def _perspective(fovy_deg=42.0, aspect=1.5, near=0.1, far=60.0):
    f = 1.0 / math.tan(math.radians(fovy_deg) / 2.0)
    m = np.zeros((4, 4))
    m[0, 0] = f / max(aspect, 0.05)
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2.0 * far * near / (near - far)
    m[3, 2] = -1.0
    return m


def _look_at(eye, target, up=np.array([0.0, 1.0, 0.0])):
    fwd = target - eye
    fwd = fwd / np.linalg.norm(fwd)
    right = np.cross(fwd, up)
    right = right / np.linalg.norm(right)
    true_up = np.cross(right, fwd)
    m = np.eye(4)
    m[0, :3] = right
    m[1, :3] = true_up
    m[2, :3] = -fwd
    m[:3, 3] = -np.array([np.dot(right, eye), np.dot(true_up, eye), -np.dot(fwd, eye)])
    return m


def _qmat(matrix):
    return QMatrix4x4(*[float(value) for value in np.asarray(matrix, dtype=np.float64).flatten()])


def _hex_rgba(value, alpha=1.0):
    try:
        text = str(value or "#38BDF8").lstrip("#")
        return (
            int(text[0:2], 16) / 255.0,
            int(text[2:4], 16) / 255.0,
            int(text[4:6], 16) / 255.0,
            float(alpha),
        )
    except Exception:
        return (0.22, 0.74, 0.97, float(alpha))


def _solid(hex_color, alpha=1.0):
    return _hex_rgba(hex_color, alpha)


class LabSceneGLWidget(QOpenGLWidget):
    drop_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        fmt = QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(QSurfaceFormat.CoreProfile)
        fmt.setDepthBufferSize(24)
        fmt.setSwapBehavior(QSurfaceFormat.DoubleBuffer)
        self.setFormat(fmt)
        self.setMinimumSize(320, 200)
        self.setFocusPolicy(Qt.StrongFocus)
        self._gl_error = ""
        self._dark = True
        self.state = {}
        self.azimuth = 28.0
        self.elevation = 19.0
        self.distance = 5.6
        self.target = np.array([0.0, 0.92, 0.0])
        self._angle = 0.0
        self._bubble_time = 0.0
        self._dragging = False
        self._last_pos = QPoint()
        self._prepared = False
        self._program = None
        self._meshes = {}
        self._eye = np.array([0.0, 2.0, 5.0])
        self._bubble_seeds = [
            (0.12 + (i % 5) * 0.17, 0.35 + (i % 7) * 0.11, (i * 0.37) % 1.0) for i in range(14)
        ]
        self._mesh_data = {
            "unit_box": _box(),
            "unit_cylinder": _cylinder(1.0, 1.0, 1.0, 44, caps=True),
            "cone_tip": _cylinder(0.02, 0.075, 0.20, 28, caps=False),
            "beaker_glass": _lathe([(0.0, 0.0), (0.48, 0.0), (0.52, 0.035), (0.52, 1.02)], 56),
            "beaker_rim": _torus(0.52, 0.022, 52, 10),
            "burette_glass": _lathe(
                [(0.0, 0.0), (0.02, 0.0), (0.055, 0.16), (0.075, 0.30), (0.075, 1.08), (0.0, 1.08)], 32
            ),
            "burette_rim": _torus(0.075, 0.014, 28, 8),
            "flask_glass": _lathe(
                [(0.0, 0.0), (0.30, 0.0), (0.34, 0.05), (0.33, 0.09), (0.11, 0.60), (0.095, 0.66), (0.095, 0.88), (0.0, 0.88)],
                48,
            ),
            "flask_liquid": _lathe([(0.0, 0.012), (0.28, 0.012), (0.31, 0.05), (0.215, 0.27), (0.0, 0.27)], 48),
            "sphere": _sphere(18, 12),
        }
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(50)

    def set_state(self, state: dict):
        self.state = state or {}
        self.update()

    def set_theme_mode(self, dark: bool = True):
        self._dark = bool(dark)
        self.update()

    def reset_view(self):
        self.azimuth = 28.0
        self.elevation = 19.0
        self.distance = 5.6
        self.update()

    def _tick(self):
        animate = False
        if self.state.get("stirrer_on"):
            self._angle = (self._angle + 3.0 + float(self.state.get("stirrer_rpm") or 0) / 55.0) % 360.0
            animate = True
        if self.state.get("hotplate_on"):
            self._bubble_time += 0.045
            animate = True
        if animate:
            self.update()

    def initializeGL(self):
        if GL is None:
            self._prepared = False
            self._gl_error = "PyOpenGL unavailable"
            return
        self._gl_error = ""
        try:
            from PySide6.QtGui import QOpenGLContext
            from PySide6.QtOpenGL import QOpenGLBuffer, QOpenGLShader, QOpenGLShaderProgram, QOpenGLVertexArrayObject

            current = QOpenGLContext.currentContext()
            is_es = bool(current is not None and current.isOpenGLES())

            def _adapt(source, es):
                body = "\n".join(
                    line for line in source.splitlines() if not line.strip().startswith("#version")
                )
                if es:
                    return "#version 300 es\nprecision highp float;\n" + body
                return "#version 330 core\n" + body

            # Some platforms (ANGLE on Windows) report a desktop context while
            # only accepting GLSL ES shaders (sometimes only ES 1.00), and Qt
            # may prepend its own version header, so try several dialects:
            # detected one first, then the others. Errors are kept for logs.
            def _body(source):
                return "\n".join(
                    line for line in source.splitlines() if not line.strip().startswith("#version")
                )

            vert_body = _body(_VERT)
            frag_body = _body(_FRAG)
            no_version = (vert_body, frag_body)
            es300 = (
                "#version 300 es\n" + vert_body,
                "#version 300 es\nprecision highp float;\n" + frag_body,
            )
            desktop = ("#version 330 core\n" + vert_body, "#version 330 core\n" + frag_body)
            es100 = (_VERT_ES1, _FRAG_ES1)
            named = [("noversion", no_version), ("es300", es300), ("desktop", desktop), ("es100", es100)]
            if not is_es:
                named = [named[2], named[0], named[1], named[3]]
            self._program = None
            logs = []
            for cand_name, (vert_src, frag_src) in named:
                program = QOpenGLShaderProgram(self)
                program.bindAttributeLocation("aPos", 0)
                program.bindAttributeLocation("aNorm", 1)
                ok = program.addShaderFromSourceCode(QOpenGLShader.Vertex, vert_src)
                stage = "vertex"
                if ok:
                    stage = "fragment"
                    ok = program.addShaderFromSourceCode(QOpenGLShader.Fragment, frag_src)
                if ok:
                    stage = "link"
                    ok = program.link()
                if ok:
                    self._program = program
                    break
                logs.append(f"{cand_name}@{stage}: {program.log().strip()}")
                program.setParent(None)
                program.deleteLater()
            if self._program is None:
                raise RuntimeError(" | ".join(logs)[:900] or "shader compilation failed")
            for name, (verts, indices) in self._mesh_data.items():
                vao = QOpenGLVertexArrayObject()
                vao.create()
                vao.bind()
                vbo = QOpenGLBuffer(QOpenGLBuffer.VertexBuffer)
                vbo.create()
                vbo.bind()
                vbo.allocate(verts.tobytes(), int(verts.nbytes))
                ibo = QOpenGLBuffer(QOpenGLBuffer.IndexBuffer)
                ibo.create()
                ibo.bind()
                ibo.allocate(indices.tobytes(), int(indices.nbytes))
                self._program.enableAttributeArray(0)
                self._program.setAttributeBuffer(0, GL.GL_FLOAT, 0, 3, 24)
                self._program.enableAttributeArray(1)
                self._program.setAttributeBuffer(1, GL.GL_FLOAT, 12, 3, 24)
                vao.release()
                self._meshes[name] = (vao, ibo, int(len(indices)), vbo)
            self._prepared = True
            self._gl_error = ""
        except Exception as exc:
            self._prepared = False
            self._gl_error = f"{type(exc).__name__}: {exc}"

    def _draw(self, name, model, color, mvp):
        entry = self._meshes.get(name)
        if entry is None or self._program is None:
            return
        vao, _ibo, count, _vbo = entry
        self._program.setUniformValue("uMVP", _qmat(mvp))
        self._program.setUniformValue("uModel", _qmat(model))
        self._program.setUniformValue("uColor", QVector4D(*color))
        self._program.setUniformValue("uLightDir", QVector3D(-0.45, 0.85, 0.65))
        self._program.setUniformValue("uCamPos", QVector3D(float(self._eye[0]), float(self._eye[1]), float(self._eye[2])))
        vao.bind()
        GL.glDrawElements(GL.GL_TRIANGLES, count, GL.GL_UNSIGNED_INT, None)
        vao.release()

    def paintGL(self):
        if GL is None or not self._prepared:
            return
        width = max(1, self.width())
        height = max(1, self.height())
        GL.glViewport(0, 0, width, height)
        aspect = width / height
        az = math.radians(self.azimuth)
        el = math.radians(max(-5.0, min(70.0, self.elevation)))
        # Compensate for very wide viewports so the apparatus fills the frame
        # instead of leaving large empty side margins.
        dist = self.distance * min(1.0, max(0.78, 2.2 / aspect))
        eye = self.target + dist * np.array(
            [math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]
        )
        self._eye = eye
        mvp = _perspective(42.0, aspect, 0.1, 60.0) @ _look_at(eye, self.target)
        bg = (0.043, 0.07, 0.125) if self._dark else (0.78, 0.86, 0.95)
        GL.glClearColor(*bg, 1.0)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glDepthFunc(GL.GL_LEQUAL)
        GL.glEnable(GL.GL_BLEND)
        GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)

        beaker_x, beaker_base = -0.28, 0.19
        burette_x, burette_z = 0.02, 0.02
        liquid_color = _hex_rgba(self.state.get("liquid_color") or "#38BDF8", 0.92)
        fill = float(self.state.get("beaker_fill_fraction") or 0.0)
        fill = max(0.0, min(1.0, fill))
        level_h = 0.05 + fill * 0.80
        burette_frac = float(self.state.get("burette_remaining_ml") or 50.0) / 50.0
        burette_frac = max(0.0, min(1.0, burette_frac))

        self._program.bind()
        self._draw("unit_box", _t(0, 1.35, -1.02) @ _s(4.4, 2.7, 0.08), _solid("#13233D"), mvp)
        self._draw("unit_box", _t(0, -0.10, 0) @ _s(4.2, 0.20, 2.0), _solid("#243650"), mvp)
        self._draw("unit_box", _t(0, 0.012, 0) @ _s(4.2, 0.025, 2.0), _solid("#2E4566"), mvp)
        self._draw("unit_cylinder", _t(beaker_x, 0.205, 0) @ _s(0.60, 0.012, 0.60), (0, 0, 0, 0.32), mvp)
        self._draw("unit_cylinder", _t(-1.32, 0.012, 0.28) @ _s(0.40, 0.012, 0.40), (0, 0, 0, 0.32), mvp)

        self._draw("unit_box", _t(beaker_x, 0.08, 0) @ _s(1.02, 0.16, 1.02), _solid("#3B4B63"), mvp)
        self._draw("unit_cylinder", _t(beaker_x, 0.16, 0) @ _s(0.44, 0.035, 0.44), _solid("#1E293B"), mvp)

        self._draw("unit_box", _t(0.98, 0.035, -0.32) @ _s(0.82, 0.07, 0.52), _solid("#52627A"), mvp)
        self._draw("unit_cylinder", _t(0.98, 0.07, -0.32) @ _s(0.028, 2.05, 0.028), _solid("#9FB2C8"), mvp)
        self._draw("unit_cylinder", _t(burette_x, 1.96, -0.16) @ _rz(-90) @ _s(0.022, 0.98, 0.022), _solid("#9FB2C8"), mvp)
        self._draw("unit_box", _t(burette_x, 1.50, burette_z) @ _s(0.10, 0.055, 0.10), _solid("#E11D48"), mvp)

        self._draw("unit_cylinder", _t(burette_x, 1.52, burette_z) @ _s(0.058, max(burette_frac * 0.92, 0.001), 0.058), _solid("#7DD3FC", 0.85), mvp)
        self._draw("sphere", _t(burette_x, 1.28, burette_z) @ _s(0.030, 0.052, 0.030), _solid("#7DD3FC", 0.9), mvp)

        flask_liquid = (liquid_color[0], liquid_color[1], liquid_color[2], 0.88)
        self._draw("flask_liquid", _t(-1.32, 0.01, 0.28), flask_liquid, mvp)

        self._draw("unit_cylinder", _t(beaker_x, beaker_base + 0.035, 0) @ _s(0.47, level_h, 0.47), liquid_color, mvp)
        self._draw(
            "unit_cylinder",
            _t(beaker_x, beaker_base + 0.055, 0) @ _ry(self._angle) @ _rz(90) @ _t(0, -0.21, 0) @ _s(0.034, 0.42, 0.034),
            _solid("#F1F5F9"),
            mvp,
        )
        if self.state.get("hotplate_on") and level_h > 0.08:
            for radius_seed, angle_seed, phase in self._bubble_seeds:
                yy = beaker_base + 0.07 + ((phase + self._bubble_time) % 1.0) * max(level_h - 0.08, 0.01)
                ang = angle_seed * 6.28318
                bx = beaker_x + math.cos(ang) * radius_seed * 0.45
                bz = math.sin(ang) * radius_seed * 0.45
                br = 0.016 + (int(angle_seed * 100) % 3) * 0.007
                self._draw("sphere", _t(bx, yy, bz) @ _s(br, br, br), (1.0, 1.0, 1.0, 0.55), mvp)

        self._draw("unit_cylinder", _t(0.24, 0.42, 0.14) @ _rz(-16) @ _s(0.032, 0.82, 0.032), _solid("#64748B"), mvp)
        self._draw("unit_box", _t(1.30, 0.20, 0.40) @ _s(0.64, 0.40, 0.46), _solid("#1E293B"), mvp)
        self._draw("unit_box", _t(1.30, 0.24, 0.635) @ _s(0.50, 0.22, 0.02), _solid("#10B981"), mvp)

        GL.glDepthMask(False)
        glass = (0.72, 0.87, 1.0, 0.16)
        self._draw("beaker_glass", _t(beaker_x, beaker_base, 0), glass, mvp)
        self._draw("beaker_rim", _t(beaker_x, beaker_base + 1.02, 0), glass, mvp)
        self._draw("burette_glass", _t(burette_x, 1.30, burette_z), (0.72, 0.87, 1.0, 0.20), mvp)
        self._draw("burette_rim", _t(burette_x, 2.38, burette_z), glass, mvp)
        self._draw("flask_glass", _t(-1.32, 0.01, 0.28), (0.72, 0.87, 1.0, 0.15), mvp)
        GL.glDepthMask(True)
        self._program.release()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        if not self._prepared:
            self._draw_fallback(painter)
        self._draw_overlay(painter)
        painter.end()

    def _draw_overlay(self, painter: QPainter):
        ph_text = "pH --"
        if "ph" in self.state:
            try:
                ph_text = f"pH {float(self.state['ph']):.2f}"
            except Exception:
                pass
        painter.setPen(QColor("#E7EFFA"))
        font = QFont(FONT_FAMILY)
        font.setPointSize(13)
        font.setBold(True)
        painter.setFont(font)
        painter.setBrush(QColor(8, 15, 28, 165))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(12, 12, 104, 34, 9, 9)
        painter.setPen(QColor("#E7EFFA"))
        painter.drawText(24, 35, ph_text)
        hint_font = QFont(FONT_FAMILY)
        hint_font.setPointSize(10)
        painter.setFont(hint_font)
        painter.setPen(QColor(210, 225, 245, 180))
        painter.drawText(14, max(24, self.height() - 14), "بکشید تا بچرخد • اسکرول برای بزرگ‌نمایی • دوبار کلیک: بازنشانی نما")

    def _draw_fallback(self, painter: QPainter):
        w, h = max(1, self.width()), max(1, self.height())
        painter.fillRect(self.rect(), QColor("#0B1220"))
        painter.setPen(QColor("#243650"))
        painter.setBrush(QColor("#243650"))
        painter.drawRect(16, int(h * 0.82), w - 32, int(h * 0.12))
        fill = float(self.state.get("beaker_fill_fraction") or 0.0)
        bx = int(w * 0.38)
        by = int(h * 0.30)
        bw, bh = int(w * 0.30), int(h * 0.52)
        liquid_h = int(bh * max(0.0, min(1.0, fill)) * 0.9)
        painter.setPen(QColor("#7DD3FC"))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(bx, by, bw, bh)
        painter.setBrush(QColor(str(self.state.get("liquid_color") or "#38BDF8")))
        painter.setPen(Qt.NoPen)
        if liquid_h > 2:
            painter.drawRect(bx + 3, by + bh - liquid_h, bw - 6, liquid_h - 3)
        painter.setPen(QColor("#7DD3FC"))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(int(w * 0.74), int(h * 0.14), 18, int(h * 0.55))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._last_pos = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            pos = event.position().toPoint()
            dx = pos.x() - self._last_pos.x()
            dy = pos.y() - self._last_pos.y()
            self.azimuth += dx * 0.35
            self.elevation = max(-5.0, min(70.0, self.elevation + dy * 0.25))
            self._last_pos = pos
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = False
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.reset_view()
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event):
        step = 0.90 if event.angleDelta().y() > 0 else 1.11
        self.distance = max(3.2, min(8.5, self.distance * step))
        self.update()
        super().wheelEvent(event)
