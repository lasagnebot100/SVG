// The lines of the sketch. "Segments" and "Colors" fit SimpleSpline with "Line Strip" off,
// "Splines" (one array per line) fits SplineMesh for thick lines.
const
    inConn = op.inObject("Connection", null, "Plotart"),
    inScale = op.inFloat("Scale", 1),
    inSpread = op.inFloat("Z Spread", 0),
    outSegments = op.outArray("Segments", null, 3),
    outColors = op.outArray("Colors", null, 4),
    outSplines = op.outArray("Splines"),
    outCount = op.outNumber("Line Count"),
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
    cleanup = [conn.want("lines"), conn.on("lines", receive)];
}

function receive(m)
{
    last = m;
    const lines = m.counts.length, total = m.points.length / 3;
    const seg = new Float32Array(Math.max(0, total - lines) * 6), col = new Float32Array(Math.max(0, total - lines) * 8);
    const splines = [];
    const s = inScale.get();
    let p = 0, o = 0, c = 0;
    for (let i = 0; i < lines; i++)
    {
        const z = lines > 1 ? (i / (lines - 1) - 0.5) * inSpread.get() * s : 0;    // pulls the lines apart in depth
        const spline = [];
        for (let k = 0; k < m.counts[i]; k++, p += 3)
        {
            const x = m.points[p] * s, y = m.points[p + 1] * s;
            spline.push(x, y, z);
            if (k === 0) continue;
            seg.set([m.points[p - 3] * s, m.points[p - 2] * s, z, x, y, z], o);
            o += 6;
            for (let j = 0; j < 8; j++) col[c++] = m.colors[i * 4 + j % 4];
        }
        splines.push(spline);
    }
    outColors.setRef(col);
    outSegments.setRef(seg);
    outSplines.setRef(splines);
    outCount.set(lines);
    op.setUiError("cut", m.cut ? "Die Skizze hat mehr als 200.000 Punkte, der Rest fehlt." : null, 1);
    outTrigger.trigger();
}

inScale.onChange = inSpread.onChange = () => { if (last) receive(last); };
