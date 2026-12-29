// Das Hauptfenster und die Nebenfenster (Ausgabe für den Beamer, Vorschau von Web-Seiten).
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace PlotartApp
{
    /// <summary>Fenster mit einer Web-Ansicht: Titel, Symbol, Vollbild, neue Fenster, fremde Seiten im Browser.</summary>
    class WebWindow : Form
    {
        protected readonly WebView2 View = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.FromArgb(29, 31, 34) };
        protected CoreWebView2Environment Env;
        FormBorderStyle border; FormWindowState before;

        protected WebWindow()
        {
            Text = "plotart";
            BackColor = Color.FromArgb(29, 31, 34);
            using (var s = typeof(WebWindow).Assembly.GetManifestResourceStream("plotart.ico")) Icon = new Icon(s);
            AutoScaleMode = AutoScaleMode.Dpi;
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            Native.DarkTitle(Handle);
        }

        protected virtual string Origin => null;

        bool Own(string url) => Origin != null && Uri.TryCreate(url, UriKind.Absolute, out var u) && u.GetLeftPart(UriPartial.Authority) == Origin;

        protected static void OpenOutside(string url)
        {
            if (!Uri.TryCreate(url, UriKind.Absolute, out var u) || u.Scheme != "http" && u.Scheme != "https" && u.Scheme != "mailto") return;
            try { Process.Start(new ProcessStartInfo(u.AbsoluteUri) { UseShellExecute = true }); }
            catch (Exception e) { Log.Write("Browser: " + e.Message); }
        }

        protected async Task Connect(CoreWebView2Environment env)
        {
            Env = env;
            await View.EnsureCoreWebView2Async(env);
            var web = View.CoreWebView2;
            web.Settings.IsStatusBarEnabled = false;
            web.Settings.IsSwipeNavigationEnabled = false;
            web.DocumentTitleChanged += (s, e) => Text = string.IsNullOrWhiteSpace(web.DocumentTitle) ? "plotart" : web.DocumentTitle;
            web.ContainsFullScreenElementChanged += (s, e) => FullScreen(web.ContainsFullScreenElement);
            web.NavigationStarting += (s, e) =>
            {
                // Links hinaus gehören in den Browser; eine hineingezogene Datei darf das Studio nicht ersetzen
                if (Own(e.Uri) || e.Uri.StartsWith("about:") || e.Uri.StartsWith("blob:") || e.Uri.StartsWith("data:")) return;
                e.Cancel = true;
                OpenOutside(e.Uri);
            };
            web.NewWindowRequested += async (s, e) =>
            {
                e.Handled = true;
                if (!Own(e.Uri) && !e.Uri.StartsWith("blob:") && !e.Uri.StartsWith("about:")) { OpenOutside(e.Uri); return; }
                Log.Write("Neues Fenster: " + e.Uri);
                var wait = e.GetDeferral();
                try
                {
                    var f = e.WindowFeatures;
                    var child = new ChildWindow(Origin, f.HasSize ? new Size((int)f.Width, (int)f.Height) : new Size(1000, 700));
                    child.Show();
                    await child.Connect(Env);
                    e.NewWindow = child.Web;           // gleiche Sitzung: Die Fenster dürfen miteinander reden
                    Log.Write("Neues Fenster bereit");
                }
                catch (Exception x) { Log.Write("Neues Fenster: " + x); }
                finally { wait.Complete(); }
            };
        }

        void FullScreen(bool on)
        {
            if (on)
            {
                border = FormBorderStyle; before = WindowState;
                WindowState = FormWindowState.Normal;      // sonst bleibt die Taskleiste sichtbar
                FormBorderStyle = FormBorderStyle.None;
                WindowState = FormWindowState.Maximized;
            }
            else { FormBorderStyle = border; WindowState = before; }
        }
    }

    class ChildWindow : WebWindow
    {
        readonly string origin;
        protected override string Origin => origin;
        public CoreWebView2 Web => View.CoreWebView2;

        public ChildWindow(string origin, Size size)
        {
            this.origin = origin;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(Math.Max(320, size.Width) * DeviceDpi / 96, Math.Max(240, size.Height) * DeviceDpi / 96);
            Controls.Add(View);
        }

        public new async Task Connect(CoreWebView2Environment env)
        {
            await base.Connect(env);
            View.CoreWebView2.WindowCloseRequested += (s, e) => Close();
        }

        protected override void OnFormClosed(FormClosedEventArgs e) { base.OnFormClosed(e); View.Dispose(); }
    }

    class MainWindow : WebWindow
    {
        readonly Backend backend = new Backend();
        readonly Label splash;
        readonly Timer answer = new Timer { Interval = 4000 };
        readonly string place = Path.Combine(Program.DataDir, "fenster.txt");
        string file, origin;
        bool allowed, closing, connected, shown;
        public string SetupToRun { get; private set; }
        protected override string Origin => origin;

        public MainWindow(string file)
        {
            this.file = file;
            splash = new Label { Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, Text = "plotart startet …",
                                 ForeColor = Color.FromArgb(238, 240, 242), Font = new Font("Segoe UI", 15f) };
            Controls.Add(splash);
            MinimumSize = new Size(760, 520);
            RestorePlace();
            answer.Tick += (s, e) => NoAnswer();
            backend.Ready += url => Later(() => ShowStudio(url));
            backend.Crashed += () => Later(Crashed);
        }

        void Later(Action a) { if (IsHandleCreated && !IsDisposed) BeginInvoke(a); }

        protected override async void OnLoad(EventArgs e)
        {
            base.OnLoad(e);
            try { backend.Start(); }
            catch (Exception x) { Fail("plotart ist beschädigt und muss neu installiert werden.", x); return; }
            try
            {
                var options = new CoreWebView2EnvironmentOptions { Language = "de-AT" };
                // nur für desktop/test_app.py: Zugang für das Prüfprogramm, sonst immer zu
                if (int.TryParse(Environment.GetEnvironmentVariable("PLOTART_APP_TEST_PORT"), out int port))
                    options.AdditionalBrowserArguments = "--remote-debugging-port=" + port;
                var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(Program.DataDir, "webview"), options);
                Controls.Add(View);                       // muss sichtbar sein, sonst wartet WebView2 ewig auf sein Fenster;
                splash.BringToFront();                    // darüber liegt bis zum ersten Bild die Startanzeige
                await Connect(env);
                View.CoreWebView2.WebMessageReceived += Message;
                View.CoreWebView2.ProcessFailed += (s, x) =>
                {
                    Log.Write("Ansicht abgestürzt: " + x.ProcessFailedKind);
                    if (x.ProcessFailedKind == CoreWebView2ProcessFailedKind.RenderProcessExited) View.Reload();
                };
                View.CoreWebView2.NavigationCompleted += (s, x) => { if (origin != null && x.IsSuccess) { Log.Write("Studio sichtbar"); shown = true; splash.Visible = false; View.Focus(); } };
                connected = true;
                Log.Write("WebView2 " + env.BrowserVersionString);
                if (backend.Url != null) ShowStudio(backend.Url);
            }
            catch (WebView2RuntimeNotFoundException x)
            {
                Fail("Es fehlt „Microsoft Edge WebView2“, der Teil von Windows, der das Studio anzeigt.\n\n" +
                     "Kostenlos bei Microsoft: https://developer.microsoft.com/microsoft-edge/webview2/", x);
            }
            catch (Exception x) { Fail("Das Fenster konnte nicht aufgebaut werden.", x); }
        }

        void ShowStudio(string url)
        {
            if (!connected || closing) return;
            origin = new Uri(url).GetLeftPart(UriPartial.Authority);
            if (file != "") { backend.Send("open " + file); file = ""; }
            View.CoreWebView2.Navigate(url);
        }

        public void CalledAgain(string newFile)
        {
            if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal;
            Activate();
            if (newFile == "") return;
            if (origin == null) file = newFile; else backend.Send("open " + newFile);
        }

        // ------------------------------------------------------------------ Nachrichten des Studios (static/desktop.js)
        async void Message(object sender, CoreWebView2WebMessageReceivedEventArgs e)
        {
            if (origin == null || !e.Source.StartsWith(origin + "/")) return;
            string word;
            try { word = e.TryGetWebMessageAsString(); } catch (ArgumentException) { return; }
            if (word == "closing" || word == "stay") answer.Stop();
            else if (word == "quit") await Quit();
            else if (word == "folder") await ChangeFolder();
            else if (word == "install")
            {
                // immer diese eine Datei; geladen und geprüft hat sie plotart/desktop.py
                string setup = Path.Combine(Program.DataDir, "update", "plotart-setup.exe");
                if (File.Exists(setup)) { SetupToRun = setup; await Quit(); }
            }
        }

        async Task ChangeFolder()
        {
            string folder = FolderDialog.Pick(Handle, "Ordner mit deinen Skizzen wählen");
            if (folder == null) return;
            origin = null; splash.Text = "Ordner wird geöffnet …"; splash.Visible = true; splash.BringToFront(); shown = false;
            backend.Send("folder " + folder);
            await backend.Stop();
            if (!closing) backend.Start();
        }

        // ------------------------------------------------------------------ Schließen
        protected override async void OnFormClosing(FormClosingEventArgs e)
        {
            base.OnFormClosing(e);
            if (allowed) return;
            if (e.CloseReason == CloseReason.WindowsShutDown) { SavePlace(); backend.Stop().Wait(4000); return; }
            e.Cancel = true;
            if (closing) return;
            if (origin == null || !shown) { await Quit(); return; }
            answer.Stop(); answer.Start();
            View.CoreWebView2.PostWebMessageAsString("close");
        }

        async void NoAnswer()
        {
            answer.Stop();
            if (closing) return;
            if (MessageBox.Show(this, "Das Studio antwortet nicht. Trotzdem beenden?\n\nDer letzte Stand ist als Sicherung gespeichert.", "plotart",
                                MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes) await Quit();
        }

        async Task Quit()
        {
            if (closing) return;
            closing = true;
            SavePlace();
            Hide();
            await backend.Stop();
            allowed = true;
            Close();
        }

        // Fehlt das Python-Programm mitten in der Arbeit, geht nichts verloren: Der Code steht noch im Fenster
        void Crashed()
        {
            if (closing) return;
            if (MessageBox.Show(this, "Der Rechenteil von plotart wurde unerwartet beendet. Neu starten?\n\nDein Code bleibt erhalten. Protokoll:\n" + Log.File, "plotart",
                                MessageBoxButtons.YesNo, MessageBoxIcon.Warning) == DialogResult.Yes) backend.Start();
            else { allowed = true; Close(); }
        }

        void Fail(string text, Exception x)
        {
            Log.Write(x.ToString());
            MessageBox.Show(this, text + "\n\nProtokoll: " + Log.File, "plotart", MessageBoxButtons.OK, MessageBoxIcon.Error);
            allowed = true;
            backend.Stop().Wait(13000);
            Close();
        }

        // ------------------------------------------------------------------ Größe und Ort merken
        void SavePlace()
        {
            var r = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds;
            try { File.WriteAllText(place, $"{r.X} {r.Y} {r.Width} {r.Height} {(WindowState == FormWindowState.Maximized ? 1 : 0)}"); }
            catch (IOException) { }
        }

        void RestorePlace()
        {
            StartPosition = FormStartPosition.Manual;
            var area = Screen.PrimaryScreen.WorkingArea;
            int w = Math.Min(area.Width, 1500 * DeviceDpi / 96), h = Math.Min(area.Height, 940 * DeviceDpi / 96);
            Bounds = new Rectangle(area.X + (area.Width - w) / 2, area.Y + (area.Height - h) / 2, w, h);
            try
            {
                var n = File.ReadAllText(place).Split(' ').Select(int.Parse).ToArray();
                var r = new Rectangle(n[0], n[1], n[2], n[3]);
                // nur, wenn die Titelleiste noch auf einem angeschlossenen Bildschirm liegt
                if (Screen.AllScreens.Any(s => s.WorkingArea.Contains(r.X + r.Width / 2, r.Y + 10))) Bounds = r;
                if (n[4] == 1) WindowState = FormWindowState.Maximized;
            }
            catch (Exception) { /* erster Start */ }
        }
    }
}
