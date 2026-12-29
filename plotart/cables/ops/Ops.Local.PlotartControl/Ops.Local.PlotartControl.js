// Seed and playback of the sketch.
const
    inConn = op.inObject("Connection", null, "Plotart"),
    inRandom = op.inTriggerButton("Random Seed"),
    inSeed = op.inInt("Seed", 1),
    inSetSeed = op.inTriggerButton("Set Seed"),
    inPlay = op.inTriggerButton("Play"),
    inPause = op.inTriggerButton("Pause"),
    outPlaying = op.outBoolNum("Playing");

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
    const show = () => { outPlaying.set(!!(conn.sketch && conn.sketch.playing)); };
    cleanup = [conn.on("sketch", show)];
    show();
}

function send(message)
{
    if (conn) conn.send(message);
}

inRandom.onTriggered = () => { send({ "type": "random" }); };
inSetSeed.onTriggered = () => { send({ "type": "seed", "value": inSeed.get() }); };
inPlay.onTriggered = () => { send({ "type": "play" }); };
inPause.onTriggered = () => { send({ "type": "pause" }); };
