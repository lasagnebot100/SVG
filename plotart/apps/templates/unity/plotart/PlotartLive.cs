// plotart für Unity: Bild, 3D-Körper und Regler der offenen Skizze, live.
//
// Ordner „plotart“ in „Assets“ ziehen, dann diese Komponente auf ein Objekt mit Renderer legen.
//   live.Texture                         das laufende Bild
//   live.Mesh                            die 3D-Körper mit Farben je Ecke
//   live.SetSlider("Ringe", 12)          einen Regler bewegen
//   live.SendValue("/spieler/x", x)      in der Skizze: osc("/spieler/x")
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Net.WebSockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;

namespace PlotartLink
{
    [AddComponentMenu("plotart/Plotart Live")]
    public class PlotartLive : MonoBehaviour
    {
        public string url = "ws://127.0.0.1:__PORT__";
        [Tooltip("Nur nötig, wenn plotart im Netzwerk läuft")] public string token = "";
        [Tooltip("Das Bild der Skizze auf den Renderer dieses Objekts legen")] public bool picture = true;
        [Tooltip("Die 3D-Körper in den MeshFilter dieses Objekts legen")] public bool bodies = false;
        [Range(64, 4096)] public int pictureWidth = 1024;
        [Range(1, 60)] public float fps = 30;

        public Texture2D Texture { get; private set; }
        public Mesh Mesh { get; private set; }
        public Dictionary<string, object> Sketch { get; private set; }
        public bool Connected { get; private set; }
        public string Error { get; private set; } = "";

        public event Action SketchChanged, PictureChanged, MeshChanged;
        public event Action<string, List<object>> ValueReceived;      // osc_send() aus der Skizze

        // Empfangen wird in einem eigenen Task. Unity-Objekte darf nur der Hauptthread anfassen, also Update().
        readonly ConcurrentQueue<string> texts = new ConcurrentQueue<string>();
        readonly ConcurrentQueue<string> outgoing = new ConcurrentQueue<string>();
        byte[] newestPicture;
        string newestMesh;
        volatile bool open;
        CancellationTokenSource stop;

        void OnEnable()
        {
            Texture = new Texture2D(2, 2, TextureFormat.RGBA32, true);
            Mesh = new Mesh { name = "plotart", indexFormat = IndexFormat.UInt32 };
            stop = new CancellationTokenSource();
            string hello = Json.Write(new Dictionary<string, object> {
                { "type", "hello" }, { "name", "unity" }, { "format", "png" }, { "width", pictureWidth }, { "fps", fps },
                { "token", token }, { "want", Wanted() } });
            CancellationToken end = stop.Token;
            string where = url;
            Task.Run(() => Run(where, hello, end));
        }

        void OnDisable()
        {
            stop?.Cancel();
            Connected = open = false;
        }

        List<object> Wanted()
        {
            var want = new List<object> { "osc" };
            if (picture) want.Add("image");
            if (bodies) want.Add("mesh");
            return want;
        }

        // ------------------------------------------------------------ Verbindung (eigener Task)
        async Task Run(string where, string hello, CancellationToken end)
        {
            while (!end.IsCancellationRequested)
            {
                using (var ws = new ClientWebSocket())
                {
                    try
                    {
                        await ws.ConnectAsync(new Uri(where), end);
                        await Send(ws, hello, end);
                        open = true;
                        var closing = CancellationTokenSource.CreateLinkedTokenSource(end);
                        Task sender = SendLoop(ws, closing.Token);
                        try { await ReceiveLoop(ws, end); }
                        finally { closing.Cancel(); try { await sender; } catch (Exception) { } }
                    }
                    catch (Exception) { }            // plotart läuft noch nicht: gleich noch einmal
                    open = false;
                }
                try { await Task.Delay(2000, end); } catch (OperationCanceledException) { }
            }
        }

        static Task Send(ClientWebSocket ws, string text, CancellationToken end)
        {
            return ws.SendAsync(new ArraySegment<byte>(Encoding.UTF8.GetBytes(text)), WebSocketMessageType.Text, true, end);
        }

        async Task SendLoop(ClientWebSocket ws, CancellationToken end)
        {
            while (!end.IsCancellationRequested)
            {
                while (outgoing.TryDequeue(out string text)) await Send(ws, text, end);
                await Task.Delay(10, end);
            }
        }

        async Task ReceiveLoop(ClientWebSocket ws, CancellationToken end)
        {
            var part = new byte[1 << 16];
            var whole = new MemoryStream();
            while (ws.State == WebSocketState.Open)
            {
                WebSocketReceiveResult r = await ws.ReceiveAsync(new ArraySegment<byte>(part), end);
                if (r.MessageType == WebSocketMessageType.Close) return;
                whole.Write(part, 0, r.Count);
                if (!r.EndOfMessage) continue;
                byte[] data = whole.ToArray();
                whole.SetLength(0);
                if (r.MessageType == WebSocketMessageType.Binary) { Interlocked.Exchange(ref newestPicture, data); continue; }
                string text = Encoding.UTF8.GetString(data);
                if (text.StartsWith("{\"type\":\"mesh\"")) Interlocked.Exchange(ref newestMesh, text);
                else texts.Enqueue(text);
            }
        }

        // ------------------------------------------------------------ Hauptthread
        void Update()
        {
            Connected = open;
            while (texts.TryDequeue(out string text)) Take(Json.Read(text) as Dictionary<string, object>);
            byte[] png = Interlocked.Exchange(ref newestPicture, null);
            if (png != null && Texture.LoadImage(png))
            {
                if (picture && TryGetComponent(out Renderer r) && !bodies) r.material.mainTexture = Texture;
                PictureChanged?.Invoke();
            }
            string mesh = Interlocked.Exchange(ref newestMesh, null);
            if (mesh != null)
            {
                Fill(Mesh, Json.Read(mesh) as Dictionary<string, object>);
                if (TryGetComponent(out MeshFilter f)) f.sharedMesh = Mesh;
                MeshChanged?.Invoke();
            }
        }

        void Take(Dictionary<string, object> m)
        {
            if (m == null || !m.TryGetValue("type", out object type)) return;
            switch (type as string)
            {
                case "sketch":
                    Sketch = m;
                    SketchChanged?.Invoke();
                    break;
                case "param":
                    foreach (Dictionary<string, object> p in Sliders)
                        if (Equals(p["name"], m["name"])) p["value"] = m["value"];
                    SketchChanged?.Invoke();
                    break;
                case "osc":
                    ValueReceived?.Invoke((string)m["address"], (List<object>)m["values"]);
                    break;
                case "error":
                    Error = m.TryGetValue("message", out object e) ? e as string : "";
                    if (!string.IsNullOrEmpty(Error)) Debug.LogWarning("plotart: " + Error);
                    break;
            }
        }

        /// <summary>plotart rechnet rechtshändig, Unity linkshändig: z umdrehen und die Ecken andersherum.</summary>
        public static void Fill(Mesh mesh, Dictionary<string, object> m)
        {
            List<object> v = (List<object>)m["vertices"], n = (List<object>)m["normals"], c = (List<object>)m["colors"];
            int count = v.Count / 3;
            var points = new Vector3[count];
            var normals = new Vector3[count];
            var colors = new Color[count];
            var order = new int[count];
            for (int i = 0; i < count; i++)
            {
                points[i] = new Vector3(F(v[i * 3]), F(v[i * 3 + 1]), -F(v[i * 3 + 2]));
                normals[i] = new Vector3(F(n[i * 3]), F(n[i * 3 + 1]), -F(n[i * 3 + 2]));
                colors[i] = new Color(F(c[i * 4]), F(c[i * 4 + 1]), F(c[i * 4 + 2]), F(c[i * 4 + 3]));
                order[i] = i % 3 == 0 ? i : i % 3 == 1 ? i + 1 : i - 1;
            }
            mesh.Clear();
            mesh.vertices = points;
            mesh.normals = normals;
            mesh.colors = colors;
            mesh.triangles = order;
            mesh.RecalculateBounds();
        }

        static float F(object x) { return Convert.ToSingle(x); }

        // ------------------------------------------------------------ für eigene Skripte
        public List<object> Sliders
        {
            get { return Sketch != null && Sketch.TryGetValue("params", out object p) ? (List<object>)p : new List<object>(); }
        }
        public void SetSlider(string slider, object value)
        {
            Post(new Dictionary<string, object> { { "type", "param" }, { "name", slider }, { "value", value } });
        }
        public void SendValue(string address, object value)
        {
            Post(new Dictionary<string, object> { { "type", "values" }, { "values", new Dictionary<string, object> { { address, value } } } });
        }
        public void RandomSeed() { Post(new Dictionary<string, object> { { "type", "random" } }); }
        void Post(Dictionary<string, object> m) { if (open) outgoing.Enqueue(Json.Write(m)); }
    }
}
