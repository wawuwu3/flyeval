using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using FlyEval.DatabaseViewer;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyFileVersion("1.1.0.0")]

internal static class WorkbenchProgram
{
    [STAThread]
    private static int Main(string[] args)
    {
        if (args.SequenceEqual(new[] { "--check" }))
        {
            try
            {
                FlyEvalLauncher.PrepareEmbeddedWebsite(delegate { });
                return Snapshot.Load().tables.Count > 0 ? 0 : 1;
            }
            catch (Exception error)
            {
                Console.Error.WriteLine(error.Message);
                return 1;
            }
        }

        RegisterEmbeddedAssemblies();
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using (var window = new Workbench(args.Contains("--database"))) Application.Run(window);
        return 0;
    }

    private static void RegisterEmbeddedAssemblies()
    {
        AppDomain.CurrentDomain.AssemblyResolve += delegate(object sender, ResolveEventArgs args)
        {
            string name = new AssemblyName(args.Name).Name;
            if (name != "Microsoft.Web.WebView2.Core" && name != "Microsoft.Web.WebView2.WinForms") return null;
            return Assembly.Load(Resource(name + ".dll"));
        };
    }

    internal static byte[] Resource(string name)
    {
        using (var input = typeof(WorkbenchProgram).Assembly.GetManifestResourceStream(name))
        using (var output = new MemoryStream())
        {
            input.CopyTo(output);
            return output.ToArray();
        }
    }

    internal static string PrepareLoader()
    {
        byte[] loader = Resource("WebView2Loader.dll");
        string hash;
        using (var sha = SHA256.Create()) hash = BitConverter.ToString(sha.ComputeHash(loader)).Replace("-", "");
        string folder = Path.Combine(FlyEvalLauncher.WorkbenchData, "WebView2", hash);
        Directory.CreateDirectory(folder);
        string path = Path.Combine(folder, "WebView2Loader.dll");
        if (!File.Exists(path))
        {
            string staging = Path.Combine(folder, Guid.NewGuid().ToString("N") + ".tmp");
            try
            {
                File.WriteAllBytes(staging, loader);
                try { File.Move(staging, path); }
                catch (IOException) { if (!File.Exists(path)) throw; }
            }
            finally { File.Delete(staging); }
        }
        if (!File.ReadAllBytes(path).SequenceEqual(loader))
            throw new IOException("内置浏览器组件文件与安装包不一致：" + path);
        return folder;
    }
}

internal sealed class Workbench : Form
{
    private readonly TabControl tabs = new TabControl { Dock = DockStyle.Fill, Padding = new Point(18, 6) };
    private readonly TabPage selectionTab = new TabPage("无人机选型");
    private readonly TabPage evaluationTab = new TabPage("性能评估");
    private readonly TabPage databaseTab = new TabPage("数据库浏览");
    private readonly WebsitePane selection;
    private readonly WebsitePane evaluation;
    private Task websiteReady;
    private Task<CoreWebView2Environment> browserReady;
    private Viewer database;

    public Workbench(bool openDatabase)
    {
        Text = "FlyEval 工作台";
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(1360, 840);
        MinimumSize = new Size(1070, 710);
        AutoScaleMode = AutoScaleMode.Dpi;
        Font = new Font("Microsoft YaHei UI", 10);
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);

        selection = new WebsitePane("recalc.html?ui=new&desktop_version=workbench", "无人机选型", ConnectAsync);
        evaluation = new WebsitePane("index.html", "性能评估", ConnectAsync);
        selectionTab.Controls.Add(selection);
        evaluationTab.Controls.Add(evaluation);
        tabs.TabPages.AddRange(new[] { selectionTab, evaluationTab, databaseTab });
        var menu = new ContextMenuStrip();
        menu.Items.Add("第三方组件许可", null, delegate { ShowNotices(); });
        tabs.ContextMenuStrip = menu;
        Disposed += delegate { menu.Dispose(); };
        Controls.Add(tabs);
        if (openDatabase) tabs.SelectedTab = databaseTab;
        tabs.SelectedIndexChanged += delegate { if (Visible) ActivatePage(); };
        Shown += delegate { ActivatePage(); };
    }

    private void ShowNotices()
    {
        using (var dialog = new Form { Text = "Microsoft Edge WebView2 许可", StartPosition = FormStartPosition.CenterParent,
            ClientSize = new Size(740, 500), ShowInTaskbar = false })
        {
            dialog.Controls.Add(new TextBox { Dock = DockStyle.Fill, ReadOnly = true, Multiline = true,
                ScrollBars = ScrollBars.Vertical, Text = Encoding.UTF8.GetString(WorkbenchProgram.Resource("WebView2.LICENSE.txt"))
                    + Environment.NewLine + Encoding.UTF8.GetString(WorkbenchProgram.Resource("WebView2.NOTICE.txt")) });
            dialog.ShowDialog(this);
        }
    }

    private void ActivatePage()
    {
        if (tabs.SelectedTab == databaseTab)
        {
            if (database != null) return;
            database = new Viewer(null) { TopLevel = false, FormBorderStyle = FormBorderStyle.None,
                Dock = DockStyle.Fill, MinimumSize = Size.Empty };
            databaseTab.Controls.Add(database);
            database.Show();
        }
        else if (tabs.SelectedTab == selectionTab) selection.EnsureReady();
        else if (tabs.SelectedTab == evaluationTab) evaluation.EnsureReady();
    }

    private async Task<CoreWebView2Environment> ConnectAsync()
    {
        if (websiteReady == null || websiteReady.IsFaulted)
            websiteReady = Task.Run(() => FlyEvalLauncher.PrepareEmbeddedWebsite(delegate { }));
        await websiteReady;
        if (IsDisposed || Disposing) throw new ObjectDisposedException(Text);

        if (browserReady == null || browserReady.IsFaulted)
            browserReady = CreateBrowserAsync();
        return await browserReady;
    }

    private static async Task<CoreWebView2Environment> CreateBrowserAsync()
    {
        string folder = await Task.Run(() => WorkbenchProgram.PrepareLoader());
        CoreWebView2Environment.SetLoaderDllFolderPath(folder);
        var options = new CoreWebView2EnvironmentOptions("--proxy-bypass-list=localhost;127.0.0.1;[::1]");
        return await CoreWebView2Environment.CreateAsync(null, Path.Combine(FlyEvalLauncher.WorkbenchData, "BrowserProfile"), options);
    }
}

internal sealed class WebsitePane : UserControl
{
    private static readonly Uri LocalSite = new Uri(FlyEvalLauncher.SiteUrl);
    private readonly Uri address;
    private readonly string heading;
    private readonly Func<Task<CoreWebView2Environment>> connect;
    private readonly Label status;
    private readonly Button retry;
    private WebView2 browser;
    private bool loading;

    internal WebsitePane(string path, string label, Func<Task<CoreWebView2Environment>> connect)
    {
        address = new Uri(LocalSite, path);
        heading = label;
        this.connect = connect;
        Dock = DockStyle.Fill;
        BackColor = Color.FromArgb(240, 245, 250);
        status = new Label { AutoSize = true, MaximumSize = new Size(730, 0),
            Location = new Point(28, 33), Font = new Font("Microsoft YaHei UI", 11), ForeColor = Color.FromArgb(23, 45, 66) };
        retry = new Button { Text = "重试", AutoSize = true, Location = new Point(28, 145), Visible = false };
        retry.Click += delegate { EnsureReady(); };
        Controls.Add(status);
        Controls.Add(retry);
    }

    internal async void EnsureReady()
    {
        if (loading || browser != null || IsDisposed) return;
        loading = true;
        retry.Visible = false;
        status.Text = "正在连接本机 FlyEval 并加载" + heading + "…";
        WebView2 pending = null;
        try
        {
            var environment = await connect();
            if (IsDisposed) return;
            pending = new WebView2 { Dock = DockStyle.Fill };
            Controls.Add(pending);
            await pending.EnsureCoreWebView2Async(environment);
            if (IsDisposed) return;
            var core = pending.CoreWebView2;
            core.Settings.IsWebMessageEnabled = false;
            core.Settings.AreHostObjectsAllowed = false;
            core.NavigationStarting += delegate(object sender, CoreWebView2NavigationStartingEventArgs e)
            {
                if (IsLocal(e.Uri)) return;
                e.Cancel = true;
                if (e.IsUserInitiated) OpenExternal(e.Uri);
            };
            core.NewWindowRequested += delegate(object sender, CoreWebView2NewWindowRequestedEventArgs e)
            {
                e.Handled = true;
                if (IsLocal(e.Uri)) core.Navigate(e.Uri);
                else if (e.IsUserInitiated) OpenExternal(e.Uri);
            };
            core.NavigationCompleted += delegate(object sender, CoreWebView2NavigationCompletedEventArgs e)
            {
                if (e.IsSuccess || e.WebErrorStatus == CoreWebView2WebErrorStatus.OperationCanceled) return;
                string error = e.WebErrorStatus.ToString();
                BeginInvoke((Action)delegate
                {
                    if (IsDisposed || browser == null || browser.CoreWebView2 != core) return;
                    browser.Dispose();
                    browser = null;
                    ShowError("网页加载失败（" + error + "）");
                });
            };
            browser = pending;
            pending = null;
            browser.BringToFront();
            core.Navigate(address.AbsoluteUri);
        }
        catch (Exception error)
        {
            if (!IsDisposed)
            {
                if (browser != null) browser.Dispose();
                browser = null;
                ShowError(error.Message);
            }
        }
        finally
        {
            if (pending != null) pending.Dispose();
            loading = false;
        }
    }

    private void ShowError(string message)
    {
        status.Text = "无法打开" + heading + "。\n\n" + message;
        retry.Top = status.Bottom + 12;
        retry.Visible = true;
    }

    private static bool IsLocal(string value)
    {
        Uri uri;
        return Uri.TryCreate(value, UriKind.Absolute, out uri) && uri.Scheme == LocalSite.Scheme
            && uri.Host == LocalSite.Host && uri.Port == LocalSite.Port;
    }

    private async void OpenExternal(string value)
    {
        Uri uri;
        if (!Uri.TryCreate(value, UriKind.Absolute, out uri) || (uri.Scheme != "http" && uri.Scheme != "https")) return;
        try
        {
            await Task.Run(() =>
            {
                using (Process.Start(new ProcessStartInfo(uri.AbsoluteUri) { UseShellExecute = true })) { }
            });
        }
        catch (Exception error)
        {
            if (!IsDisposed) MessageBox.Show(this, error.Message, "无法打开链接");
        }
    }
}
