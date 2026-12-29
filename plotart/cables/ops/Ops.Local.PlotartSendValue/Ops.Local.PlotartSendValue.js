// Sends a value to the sketch, where osc("/name") reads it.
const
    inConn = op.inObject("Connection", null, "Plotart"),
    inName = op.inString("Name", "/cables/wert"),
    inValue = op.inFloat("Value", 0),
    inArray = op.inArray("Array"),
    outSent = op.outBoolNum("Sent");

let timer = null, last = "", lastTime = 0;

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
    cleanup = [conn.on("connected", () => { last = ""; send(); })];
    send();
}

function send()
{
    clearTimeout(timer);
    if (!conn || !inName.get()) return;
    const rest = 16 - (performance.now() - lastTime);
    if (rest > 0) { timer = setTimeout(send, rest); return; }
    const list = inArray.isLinked() && inArray.get() ? Array.from(inArray.get()).slice(0, 64) : [inValue.get()];
    const key = inName.get() + JSON.stringify(list);
    if (key === last) return;
    const ok = conn.send({ "type": "values", "values": { [inName.get()]: list } });
    outSent.set(ok);
    if (ok) last = key;
    lastTime = performance.now();
}

inName.onChange = inValue.onChange = inArray.onChange = send;
