// Receives what the sketch sends with osc_send("/name", …).
const
    inConn = op.inObject("Connection", null, "Plotart"),
    inName = op.inString("Name", "/plotart/x"),
    outValue = op.outNumber("Value"),
    outText = op.outString("Text"),
    outArray = op.outArray("Array"),
    outTrigger = op.outTrigger("Received");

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
    cleanup = [conn.want("osc"), conn.on("osc", receive)];
}

function receive(m)
{
    if (m.address !== "/" + inName.get().replace(/^\/+/, "")) return;
    outArray.setRef(m.values);
    outValue.set(Number(m.values[0]) || 0);
    outText.set(m.values.length ? String(m.values[0]) : "");
    outTrigger.trigger();
}
