// Der Python-Prozess hinter dem Fenster.
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;

namespace PlotartApp
{
    class Backend
    {
        Process process;
        bool stopping;
        public string Url { get; private set; }
        public event Action<string> Ready;             // beide Ereignisse kommen aus einem anderen Thread
        public event Action Crashed;

        public void Start()
        {
            stopping = false; Url = null;
            // python.exe ohne Fenster statt pythonw.exe: ffmpeg, R oder Java erben die unsichtbare Konsole, nichts blitzt auf
            var info = new ProcessStartInfo(Path.Combine(Program.AppDir, "python", "python.exe"), "-u -m plotart.desktop")
            {
                UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = Program.DataDir,
                RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8,
            };
            // ein anderes Python am Computer darf nicht dazwischenfunken
            foreach (string key in info.EnvironmentVariables.Keys.Cast<string>().Where(k => k.StartsWith("PYTHON", StringComparison.OrdinalIgnoreCase)).ToList())
                info.EnvironmentVariables.Remove(key);
            info.EnvironmentVariables["PYTHONUTF8"] = "1";
            info.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
            info.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
            info.EnvironmentVariables["PLOTART_APP"] = "1";
            var p = new Process { StartInfo = info, EnableRaisingEvents = true };
            p.OutputDataReceived += (s, e) => Line(e.Data);
            p.ErrorDataReceived += (s, e) => { if (e.Data != null) Log.Write(e.Data); };
            p.Exited += (s, e) => { if (!stopping && p == process) { Log.Write("Python beendet, Code " + p.ExitCode); Crashed?.Invoke(); } };
            process = p;
            p.Start();
            p.BeginOutputReadLine(); p.BeginErrorReadLine();
        }

        void Line(string line)
        {
            if (line == null) return;
            Log.Write(line);
            var m = Regex.Match(line, "^\\{\"plotart\": \"ready\", \"url\": \"(http://[^\"]+)\"\\}$");
            if (m.Success) { Url = m.Groups[1].Value; Ready?.Invoke(Url); }
        }

        public void Send(string line)
        {
            try
            {
                var data = Encoding.UTF8.GetBytes(line + "\n");
                process.StandardInput.BaseStream.Write(data, 0, data.Length);
                process.StandardInput.BaseStream.Flush();
            }
            catch (Exception e) { Log.Write("Nachricht kam nicht an: " + e.Message); }
        }

        /// <summary>Geordnet beenden: Python stoppt dabei ein laufendes Gerät und hebt den Stift.</summary>
        public Task Stop()
        {
            stopping = true;
            var p = process;
            if (p == null) return Task.CompletedTask;
            return Task.Run(() =>
            {
                Send("quit");
                try { if (!p.WaitForExit(12000)) { Log.Write("Python antwortet nicht, wird beendet"); p.Kill(); p.WaitForExit(3000); } }
                catch (InvalidOperationException) { }
            });
        }
    }
}
