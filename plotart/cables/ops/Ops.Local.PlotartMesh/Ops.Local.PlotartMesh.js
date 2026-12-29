// The 3D bodies of the sketch as one geometry, with normals and vertex colours.
const
    inConn = op.inObject("Connection", null, "Plotart"),
    inScale = op.inFloat("Scale", 1),
    inLight = op.inBool("Light", true),
    outGeom = op.outObject("Geometry", null, "geometry"),
    outTriangles = op.outNumber("Triangles"),
    outTrigger = op.outTrigger("Updated");

let last = null;

let conn = null, cleanup = [];

inConn.onChange = () =>
{
    if (conn === inConn.get()) return;
    leave();
    conn = inConn.get();
    if (conn && conn.on) enter();
};
op.onDelete = leave;
op.toWorkPortsNeedToBeLinked(inConn);

function leave()
{
    cleanup.forEach((fn) => { fn(); });
    cleanup = [];
    conn = null;
}

function enter()
{
    cleanup = [conn.want("mesh"), conn.on("mesh", receive)];
}

function receive(m)
{
    last = m;
    const n = m.vertices.length, s = inScale.get();
    outTriangles.set(n / 9);
    op.setUiError("empty", n ? null : "Diese Skizze enthält keine 3D-Körper.", 0);
    if (!n) { outGeom.setRef(null); return; }
    const geom = new CGL.Geometry("plotart");
    const vertices = new Float32Array(n);
    for (let i = 0; i < n; i++) vertices[i] = m.vertices[i] * s;
    geom.vertices = vertices;
    geom.vertexNormals = new Float32Array(m.normals);
    geom.setAttribute("attrVertColor", inLight.get() ? shade(m) : new Float32Array(m.colors), 4);
    geom.texCoords = new Float32Array(n / 3 * 2);
    outGeom.setRef(geom);
    op.setUiError("cut", m.cut ? "Die Skizze hat mehr als 60.000 Dreiecke, der Rest fehlt." : null, 1);
    outTrigger.trigger();
}

// A lamp at the upper left, mixed into the vertex colours: BasicMaterial shows them, but knows no lights.
function shade(m)
{
    const colors = new Float32Array(m.colors);
    for (let i = 0; i < m.normals.length / 3; i++)
    {
        const d = m.normals[i * 3] * -0.4 + m.normals[i * 3 + 1] * 0.7 + m.normals[i * 3 + 2] * 0.6;
        const light = 0.35 + 0.65 * Math.max(0, d);
        for (let k = 0; k < 3; k++) colors[i * 4 + k] *= light;
    }
    return colors;
}

inScale.onChange = inLight.onChange = () => { if (last) receive(last); };
