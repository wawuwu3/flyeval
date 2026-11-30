using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Linq;
using System.Windows.Forms;

namespace FlyEval.DatabaseViewer
{
    internal sealed class CoveragePlot : Panel
    {
        private readonly Dataset[] tables;
        private static readonly string[] Labels = { "观测价", "预测价", "暂无价格" };
        private static readonly Color[] Colors = { Color.FromArgb(0, 125, 114), Color.FromArgb(220, 150, 55), Color.FromArgb(207, 219, 229) };

        public CoveragePlot(Dataset[] data)
        {
            tables = data;
            Dock = DockStyle.Fill;
            BackColor = Color.White;
            ForeColor = Color.FromArgb(23, 45, 66);
            DoubleBuffered = true;
            ResizeRedraw = true;
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            var g = e.Graphics;
            for (int i = 0; i < Labels.Length; i++)
            {
                using (var fill = new SolidBrush(Colors[i])) g.FillRectangle(fill, 5 + i * 110, 13, 13, 13);
                TextRenderer.DrawText(g, Labels[i], Font, new Point(23 + i * 110, 11), ForeColor);
            }
            float step = Math.Min(95, (Height - 47) / 4f);
            if (step < 43) return;
            for (int i = 0; i < tables.Length; i++)
            {
                var table = tables[i];
                var counts = Labels.Select(label => table.rows.Count(r => Viewer.Display(r[table.status]) == label)).ToArray();
                int y = (int)(43 + i * step);
                TextRenderer.DrawText(g, table.title, Font, new Point(4, y), ForeColor);
                TextRenderer.DrawText(g, string.Format("观测 {0:N0}（{1:P1}）    预测 {2:N0}    暂无 {3:N0}    共 {4:N0} 条",
                    counts[0], (double)counts[0] / table.rows.Count, counts[1], counts[2], table.rows.Count),
                    Font, new Point(119, y), ForeColor);
                float left = 5;
                for (int j = 0; j < counts.Length; j++)
                {
                    float width = (Width - 15f) * counts[j] / table.rows.Count;
                    using (var fill = new SolidBrush(Colors[j])) g.FillRectangle(fill, left, y + 23, width, 14);
                    left += width;
                }
            }
        }
    }

    internal sealed class CurvePlot : Panel
    {
        private static readonly Color Primary = Color.FromArgb(0, 105, 137);
        private static readonly Color Estimated = Color.FromArgb(175, 99, 9);
        private static readonly Color TextColor = Color.FromArgb(49, 73, 96);
        private static readonly int[] XFields = { 2, 2, 2, 3, 6 };
        private static readonly int[] YFields = { 6, 3, 4, 6, 7 };
        private static readonly string[] XLabels = { "油门 (%)", "油门 (%)", "油门 (%)", "电流 (A)", "拉力 (g)" };
        private static readonly string[] YLabels = { "拉力 (g)", "电流 (A)", "功率 (W)", "拉力 (g)", "力效 (g/W)" };
        public List<object[]> Points = new List<object[]>();
        public int Metric;

        public CurvePlot()
        {
            Dock = DockStyle.Fill;
            BackColor = Color.White;
            DoubleBuffered = true;
            ResizeRedraw = true;
        }

        private sealed class Sample
        {
            public double X;
            public double Y;
            public bool EstimatedThrottle;
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            var g = e.Graphics;
            int xField = XFields[Metric], yField = YFields[Metric];
            bool throttle = xField == 2;
            var samples = Points.Where(p => p[xField] != null && p[yField] != null).Select(p => new Sample {
                X = (throttle ? 100 : 1) * Convert.ToDouble(p[xField]),
                Y = Convert.ToDouble(p[yField]), EstimatedThrottle = throttle && p[1] == null
            }).OrderBy(s => s.X).ToList();
            if (samples.Count == 0)
            {
                TextRenderer.DrawText(g, "没有可绘制的工作点", Font, ClientRectangle, TextColor,
                    TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
                return;
            }
            var chart = new Rectangle(68, 31, Width - 88, Height - 94);
            if (chart.Width < 50 || chart.Height < 36) return;
            double minX = Math.Min(0, samples.Min(s => s.X));
            double minY = Math.Min(0, samples.Min(s => s.Y));
            double maxX = throttle ? 100 : Scale(samples.Max(s => s.X) - minX) + minX;
            double maxY = Scale(samples.Max(s => s.Y) - minY) + minY;
            Func<double, float> sx = x => chart.Left + (float)((x - minX) / (maxX - minX) * chart.Width);
            Func<double, float> sy = y => chart.Bottom - (float)((y - minY) / (maxY - minY) * chart.Height);
            TextRenderer.DrawText(g, YLabels[Metric], Font, new Point(2, 2), TextColor);
            using (var gridPen = new Pen(Color.FromArgb(225, 234, 241)))
            using (var framePen = new Pen(Color.FromArgb(166, 185, 199)))
            {
                for (int i = 0; i <= 4; i++)
                {
                    double valueX = minX + i * (maxX - minX) / 4;
                    double valueY = minY + i * (maxY - minY) / 4;
                    int x = (int)sx(valueX), y = (int)sy(valueY);
                    g.DrawLine(gridPen, chart.Left, y, chart.Right, y);
                    g.DrawLine(gridPen, x, chart.Top, x, chart.Bottom);
                    TextRenderer.DrawText(g, valueY.ToString("0.##"), Font, new Rectangle(0, y - 9, chart.Left - 5, 18),
                        TextColor, TextFormatFlags.Right | TextFormatFlags.VerticalCenter);
                    TextRenderer.DrawText(g, valueX.ToString("0.##"), Font, new Rectangle(x - 25, chart.Bottom + 3, 50, 18),
                        TextColor, TextFormatFlags.HorizontalCenter);
                }
                g.DrawLine(framePen, chart.Left, chart.Top, chart.Left, chart.Bottom);
                g.DrawLine(framePen, chart.Left, chart.Bottom, chart.Right, chart.Bottom);
            }
            g.SmoothingMode = SmoothingMode.AntiAlias;
            Func<Sample, PointF> project = value => new PointF(sx(value.X), sy(value.Y));
            var line = samples.Where(s => !s.EstimatedThrottle).Select(project).ToArray();
            using (var trace = new Pen(Primary, 1.6f))
            using (var solid = new SolidBrush(Primary))
            using (var outline = new Pen(Estimated, 1.6f))
            {
                var state = g.Save();
                g.SetClip(Rectangle.Inflate(chart, 5, 5));
                if (line.Length > 1) g.DrawLines(trace, line);
                foreach (var item in samples)
                {
                    var pos = project(item);
                    if (item.EstimatedThrottle) g.DrawEllipse(outline, pos.X - 3, pos.Y - 3, 6, 6);
                    else g.FillEllipse(solid, pos.X - 3, pos.Y - 3, 6, 6);
                }
                g.Restore(state);
            }
            TextRenderer.DrawText(g, XLabels[Metric], Font, new Rectangle(chart.Left, chart.Bottom + 22, chart.Width, 18),
                TextColor, TextFormatFlags.HorizontalCenter);
            TextRenderer.DrawText(g, throttle ? "● 原始油门点" : "● 工作点", Font, new Point(chart.Left - 2, chart.Bottom + 42), Primary);
            if (throttle) TextRenderer.DrawText(g, "○ 补全油门点", Font, new Point(chart.Left + 104, chart.Bottom + 42), Estimated);
        }

        private static double Scale(double value)
        {
            if (value <= 0) return 1;
            double unit = Math.Pow(10, Math.Floor(Math.Log10(value)));
            return Math.Ceiling(value / unit) * unit;
        }
    }
}
