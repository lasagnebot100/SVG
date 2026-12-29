// Connection to plotart (Studio or "plotart live") and the picture of the running sketch as a texture.
const
    inUrl = op.inString("Address", "ws://127.0.0.1:8765"),
    inToken = op.inString("Token", ""),
    inActive = op.inBool("Active", true),
    inImage = op.inBool("Receive Picture", true),
    inWidth = op.inInt("Picture Width", 1024),
    inFormat = op.inSwitch("Format", ["PNG", "JPEG", "WebP"], "PNG"),
    inFps = op.inInt("Max FPS", 60),
    inFilter = op.inSwitch("Filter", ["nearest", "linear", "mipmap"], "linear"),
    outConn = op.outObject("Connection", null, "Plotart"),
    outTex = op.outTexture("Texture"),
    outNew = op.outTrigger("New Picture"),
    outConnected = op.outBoolNum("Connected"),
    outStatus = op.outString("Status"),
    outTitle = op.outString("Sketch Title"),
    outSeed = op.outNumber("Seed"),
    outAspect = op.outNumber("Aspect", 1),
    outFrame = op.outNumber("Frame"),
    outBeat = op.outNumber("Beat"),
    outBpm = op.outNumber("BPM");

inToken.setUiAttribs({ "hidePort": true });
op.setPortGroup("Picture", [inImage, inWidth, inFormat, inFps, inFilter]);

const cgl = op.patch.cgl;
const listeners = {};
const wants = { "image": 0, "lines": 0, "mesh": 0, "osc": 0 };
let socket = null, retry = null, configLater = null, deleted = false;
let decoding = false, waiting = null;
let texture = null;

// Everything the other Plotart ops need. They listen with on() and say with want() what plotart shall send.
const connection = {
    "sketch": null,
    "connected": false,
    on(type, fn)
    {
        (listeners[type] = listeners[type] || new Set()).add(fn);
        return () => { listeners[type].delete(fn); };
    },
    want(kind)
    {
        wants[kind]++;
        configure();
        return () => { wants[kind]--; configure(); };
    },
    send(message)
    {
        if (!connection.connected) return false;
        socket.send(message instanceof Blob ? message : JSON.stringify(message));
        return true;
    },
    // pictures are only sent when the last one is on its way – otherwise they would pile up
    "ready": () => { return connection.connected && socket.bufferedAmount === 0; }
};

function emit(type, message)
{
    for (const fn of listeners[type] || []) fn(message);
}

function hello()
{
    const want = Object.keys(wants).filter((k) => { return wants[k] > 0; });
    if (inImage.get()) want.push("image");
    return {
        "type": "hello", "name": "cables", "token": inToken.get(), "want": want,
        "width": Math.max(16, inWidth.get()), "format": inFormat.get().toLowerCase(), "fps": inFps.get()
    };
}

function configure()
{
    clearTimeout(configLater);
    configLater = setTimeout(() => { connection.send(hello()); }, 30);
}

function setConnected(on, text)
{
    connection.connected = on;
    outConnected.set(on);
    outStatus.set(text);
    emit("connected", on);
}

function disconnect()
{
    clearTimeout(retry);
    if (!socket) return;
    const old = socket;
    socket = null;
    old.onopen = old.onmessage = old.onclose = null;
    old.close();
    setConnected(false, "getrennt");
}

function connect()
{
    disconnect();
    op.setUiError("connection", null);
    if (deleted || !inActive.get() || !inUrl.get()) return;
    try
    {
        socket = new WebSocket(inUrl.get());
    }
    catch (e)
    {
        outStatus.set("Adresse ungültig");
        op.setUiError("connection", "Die Adresse muss mit ws:// beginnen, zum Beispiel ws://127.0.0.1:8765");
        return;
    }
    outStatus.set("verbinde …");
    socket.binaryType = "blob";
    socket.onopen = () =>
    {
        socket.send(JSON.stringify(hello()));
        op.setUiError("connection", null);
        setConnected(true, "verbunden");
    };
    socket.onclose = () =>
    {
        socket = null;
        setConnected(false, "nicht verbunden");
        op.setUiError("connection", "plotart antwortet nicht. Läuft das Studio, und stimmt die Adresse?", 1);
        clearTimeout(retry);
        retry = setTimeout(connect, 2000);
    };
    socket.onmessage = (e) => { typeof e.data === "string" ? receive(e.data) : picture(e.data); };
}

function receive(text)
{
    const m = JSON.parse(text);
    if (m.type === "sketch")
    {
        connection.sketch = m;
        outTitle.set(m.title || "");
        outSeed.set(m.seed || 0);
        if (m.width && m.height) outAspect.set(m.width / m.height);
    }
    else if (m.type === "param" && connection.sketch)
    {
        const p = connection.sketch.params.find((x) => { return x.name === m.name; });
        if (p) p.value = m.value;
    }
    else if (m.type === "frame")
    {
        outFrame.set(m.index);
        if (m.bpm) outBpm.set(m.bpm);
        if (m.beat !== undefined) outBeat.set(m.beat);
    }
    else if (m.type === "error") op.setUiError("sketch", m.message ? "Skizze: " + m.message : null);
    emit(m.type, m);
}

function picture(blob)
{
    if (decoding) { waiting = blob; return; }        // keep only the newest one
    decoding = true;
    createImageBitmap(blob, { "colorSpaceConversion": "none", "premultiplyAlpha": "none", "imageOrientation": "flipY" })
        .then((bitmap) =>
        {
            if (!deleted)
            {
                if (!texture) texture = new CGL.Texture(cgl, { "name": "plotart", "unpackAlpha": false, "wrap": CGL.Texture.WRAP_CLAMP_TO_EDGE });
                texture.unpackAlpha = false;
                texture.initTexture(bitmap, CGL.Texture["FILTER_" + inFilter.get().toUpperCase()], true);
                outTex.setRef(texture);
                outNew.trigger();
            }
            bitmap.close();
        })
        .catch((e) => { op.logWarn("plotart: Bild nicht lesbar", e); })
        .finally(() =>
        {
            decoding = false;
            const next = waiting;
            waiting = null;
            if (next && !deleted) picture(next);
        });
}

inUrl.onChange = inToken.onChange = inActive.onChange = connect;
inImage.onChange = inWidth.onChange = inFormat.onChange = inFps.onChange = configure;

op.onDelete = () =>
{
    deleted = true;
    clearTimeout(configLater);
    disconnect();
    if (texture) texture.delete();
};

outTex.set(CGL.Texture.getEmptyTexture(cgl));
outConn.set(connection);
connect();
