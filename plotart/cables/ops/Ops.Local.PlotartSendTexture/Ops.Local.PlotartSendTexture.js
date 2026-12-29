// Sends a texture to the sketch, where live_image("cables") returns it.
const
    inUpdate = op.inTrigger("Update"),
    inConn = op.inObject("Connection", null, "Plotart"),
    inTex = op.inTexture("Texture"),
    inActive = op.inBool("Active", true),
    inWidth = op.inInt("Max Width", 512),
    inFps = op.inFloat("Max FPS", 15),
    next = op.outTrigger("Next"),
    outCount = op.outNumber("Pictures Sent");

const gl = op.patch.cgl.gl;
const big = document.createElement("canvas"), small = document.createElement("canvas");
let fb = null, busy = false, lastTime = 0, count = 0, pixels = null;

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

function enter() {}

inUpdate.onTriggered = () =>
{
    const now = performance.now();
    if (inActive.get() && conn && conn.ready() && !busy && now - lastTime >= 1000 / Math.max(0.1, inFps.get()))
    {
        const tex = inTex.get();
        if (tex && tex.tex) { lastTime = now; send(tex); }
    }
    next.trigger();
};

function send(tex)
{
    const w = tex.width, h = tex.height;
    if (!fb) fb = gl.createFramebuffer();
    const before = gl.getParameter(gl.FRAMEBUFFER_BINDING);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex.tex, 0);
    const readable = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
    if (readable)
    {
        if (!pixels || pixels.length !== w * h * 4) pixels = new Uint8Array(w * h * 4);
        gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, before);
    op.setUiError("format", readable ? null : "Dieses Texturformat lässt sich nicht lesen. Bitte 8 Bit RGBA verwenden.");
    if (!readable) return;

    big.width = w;
    big.height = h;
    big.getContext("2d").putImageData(new ImageData(new Uint8ClampedArray(pixels), w, h), 0, 0);
    const k = Math.min(1, Math.max(16, inWidth.get()) / w);
    small.width = Math.max(1, Math.round(w * k));
    small.height = Math.max(1, Math.round(h * k));
    const ctx = small.getContext("2d");
    ctx.setTransform(1, 0, 0, -1, 0, small.height);            // textures start with the bottom row
    ctx.drawImage(big, 0, 0, small.width, small.height);
    busy = true;
    small.toBlob((blob) =>
    {
        busy = false;
        if (blob && conn && conn.send(blob)) outCount.set(++count);
    }, "image/webp", 0.9);
}
