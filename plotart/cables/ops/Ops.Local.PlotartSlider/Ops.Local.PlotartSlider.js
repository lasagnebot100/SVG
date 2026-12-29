// Moves one slider of the sketch. Mode "0-1" maps 0…1 to the whole range of the slider.
const
    inConn = op.inObject("Connection", null, "Plotart"),
    inName = op.inDropDown("Slider", [""], "", true),
    inActive = op.inBool("Send", true),
    inMode = op.inSwitch("Mode", ["0-1", "Value"], "0-1"),
    inValue = op.inFloat("Value", 0.5),
    outValue = op.outNumber("Current Value"),
    outText = op.outString("Current Text"),
    outMin = op.outNumber("Min"),
    outMax = op.outNumber("Max"),
    outFound = op.outBoolNum("Found"),
    outNames = op.outArray("All Sliders");

let lastSent, timer = null, lastTime = 0;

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
    cleanup = [
        conn.on("sketch", show), conn.on("param", show),
        conn.on("connected", () => { lastSent = undefined; })
    ];
    show();
}

function spec()
{
    const all = conn && conn.sketch ? conn.sketch.params : [];
    return all.find((p) => { return p.name === inName.get(); });
}

function show()
{
    const names = conn && conn.sketch ? conn.sketch.params.map((p) => { return p.name; }) : [];
    if (JSON.stringify(names) !== JSON.stringify(outNames.get()))
    {
        inName.setUiAttribs({ "values": names });
        outNames.setRef(names);
        if (!inName.get() && names.length) inName.set(names[0]);
        if (op.isCurrentUiOp()) op.refreshParams();
    }
    const p = spec();
    outFound.set(!!p);
    op.setUiError("name", conn && conn.sketch && inName.get() && !p ? "Diese Skizze hat keinen Regler „" + inName.get() + "“." : null, 1);
    if (!p) return;
    const number = p.kind === "choice" ? p.choices.findIndex((c) => { return c[0] === p.value; }) : Number(p.value);
    outText.set(String(p.value));
    outValue.set(isNaN(number) ? 0 : number);
    outMin.set(p.kind === "int" || p.kind === "float" ? p.min : 0);
    outMax.set(p.kind === "int" || p.kind === "float" ? p.max : p.kind === "choice" ? p.choices.length - 1 : 1);
}

function wanted(p)
{
    let v = inValue.get();
    if (inMode.get() === "0-1")
    {
        const lo = outMin.get(), hi = outMax.get();
        v = lo + Math.max(0, Math.min(1, v)) * (hi - lo);
    }
    if (p.kind === "bool") return v >= 0.5;
    return p.kind === "float" ? Math.round(v * 1e5) / 1e5 : Math.round(v);
}

function send()
{
    clearTimeout(timer);
    const p = spec();
    if (!p || !inActive.get()) return;
    const rest = 25 - (performance.now() - lastTime);       // at most 40 changes per second
    if (rest > 0) { timer = setTimeout(send, rest); return; }
    const v = wanted(p);
    if (v === lastSent || !conn.send({ "type": "param", "name": p.name, "value": v })) return;
    lastSent = v;
    lastTime = performance.now();
    p.value = p.kind === "choice" ? p.choices[Math.max(0, Math.min(p.choices.length - 1, v))][0] : v;
    show();
}

inName.onChange = () => { lastSent = undefined; show(); };
inValue.onChange = inActive.onChange = inMode.onChange = send;
