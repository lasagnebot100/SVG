// plotart.exe: das Fenster um das Studio. Startet Python (plotart/desktop.py) unsichtbar, zeigt das Studio mit WebView2
// (dem Browser-Teil von Windows) und kümmert sich um alles, was eine Web-Seite nicht kann.
using System;
using System.IO;
using System.IO.Pipes;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace PlotartApp
{
    static class Program
    {
        public static readonly string AppDir = AppDomain.CurrentDomain.BaseDirectory;
        public static readonly string DataDir = Environment.GetEnvironmentVariable("PLOTART_APP_DATA") ??
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "plotart");
        const string Name = "plotart-app";             // auch in plotart.iss: Der Installer wartet, bis es diesen Mutex nicht mehr gibt
        static string PipeName => Name + "-" + Environment.UserName;

        [STAThread]
        static void Main(string[] args)
        {
            Native.SetCurrentProcessExplicitAppUserModelID("plotart.Studio");   // gleiche Kennung wie die Verknüpfung
            string file = args.Length > 0 && File.Exists(args[0]) ? Path.GetFullPath(args[0]) : "";
            using (var mutex = new Mutex(true, @"Local\" + Name, out bool first))
            {
                if (!first) { Tell(file); return; }    // läuft schon: Fenster nach vorne holen, Datei übergeben
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
                Application.ThreadException += (s, e) => { Log.Write("Fehler: " + e.Exception); };
                Directory.CreateDirectory(DataDir);
                Log.Open();
                var window = new MainWindow(file);
                new Thread(() => Listen(window)) { IsBackground = true }.Start();
                Application.Run(window);
                string setup = window.SetupToRun;
                GC.KeepAlive(mutex);
                mutex.ReleaseMutex();
                if (setup != null)
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(setup, "/SILENT /SUPPRESSMSGBOXES /NORESTART /update=1")
                        { UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(setup) });
            }
        }

        static void Tell(string file)
        {
            try
            {
                using (var pipe = new NamedPipeClientStream(".", PipeName, PipeDirection.Out))
                {
                    pipe.Connect(3000);
                    Native.AllowSetForegroundWindow(-1);
                    var data = Encoding.UTF8.GetBytes(file);
                    pipe.Write(data, 0, data.Length);
                }
            }
            catch (Exception) { /* das erste plotart beendet sich gerade */ }
        }

        static void Listen(MainWindow window)
        {
            while (true)
            {
                try
                {
                    using (var pipe = new NamedPipeServerStream(PipeName, PipeDirection.In, 1))
                    {
                        pipe.WaitForConnection();
                        string file = new StreamReader(pipe, Encoding.UTF8).ReadToEnd();
                        window.BeginInvoke((Action)(() => window.CalledAgain(file)));
                    }
                }
                catch (Exception e) { Log.Write("Zweiter Start: " + e.Message); Thread.Sleep(1000); }
            }
        }
    }

    /// <summary>plotart.log im Datenordner; die vorige Sitzung bleibt als plotart.alt.log.</summary>
    static class Log
    {
        public static readonly string File = Path.Combine(Program.DataDir, "plotart.log");
        static StreamWriter writer;

        public static void Open()
        {
            try
            {
                string old = Path.ChangeExtension(File, ".alt.log");
                if (System.IO.File.Exists(File)) { System.IO.File.Delete(old); System.IO.File.Move(File, old); }
                writer = new StreamWriter(new FileStream(File, FileMode.Create, FileAccess.Write, FileShare.ReadWrite), new UTF8Encoding(false)) { AutoFlush = true };
            }
            catch (IOException) { /* ohne Protokoll geht es auch */ }
        }

        public static void Write(string line)
        {
            var w = writer;
            if (w != null) lock (w) w.WriteLine(DateTime.Now.ToString("HH:mm:ss ") + line);
        }
    }
}
