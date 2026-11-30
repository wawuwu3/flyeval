using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

internal static class FlyEvalLauncher
{
    private const string SiteRoot = @"C:\wamp\www\rflysim.com";
    private const string ApacheRoot = @"C:\wamp\bin\apache\apache2.4.9";
    private const string MysqlRoot = @"C:\wamp\bin\mysql\mysql5.6.17";
    private const string PhpRoot = @"C:\wamp\bin\php\php5.5.12";
    internal const string SiteUrl = "http://localhost/rflysim.com/";
    private const string AppVersion = "20261009-desktop3";
    internal static readonly string AppData = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "FlyEvalDesktop");
    private static readonly Lazy<string> WorkbenchDirectory = new Lazy<string>(FindWorkbenchDirectory);
    internal static string WorkbenchData { get { return WorkbenchDirectory.Value; } }
    private static readonly string LogPath = Path.Combine(AppData, "startup.log");

    private static string FindWorkbenchDirectory()
    {
        string profile = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        string[] candidates = {
            Path.Combine(profile, "FlyEvalWorkbench"),
            Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "FlyEvalWorkbench-data")
        };
        foreach (string directory in candidates)
        {
            try
            {
                Directory.CreateDirectory(directory);
                string probe = Path.Combine(directory, Guid.NewGuid().ToString("N") + ".tmp");
                using (new FileStream(probe, FileMode.CreateNew, FileAccess.Write, FileShare.None,
                    4096, FileOptions.DeleteOnClose)) { }
                return directory;
            }
            catch (UnauthorizedAccessException) { }
            catch (IOException) { }
        }
        throw new IOException("无法创建 FlyEval 工作台的本地数据目录。请将程序放到当前账户可写的文件夹后重试。");
    }

    [STAThread]
    private static int Main(string[] args)
    {
        Directory.CreateDirectory(AppData);
        bool acquired;
        using (Mutex startupLock = new Mutex(true, @"Local\FlyEvalDesktopStartup", out acquired))
        {
            if (!acquired)
            {
                MessageBox.Show("\u9009\u578b\u7a0b\u5e8f\u6b63\u5728\u542f\u52a8\uff0c\u8bf7\u7a0d\u5019\u3002", "FlyEval");
                return 2;
            }
            try
            {
                if (args.Length == 1 && args[0] == "--check")
                {
                    Prepare(delegate { });
                    Log("CHECK_OK");
                    return 0;
                }
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                using (StartupForm form = new StartupForm())
                {
                    Application.Run(form);
                    return form.Result;
                }
            }
            catch (Exception ex)
            {
                Log("ERROR: " + ex.Message);
                if (!(args.Length == 1 && args[0] == "--check"))
                    ShowError(ex);
                return 1;
            }
            finally { startupLock.ReleaseMutex(); }
        }
    }

    private static void Log(string text, string directory = null)
    {
        string path = directory == null ? LogPath : Path.Combine(directory, "startup.log");
        File.AppendAllText(path, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + " " + text + Environment.NewLine);
    }

    private static void RequireFile(string path)
    {
        if (!File.Exists(path))
            throw new InvalidOperationException("\u7f3a\u5c11\u672c\u673a\u8fd0\u884c\u6587\u4ef6\uff1a" + path);
    }

    private static bool PortReady(int port)
    {
        using (TcpClient client = new TcpClient())
        {
            try
            {
                IAsyncResult pending = client.BeginConnect("127.0.0.1", port, null, null);
                using (WaitHandle wait = pending.AsyncWaitHandle)
                {
                    if (!wait.WaitOne(400)) return false;
                    client.EndConnect(pending);
                    return true;
                }
            }
            catch (SocketException) { return false; }
        }
    }

    private static Process StartHidden(string executable, string arguments, string directory)
    {
        RequireFile(executable);
        return Process.Start(new ProcessStartInfo(executable, arguments) {
            UseShellExecute = false, CreateNoWindow = true,
            WindowStyle = ProcessWindowStyle.Hidden, WorkingDirectory = directory
        });
    }

    private static void WaitForPort(int port, Process started, string component)
    {
        try
        {
            Stopwatch timer = Stopwatch.StartNew();
            while (timer.Elapsed.TotalSeconds < 120)
            {
                if (PortReady(port)) return;
                if (started.HasExited)
                    throw new InvalidOperationException(component + "\u542f\u52a8\u5931\u8d25\uff0c\u8bf7\u68c0\u67e5 C:\\wamp\\logs\u3002");
                Thread.Sleep(250);
            }
            throw new TimeoutException(component + "\u542f\u52a8\u8d85\u65f6\u3002\u7aef\u53e3\uff1a" + port);
        }
        finally { started.Dispose(); }
    }

    private static string ReadUrl(string path)
    {
        HttpWebRequest request = (HttpWebRequest)WebRequest.Create(SiteUrl + path);
        request.Proxy = null;
        request.Timeout = 5000;
        request.ReadWriteTimeout = 5000;
        request.AllowAutoRedirect = false;
        using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
        using (StreamReader reader = new StreamReader(response.GetResponseStream()))
        {
            if (response.StatusCode != HttpStatusCode.OK)
                throw new InvalidOperationException("\u672c\u5730\u7f51\u7ad9\u8fd4\u56de\u5f02\u5e38\u72b6\u6001\u3002");
            return reader.ReadToEnd();
        }
    }

    private static void CheckDatabase(string directory)
    {
        string healthPath = Path.Combine(directory ?? AppData, "database-health.php");
        using (Stream source = Assembly.GetExecutingAssembly().GetManifestResourceStream("database-health.php"))
        using (FileStream target = File.Create(healthPath)) { source.CopyTo(target); }
        string php = Path.Combine(PhpRoot, "php.exe");
        RequireFile(php);
        ProcessStartInfo info = new ProcessStartInfo(php,
            "-c \"" + Path.Combine(ApacheRoot, @"bin\php.ini") + "\" \"" + healthPath + "\" \"" + SiteRoot + "\"");
        info.UseShellExecute = false;
        info.CreateNoWindow = true;
        info.WindowStyle = ProcessWindowStyle.Hidden;
        info.WorkingDirectory = SiteRoot;
        info.RedirectStandardOutput = true;
        info.RedirectStandardError = true;
        using (Process check = Process.Start(info))
        {
            Task<string> output = check.StandardOutput.ReadToEndAsync();
            Task<string> error = check.StandardError.ReadToEndAsync();
            if (!check.WaitForExit(15000))
            {
                check.Kill();
                throw new TimeoutException("\u6570\u636e\u5e93\u8fde\u63a5\u8d85\u65f6\u3002");
            }
            Task.WaitAll(output, error);
            if (check.ExitCode != 0 || !output.Result.Trim().StartsWith("DATABASE_OK ", StringComparison.Ordinal))
                throw new InvalidOperationException("\u65e0\u6cd5\u8bfb\u53d6\u9009\u578b\u6570\u636e\u5e93\uff0c\u8bf7\u68c0\u67e5\u672c\u5730\u6570\u636e\u5e93\u914d\u7f6e\u3002");
            Log(output.Result.Trim(), directory);
        }
    }

    private static string WaitForWebsite()
    {
        // Apache can bind its socket well before its PHP worker is ready on a cold start.
        Stopwatch timer = Stopwatch.StartNew();
        while (timer.Elapsed.TotalSeconds < 120)
        {
            try { return ReadUrl("recalc.html"); }
            catch (WebException)
            {
                Thread.Sleep(500);
            }
        }
        throw new TimeoutException("\u7f51\u7ad9\u670d\u52a1\u542f\u52a8\u8d85\u65f6\uff0c\u8bf7\u68c0\u67e5 C:\\wamp\\logs\\apache_error.log\u3002");
    }

    private static void Prepare(Action<string> status, string directory = null)
    {
        Log("Starting local selection application " + AppVersion, directory);
        RequireFile(Path.Combine(SiteRoot, "recalc.html"));
        RequireFile(Path.Combine(SiteRoot, "index.html"));
        RequireFile(Path.Combine(SiteRoot, @"js\uav-assistant-widget.js"));
        RequireFile(Path.Combine(SiteRoot, @"php\SelectionV2AiParse.php"));
        RequireFile(Path.Combine(SiteRoot, @"php\config\database.local.php"));
        status("\u6b63\u5728\u542f\u52a8\u9009\u578b\u6570\u636e\u5e93\u2026");
        if (!PortReady(3306))
        {
            // Start the existing database in user mode; never initialize or copy its data directory.
            string arguments = "--defaults-file=\"" + Path.Combine(MysqlRoot, "my.ini") + "\""
                + " --basedir=\"" + MysqlRoot + "\" --datadir=\"" + Path.Combine(MysqlRoot, "data") + "\""
                + " --port=3306 --bind-address=127.0.0.1 --explicit-defaults-for-timestamp"
                + " --lc-messages-dir=\"" + Path.Combine(MysqlRoot, "share") + "\""
                + " --log-error=\"C:\\wamp\\logs\\mysql.log\"";
            WaitForPort(3306, StartHidden(Path.Combine(MysqlRoot, @"bin\mysqld.exe"), arguments, MysqlRoot), "MySQL ");
        }
        CheckDatabase(directory);
        status("\u6b63\u5728\u542f\u52a8\u672c\u5730\u7f51\u7ad9\u2026");
        if (!PortReady(80))
        {
            string arguments = "-d \"" + ApacheRoot + "\" -f \"" + Path.Combine(ApacheRoot, @"conf\httpd.conf") + "\"";
            WaitForPort(80, StartHidden(Path.Combine(ApacheRoot, @"bin\httpd.exe"), arguments, ApacheRoot), "Apache ");
        }
        status("\u6b63\u5728\u68c0\u67e5\u9009\u578b\u548c\u8bc4\u4f30\u9875\u9762\u2026");
        string selection = WaitForWebsite();
        if (!selection.Contains("aiExperienceSlot"))
            throw new InvalidOperationException("\u672c\u5730\u7f51\u7ad9\u4e0d\u662f\u5f53\u524d\u9009\u578b\u7248\u672c\uff0c\u6216\u7aef\u53e3 80 \u88ab\u5176\u4ed6\u7a0b\u5e8f\u5360\u7528\u3002");
        ReadUrl("index.html");
        string phpResponse = ReadUrl("php/MotorPriceContribution.php");
        if (!phpResponse.Contains("method_not_allowed") || phpResponse.Contains("<?php"))
            throw new InvalidOperationException("PHP \u670d\u52a1\u672a\u6b63\u5e38\u8fd0\u884c\u3002");
        Log("WEB_OK selection/evaluation/PHP", directory);
    }

    internal static void PrepareEmbeddedWebsite(Action<string> status)
    {
        using (var startupLock = new Mutex(false, @"Local\FlyEvalDesktopStartup"))
        {
            bool acquired;
            try { acquired = startupLock.WaitOne(TimeSpan.FromSeconds(30)); }
            catch (AbandonedMutexException) { acquired = true; }
            if (!acquired) throw new TimeoutException("本机服务正在由另一个 FlyEval 窗口启动，请稍后重试。");
            try { Prepare(status, WorkbenchData); }
            finally { startupLock.ReleaseMutex(); }
        }
    }

    private static void OpenApplication()
    {
        string edge = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Microsoft\Edge\Application\msedge.exe");
        if (!File.Exists(edge))
            edge = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Microsoft\Edge\Application\msedge.exe");
        RequireFile(edge);
        string profile = Path.Combine(AppData, "BrowserProfile");
        Process.Start(new ProcessStartInfo(edge,
            "--app=\"" + SiteUrl + "recalc.html?ui=new&desktop_version=" + AppVersion + "\" --user-data-dir=\"" + profile + "\""
            + " --proxy-bypass-list=\"localhost;127.0.0.1;[::1]\""
            + " --no-first-run --no-default-browser-check --window-size=1440,960") {
                UseShellExecute = false, WorkingDirectory = AppData
            });
        Log("APP_OPENED");
    }

    private static void ShowError(Exception ex)
    {
        MessageBox.Show(ex.Message + "\n\n\u542f\u52a8\u65e5\u5fd7\uff1a" + LogPath,
            "FlyEval \u542f\u52a8\u5931\u8d25", MessageBoxButtons.OK, MessageBoxIcon.Error);
    }

    private sealed class StartupForm : Form
    {
        private readonly Label status;
        internal int Result = 1;

        internal StartupForm()
        {
            Text = "FlyEval \u65e0\u4eba\u673a\u9009\u578b";
            ClientSize = new Size(440, 150);
            StartPosition = FormStartPosition.CenterScreen;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            MinimizeBox = false;
            ControlBox = false;
            BackColor = Color.White;
            Font = new Font("Microsoft YaHei UI", 10);
            Label heading = new Label { Text = "FlyEval \u65e0\u4eba\u673a\u9009\u578b", AutoSize = true, Location = new Point(28, 25), Font = new Font("Microsoft YaHei UI", 16, FontStyle.Bold) };
            status = new Label { Text = "\u6b63\u5728\u51c6\u5907\u2026", AutoSize = false, Size = new Size(390, 32), Location = new Point(30, 74) };
            ProgressBar progress = new ProgressBar { Style = ProgressBarStyle.Marquee, MarqueeAnimationSpeed = 25, Location = new Point(30, 115), Size = new Size(380, 6) };
            Controls.Add(heading);
            Controls.Add(status);
            Controls.Add(progress);
            Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            Shown += Start;
        }

        private async void Start(object sender, EventArgs args)
        {
            try
            {
                await Task.Run(delegate {
                    Prepare(delegate(string message) { BeginInvoke((Action)delegate { status.Text = message; }); });
                });
                OpenApplication();
                Result = 0;
            }
            catch (Exception ex) { Log("ERROR: " + ex.Message); ShowError(ex); }
            Close();
        }
    }
}
