using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

#if !WORKBENCH
[assembly: AssemblyFileVersion("1.0.1.0")]
#endif

namespace FlyEval.DatabaseViewer
{
    public sealed class Snapshot
    {
        public List<Dataset> tables { get; set; }
        public List<List<object[]>> points { get; set; }

        public static Snapshot Load()
        {
            using (var resource = Assembly.GetExecutingAssembly().GetManifestResourceStream("FlyEvalSnapshot.gz"))
            using (var gzip = new GZipStream(resource, CompressionMode.Decompress))
            using (var reader = new StreamReader(gzip, Encoding.UTF8))
                return new JavaScriptSerializer { MaxJsonLength = 16000000 }.Deserialize<Snapshot>(reader.ReadToEnd());
        }
    }

    public sealed class Dataset
    {
        public string key { get; set; }
        public string title { get; set; }
        public string subtitle { get; set; }
        public List<Field> columns { get; set; }
        public List<object[]> rows { get; set; }
        public int visible { get; set; }
        public int status { get; set; }
        internal Dictionary<object[], string[]> searchIndex { get; private set; }

        internal void BuildSearchIndex()
        {
            searchIndex = new Dictionary<object[], string[]>(rows.Count);
            foreach (var row in rows)
                searchIndex.Add(row, row.Take(columns.Count).Select(Viewer.Display).ToArray());
        }
    }

    public sealed class Field
    {
        public string title { get; set; }
        public bool numeric { get; set; }
    }

    internal static class Program
    {
        [STAThread]
        private static int Main(string[] args)
        {
            try
            {
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                using (var window = new Viewer(null))
                    Application.Run(window);
                return 0;
            }
            catch (Exception error)
            {
                MessageBox.Show("无法打开 FlyEval 数据库浏览器。\n\n" + error.Message,
                    "FlyEval", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return 1;
            }
        }
    }

    public sealed class Viewer : Form
    {
        private static readonly Color Canvas = Color.FromArgb(240, 245, 250);
        private static readonly Color Ink = Color.FromArgb(23, 45, 66);
        private static readonly Color Muted = Color.FromArgb(75, 96, 116);
        private static readonly Color Navy = Color.FromArgb(16, 37, 59);
        private static readonly Color Accent = Color.FromArgb(0, 100, 129);
        private static readonly Color Teal = Color.FromArgb(0, 125, 114);
        private static readonly Color Amber = Color.FromArgb(163, 98, 20);

        private const int PageSize = 200;
        private Snapshot snapshot;
        private readonly Panel content = new Panel { Dock = DockStyle.Fill };
        private readonly FlowLayoutPanel menu;
        private readonly Dictionary<string, Button> nav = new Dictionary<string, Button>();
        private readonly Timer searchTimer = new Timer { Interval = 170 };
        private Dataset current;
        private List<object[]> filtered = new List<object[]>();
        private TextBox search;
        private ComboBox brand, status, metric;
        private DataGridView grid, pointGrid;
        private Label count, rowTitle;
        private Button previousPage, nextPage;
        private TextBox properties;
        private LinkLabel source;
        private CurvePlot plot;
        private int sortIndex = -1;
        private bool descending;
        private bool updating;
        private int pageOffset;

        public Viewer(Snapshot data)
        {
            snapshot = data;
            Text = "FlyEval 数据库浏览器";
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(1320, 800);
            MinimumSize = new Size(1030, 670);
            AutoScaleMode = AutoScaleMode.Dpi;
            BackColor = Canvas;
            ForeColor = Ink;
            Font = new Font("Microsoft YaHei UI", 9F);
            Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);

            var shell = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 2, RowCount = 1 };
            shell.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 202));
            shell.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            shell.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
            Controls.Add(shell);
            menu = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.TopDown,
                WrapContents = false, AutoScroll = true, Padding = new Padding(13, 24, 8, 0), BackColor = Navy,
                Margin = new Padding(0) };
            var logo = LabelText("FlyEval", 24, FontStyle.Bold, Color.White);
            logo.Margin = new Padding(10, 0, 0, 0);
            menu.Controls.Add(logo);
            var tag = LabelText("动力与部件数据库", 9, FontStyle.Regular, Color.FromArgb(172, 195, 215));
            tag.Margin = new Padding(11, 3, 0, 25);
            menu.Controls.Add(tag);
            shell.Controls.Add(menu, 0, 0);
            content.Margin = new Padding(0);
            shell.Controls.Add(content, 1, 0);
            searchTimer.Tick += delegate { searchTimer.Stop(); ApplyFilter(); };
            if (snapshot != null)
            {
                PrepareSnapshot(snapshot);
                SetSnapshot(snapshot);
            }
            else
            {
                Page("home", "正在加载数据库", "正在读取内置快照…");
                Shown += async delegate { await LoadSnapshotAsync(); };
            }
        }

        private static Snapshot PrepareSnapshot(Snapshot data)
        {
            foreach (var table in data.tables) table.BuildSearchIndex();
            return data;
        }

        private async Task LoadSnapshotAsync()
        {
            try
            {
                var data = await Task.Run(() => PrepareSnapshot(Snapshot.Load()));
                if (!IsDisposed && !Disposing) SetSnapshot(data);
            }
            catch (Exception error)
            {
                if (!IsDisposed && !Disposing)
                    Page("home", "数据库加载失败", error.Message);
            }
        }

        private void SetSnapshot(Snapshot data)
        {
            snapshot = data;
            AddNav(menu, "home", "数据总览", ShowDashboard);
            foreach (var table in snapshot.tables)
            {
                var dataset = table;
                AddNav(menu, table.key, table.title, () => ShowDataset(dataset));
            }
            ShowDashboard();
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing) searchTimer.Dispose();
            base.Dispose(disposing);
        }

        private static Label LabelText(string text, float size, FontStyle style, Color color)
        {
            return new Label { Text = text, AutoSize = true, Font = new Font("Microsoft YaHei UI", size, style), ForeColor = color };
        }

        private static Button ActionButton(string text, int width)
        {
            var button = new Button { Text = text, Width = width, Height = 34, FlatStyle = FlatStyle.Flat,
                BackColor = Accent, ForeColor = Color.White, Cursor = Cursors.Hand, UseVisualStyleBackColor = false };
            button.FlatAppearance.BorderSize = 0;
            return button;
        }

        private void AddNav(Control menu, string key, string label, Action click)
        {
            var button = ActionButton(label, 171);
            button.Height = 40;
            button.TextAlign = ContentAlignment.MiddleLeft;
            button.Padding = new Padding(10, 0, 0, 0);
            button.Margin = new Padding(0, 1, 0, 4);
            button.FlatAppearance.MouseOverBackColor = Color.FromArgb(33, 66, 93);
            button.Click += delegate { click(); };
            nav.Add(key, button);
            menu.Controls.Add(button);
        }

        private TableLayoutPanel Page(string key, string title, string caption, params int[] topRows)
        {
            searchTimer.Stop();
            if (content.Controls.Count > 0)
            {
                Control previous = content.Controls[0];
                content.Controls.Remove(previous);
                previous.Dispose();
            }
            foreach (var item in nav) item.Value.BackColor = item.Key == key ? Accent : Navy;
            var page = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(22, 17, 22, 15),
                ColumnCount = 1, RowCount = topRows.Length + 2 };
            page.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            page.RowStyles.Add(new RowStyle(SizeType.Absolute, 78));
            foreach (int height in topRows) page.RowStyles.Add(new RowStyle(SizeType.Absolute, height));
            page.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
            var heading = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.TopDown, WrapContents = false,
                Margin = new Padding(0) };
            heading.Controls.Add(LabelText(title, 22, FontStyle.Bold, Ink));
            heading.Controls.Add(LabelText(caption, 9, FontStyle.Regular, Muted));
            page.Controls.Add(heading, 0, 0);
            content.Controls.Add(page);
            return page;
        }

        private Dataset Find(string key) { return snapshot.tables.First(t => t.key == key); }

        private void ShowDashboard()
        {
            current = null;
            var page = Page("home", "数据库总览", "离线快照  /  动力组合 2026-11-16  ·  工作点 2026-11-06  ·  部件与报价 2026-11-10", 112);
            var cards = new TableLayoutPanel { Dock = DockStyle.Fill, Margin = new Padding(0, 0, 0, 12), ColumnCount = 3, RowCount = 1 };
            cards.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
            for (int i = 0; i < 3; i++) cards.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F / 3));
            AddCard(cards, 0, "动力组合", Find("catalog").rows.Count, "电机 · 螺旋桨 · 串数");
            AddCard(cards, 1, "性能工作点", snapshot.points.Sum(g => g.Count), Find("curves").rows.Count.ToString("N0") + " 组扫描");
            AddCard(cards, 2, "部件目录", new[] { "motor", "propeller", "esc", "battery" }.Sum(k => Find(k).rows.Count), "电机 · 螺旋桨 · 电调 · 电池");
            page.Controls.Add(cards, 0, 1);

            var coverage = new TableLayoutPanel { Dock = DockStyle.Fill, BackColor = Color.White, ColumnCount = 1,
                RowCount = 3, Padding = new Padding(16), Margin = new Padding(0) };
            coverage.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            coverage.RowStyles.Add(new RowStyle(SizeType.Absolute, 37));
            coverage.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
            coverage.RowStyles.Add(new RowStyle(SizeType.Absolute, 27));
            coverage.Controls.Add(LabelText("部件价格覆盖", 14, FontStyle.Bold, Ink), 0, 0);
            var plotPanel = new CoveragePlot(new[] { "motor", "propeller", "esc", "battery" }.Select(Find).ToArray());
            coverage.Controls.Add(plotPanel, 0, 1);
            coverage.Controls.Add(LabelText("按目录记录计数。预测价包含在独立的预测统计中。", 9, FontStyle.Regular, Muted), 0, 2);
            page.Controls.Add(coverage, 0, 2);
        }

        private static void AddCard(TableLayoutPanel cards, int index, string title, int value, string caption)
        {
            var card = new FlowLayoutPanel { Dock = DockStyle.Fill, BackColor = Color.White,
                Padding = new Padding(14, 6, 5, 0), Margin = new Padding(0, 0, index == 2 ? 0 : 10, 0),
                FlowDirection = FlowDirection.TopDown, WrapContents = false };
            card.Controls.Add(LabelText(title, 10, FontStyle.Regular, Muted));
            card.Controls.Add(LabelText(value.ToString("N0"), 23, FontStyle.Bold, Accent));
            card.Controls.Add(LabelText(caption, 9, FontStyle.Regular, Muted));
            cards.Controls.Add(card, index, 0);
        }

        private void ShowDataset(Dataset data)
        {
            updating = true;
            current = data;
            sortIndex = -1;
            descending = false;
            filtered = new List<object[]>();
            var page = Page(data.key, data.title, data.subtitle, 48, 29);
            var filters = new FlowLayoutPanel { Dock = DockStyle.Fill, WrapContents = false, Margin = new Padding(0) };
            search = new TextBox { Width = 195, Height = 32, Margin = new Padding(0, 8, 10, 0),
                AccessibleName = "搜索品牌、型号或其他内容" };
            search.TextChanged += delegate { if (!updating) { searchTimer.Stop(); searchTimer.Start(); } };
            filters.Controls.Add(LabelText("搜索", 9, FontStyle.Regular, Muted));
            filters.Controls[0].Margin = new Padding(0, 11, 6, 0);
            filters.Controls.Add(search);
            brand = FilterBox(143, data.key == "mapped" ? "全部部件类型" : "全部品牌",
                data.rows.Select(r => Display(r[0])).Where(s => s.Length > 0));
            filters.Controls.Add(brand);
            status = null;
            if (data.status >= 0)
            {
                status = FilterBox(115, "全部价格", data.rows.Select(r => Display(r[data.status])));
                filters.Controls.Add(status);
            }
            var reset = new Button { Text = "清除筛选", AutoSize = false, Width = 90, Height = 34, Margin = new Padding(2, 2, 8, 0) };
            reset.Click += delegate
            {
                updating = true;
                search.Clear();
                brand.SelectedIndex = 0;
                if (status != null) status.SelectedIndex = 0;
                updating = false;
                ApplyFilter();
            };
            filters.Controls.Add(reset);
            var export = ActionButton("导出 CSV", 100);
            export.Margin = new Padding(0, 2, 0, 0);
            export.Click += async delegate { await ExportAsync(data, export); };
            filters.Controls.Add(export);
            page.Controls.Add(filters, 0, 1);
            var pagination = new FlowLayoutPanel { Dock = DockStyle.Fill, WrapContents = false, Margin = new Padding(0) };
            previousPage = PageButton("上一页", -PageSize);
            nextPage = PageButton("下一页", PageSize);
            pagination.Controls.Add(previousPage);
            pagination.Controls.Add(nextPage);
            count = LabelText("", 9, FontStyle.Regular, Muted);
            count.Margin = new Padding(9, 4, 0, 0);
            pagination.Controls.Add(count);
            page.Controls.Add(pagination, 0, 2);

            grid = Grid();
            grid.VirtualMode = true;
            for (int i = 0; i < data.visible; i++)
            {
                var col = Column(data.columns[i], i);
                if (i == 2 && (data.key == "catalog" || data.key == "curves")) col.MinimumWidth = 110;
                if (data.key == "curves" && i == 1) col.MinimumWidth = 175;
                col.SortMode = DataGridViewColumnSortMode.Programmatic;
                grid.Columns.Add(col);
            }
            grid.CellValueNeeded += delegate(object sender, DataGridViewCellValueEventArgs e)
            {
                int index = pageOffset + e.RowIndex;
                if (e.RowIndex >= 0 && index < filtered.Count) e.Value = Display(filtered[index][e.ColumnIndex]);
            };
            grid.ColumnHeaderMouseClick += delegate(object sender, DataGridViewCellMouseEventArgs e)
            {
                descending = sortIndex == e.ColumnIndex && !descending;
                sortIndex = e.ColumnIndex;
                ApplyFilter();
            };
            grid.CurrentCellChanged += delegate { if (!updating && current == data) UpdateDetails(); };
            grid.CellToolTipTextNeeded += delegate(object sender, DataGridViewCellToolTipTextNeededEventArgs e)
            {
                int index = pageOffset + e.RowIndex;
                if (e.RowIndex >= 0 && index < filtered.Count && e.ColumnIndex >= 0)
                    e.ToolTipText = Display(filtered[index][e.ColumnIndex]);
            };
            if (data.status >= 0)
                grid.CellFormatting += delegate(object sender, DataGridViewCellFormattingEventArgs e)
                {
                    if (e.ColumnIndex != data.status) return;
                    var value = e.Value as string;
                    e.CellStyle.ForeColor = value == "观测价" ? Teal : value == "预测价" ? Amber : Muted;
                };

            var split = new TableLayoutPanel { Dock = DockStyle.Fill, Margin = new Padding(0), ColumnCount = 2, RowCount = 1 };
            split.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, data.key == "curves" ? 53 : 71));
            split.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, data.key == "curves" ? 47 : 29));
            split.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
            grid.Margin = new Padding(0, 0, 11, 0);
            split.Controls.Add(grid, 0, 0);
            split.Controls.Add(data.key == "curves" ? CurveDetails() : RowDetails(), 1, 0);
            page.Controls.Add(split, 0, 3);
            updating = false;
            ApplyFilter();
        }

        private Button PageButton(string label, int offset)
        {
            var button = new Button { Text = label, Width = 66, Height = 25, Margin = new Padding(0, 0, 4, 0) };
            button.Click += delegate
            {
                int start = pageOffset + offset;
                if (start >= 0 && start < filtered.Count) ShowPage(start);
            };
            return button;
        }

        private ComboBox FilterBox(int width, string first, IEnumerable<string> options)
        {
            var combo = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = width,
                Margin = new Padding(0, 6, 10, 0), AccessibleName = first };
            combo.Items.Add(first);
            combo.Items.AddRange(options.Where(s => s.Length > 0).Distinct(StringComparer.CurrentCultureIgnoreCase)
                .OrderBy(s => s, StringComparer.CurrentCultureIgnoreCase).Cast<object>().ToArray());
            combo.SelectedIndex = 0;
            combo.SelectedIndexChanged += delegate { if (!updating) ApplyFilter(); };
            return combo;
        }

        private static DataGridView Grid()
        {
            var grid = new DataGridView { Dock = DockStyle.Fill, BackgroundColor = Color.White,
                BorderStyle = BorderStyle.None, CellBorderStyle = DataGridViewCellBorderStyle.SingleHorizontal,
                GridColor = Canvas, RowHeadersVisible = false, ReadOnly = true, MultiSelect = false,
                AllowUserToAddRows = false, AllowUserToDeleteRows = false, AllowUserToResizeRows = false,
                SelectionMode = DataGridViewSelectionMode.FullRowSelect, EnableHeadersVisualStyles = false,
                ColumnHeadersHeight = 43, ColumnHeadersHeightSizeMode = DataGridViewColumnHeadersHeightSizeMode.DisableResizing };
            grid.RowTemplate.Height = 32;
            grid.ColumnHeadersDefaultCellStyle = new DataGridViewCellStyle { BackColor = Color.FromArgb(222, 234, 244),
                ForeColor = Ink, SelectionBackColor = Color.FromArgb(222, 234, 244), SelectionForeColor = Ink,
                Padding = new Padding(4, 0, 4, 0), WrapMode = DataGridViewTriState.True };
            grid.DefaultCellStyle = new DataGridViewCellStyle { ForeColor = Ink,
                SelectionBackColor = Color.FromArgb(201, 232, 243), SelectionForeColor = Ink, Padding = new Padding(4, 0, 4, 0) };
            grid.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(247, 250, 253);
            return grid;
        }

        private static DataGridViewColumn Column(Field field, int index)
        {
            int width = index == 0 ? 93 : index == 1 ? 220 : field.numeric ? 101 : 127;
            return new DataGridViewTextBoxColumn { HeaderText = field.title, FillWeight = width,
                AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill, MinimumWidth = index == 0 ? 75 : index == 1 ? 120 : 59,
                DefaultCellStyle = new DataGridViewCellStyle { Alignment = field.numeric ?
                    DataGridViewContentAlignment.MiddleRight : DataGridViewContentAlignment.MiddleLeft } };
        }

        private static TableLayoutPanel DetailFrame(params RowStyle[] rows)
        {
            var details = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 1, RowCount = rows.Length,
                Padding = new Padding(13, 12, 13, 10), BackColor = Color.White, Margin = new Padding(0) };
            details.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            foreach (var row in rows) details.RowStyles.Add(row);
            return details;
        }

        private Control RowDetails()
        {
            var panel = DetailFrame(new RowStyle(SizeType.Absolute, 62), new RowStyle(SizeType.Percent, 100), new RowStyle(SizeType.Absolute, 31));
            rowTitle = LabelText("", 12, FontStyle.Bold, Ink);
            rowTitle.Dock = DockStyle.Fill;
            properties = new TextBox { Dock = DockStyle.Fill, ReadOnly = true, Multiline = true, ScrollBars = ScrollBars.Vertical,
                BorderStyle = BorderStyle.None, BackColor = Color.White, ForeColor = Ink, AccessibleName = "记录明细" };
            source = new LinkLabel { Text = "打开报价来源", AutoSize = true, LinkColor = Accent, Visible = false };
            source.LinkClicked += async delegate
            {
                var url = (string)source.Tag;
                try
                {
                    await Task.Run(() => System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(url) { UseShellExecute = true }));
                }
                catch (Exception ex)
                {
                    if (!IsDisposed) MessageBox.Show(this, ex.Message, "无法打开来源");
                }
            };
            panel.Controls.Add(rowTitle, 0, 0);
            panel.Controls.Add(properties, 0, 1);
            panel.Controls.Add(source, 0, 2);
            return panel;
        }

        private static readonly string[] PointLabels = { "电压 (V)", "原始油门 (%)", "采用油门 (%)", "电流 (A)", "功率 (W)",
            "转速 (rpm)", "拉力 (g)", "力效 (g/W)", "原始扭矩 (N·m)", "补全扭矩 (N·m)", "油门来源", "扭矩来源" };

        private Control CurveDetails()
        {
            var panel = DetailFrame(new RowStyle(SizeType.Absolute, 58), new RowStyle(SizeType.Absolute, 35),
                new RowStyle(SizeType.Percent, 62), new RowStyle(SizeType.Percent, 38));
            rowTitle = LabelText("", 11, FontStyle.Bold, Ink);
            rowTitle.Dock = DockStyle.Fill;
            metric = new ComboBox { Dock = DockStyle.Top, DropDownStyle = ComboBoxStyle.DropDownList, AccessibleName = "曲线指标" };
            metric.Items.AddRange(new object[] { "油门 → 拉力", "油门 → 电流", "油门 → 功率", "电流 → 拉力", "拉力 → 力效" });
            metric.SelectedIndex = 0;
            plot = new CurvePlot();
            metric.SelectedIndexChanged += delegate { plot.Metric = metric.SelectedIndex; plot.Invalidate(); };
            pointGrid = Grid();
            pointGrid.ColumnHeadersHeight = 37;
            for (int i = 0; i < PointLabels.Length; i++)
            {
                var column = Column(new Field { title = PointLabels[i], numeric = i < 10 }, i);
                column.AutoSizeMode = DataGridViewAutoSizeColumnMode.None;
                column.Width = i < 10 ? 95 : 200;
                pointGrid.Columns.Add(column);
            }
            panel.Controls.Add(rowTitle, 0, 0);
            panel.Controls.Add(metric, 0, 1);
            panel.Controls.Add(plot, 0, 2);
            panel.Controls.Add(pointGrid, 0, 3);
            return panel;
        }

        private void ApplyFilter()
        {
            if (current == null || updating) return;
            string[] tokens = search.Text.Trim().Split((char[])null, StringSplitOptions.RemoveEmptyEntries);
            string chosenBrand = brand.SelectedIndex > 0 ? (string)brand.SelectedItem : null;
            string chosenStatus = status != null && status.SelectedIndex > 0 ? (string)status.SelectedItem : null;
            var rows = current.rows.Where(r =>
                (chosenBrand == null || string.Equals(Display(r[0]), chosenBrand, StringComparison.CurrentCultureIgnoreCase)) &&
                (chosenStatus == null || Display(r[current.status]) == chosenStatus) &&
                tokens.All(term => current.searchIndex[r].Any(value => value.IndexOf(term, StringComparison.CurrentCultureIgnoreCase) >= 0)));
            if (sortIndex >= 0)
            {
                var ordered = rows.OrderBy(r => r[sortIndex] == null || Display(r[sortIndex]).Length == 0);
                Func<object[], object> key = r => current.columns[sortIndex].numeric
                    ? (object)Convert.ToDouble(r[sortIndex], CultureInfo.InvariantCulture) : Display(r[sortIndex]);
                rows = descending ? ordered.ThenByDescending(key) : ordered.ThenBy(key);
            }
            filtered = rows.ToList();
            ShowPage(0);
        }

        private void ShowPage(int start)
        {
            updating = true;
            try
            {
                pageOffset = start;
                int size = Math.Min(PageSize, filtered.Count - pageOffset);
                grid.RowCount = size;
                for (int i = 0; i < grid.Columns.Count; i++)
                    grid.Columns[i].HeaderCell.SortGlyphDirection = i != sortIndex ? SortOrder.None : descending ? SortOrder.Descending : SortOrder.Ascending;
                if (size > 0)
                {
                    grid.CurrentCell = grid.Rows[0].Cells[0];
                    grid.FirstDisplayedScrollingRowIndex = 0;
                }
                grid.Invalidate();
                previousPage.Enabled = pageOffset > 0;
                nextPage.Enabled = pageOffset + size < filtered.Count;
                count.Text = string.Format("显示 {0:N0}–{1:N0} / {2:N0} 条匹配    共 {3:N0} 条",
                    size == 0 ? 0 : pageOffset + 1, pageOffset + size, filtered.Count, current.rows.Count);
            }
            finally { updating = false; }
            UpdateDetails();
        }

        private void UpdateDetails()
        {
            int index = grid.CurrentRow == null ? -1 : pageOffset + grid.CurrentRow.Index;
            var row = index >= 0 && index < filtered.Count ? filtered[index] : null;
            rowTitle.Text = row == null ? "无匹配记录" : Display(row[1]);
            if (current.key == "curves")
            {
                var points = row == null ? new List<object[]>() : snapshot.points[Convert.ToInt32(row[7])];
                if (row != null) rowTitle.Text += "\n" + Display(row[2]) + "  ·  " + Display(row[4]) + " V";
                plot.Points = points;
                plot.Invalidate();
                pointGrid.Rows.Clear();
                foreach (var point in points)
                {
                    var cells = point.Select(p => (object)Display(p)).ToArray();
                    for (int i = 1; i <= 2; i++)
                        if (point[i] != null) cells[i] = (Convert.ToDouble(point[i]) * 100).ToString("0.##", CultureInfo.InvariantCulture);
                    pointGrid.Rows.Add(cells);
                }
                return;
            }
            properties.Text = row == null ? "" : string.Join("\r\n\r\n", current.columns.Select((c, i) =>
                c.title + "\r\n" + (Display(row[i]).Length > 0 ? Display(row[i]) : "—")));
            properties.SelectionStart = 0;
            properties.ScrollToCaret();
            int urlIndex = current.columns.FindIndex(c => c.title == "来源链接");
            Uri uri;
            bool hasLink = row != null && urlIndex >= 0 && Uri.TryCreate(Display(row[urlIndex]), UriKind.Absolute, out uri)
                && (uri.Scheme == Uri.UriSchemeHttp || uri.Scheme == Uri.UriSchemeHttps);
            source.Tag = hasLink ? row[urlIndex] : null;
            source.Visible = hasLink;
        }

        private async Task ExportAsync(Dataset data, Button export)
        {
            if (searchTimer.Enabled)
            {
                searchTimer.Stop();
                ApplyFilter();
            }
            var rows = filtered;
            using (var dialog = new SaveFileDialog { Filter = "CSV (*.csv)|*.csv", FileName = "FlyEval_" + data.title + ".csv",
                InitialDirectory = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), RestoreDirectory = true, OverwritePrompt = true })
            {
                export.Enabled = false;
                try
                {
                    if (dialog.ShowDialog(this) != DialogResult.OK) return;
                    var path = dialog.FileName;
                    await Task.Run(() => WriteExport(path, data, rows));
                    if (!export.IsDisposed) count.Text = string.Format("已导出 {0:N0} 条匹配记录", rows.Count);
                }
                catch (Exception error)
                {
                    if (!IsDisposed) MessageBox.Show(this, error.Message, "导出失败", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
                finally
                {
                    if (!export.IsDisposed) export.Enabled = true;
                }
            }
        }

        private static void WriteExport(string path, Dataset data, List<object[]> rows)
        {
            using (var writer = new StreamWriter(path, false, new UTF8Encoding(true)))
            {
                writer.WriteLine(string.Join(",", data.columns.Select(c => CsvCell(c.title, false))));
                foreach (var row in rows)
                    writer.WriteLine(string.Join(",", data.columns.Select((col, i) => CsvCell(Display(row[i]), col.numeric))));
            }
        }

        private static string CsvCell(string value, bool numeric)
        {
            string prefix = value.TrimStart();
            if (!numeric && prefix.Length > 0 && "=+-@".Contains(prefix[0])) value = "'" + value;
            return "\"" + value.Replace("\"", "\"\"") + "\"";
        }

        internal static string Display(object value)
        {
            if (value is decimal) return ((decimal)value).ToString("0.################", CultureInfo.InvariantCulture);
            return value == null ? "" : Convert.ToString(value, CultureInfo.InvariantCulture);
        }
    }
}
