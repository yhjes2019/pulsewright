using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;

namespace PulsewrightSetup
{
    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupForm());
        }
    }

    internal sealed class Vault
    {
        public string Path;
        public string Label;
        public bool Usable;
    }

    internal sealed class SetupForm : Form
    {
        // ---- 版式（逻辑像素，96dpi 基准） ----
        private const int W = 720;
        private const int H = 512;
        private const int Pad = 36;
        private const int RowH = 58;
        private const int ListTop = 202;
        private const int ListH = 218;
        private const int BtnY = 448;
        private const int BtnH = 42;

        private const string PluginId = "pulsewright";
        private static readonly string[] Payload = { "main.js", "manifest.json", "styles.css" };

        // ---- 配色 ----
        private static readonly Color Bg = Color.FromArgb(0x0d, 0x11, 0x16);
        private static readonly Color Bg2 = Color.FromArgb(0x14, 0x19, 0x20);
        private static readonly Color Panel = Color.FromArgb(0x12, 0x17, 0x1d);
        private static readonly Color Fg = Color.FromArgb(0xe9, 0xeb, 0xef);
        private static readonly Color Dim = Color.FromArgb(0x98, 0xa1, 0xb0);
        private static readonly Color Faint = Color.FromArgb(0x5c, 0x64, 0x72);
        private static readonly Color Acc = Color.FromArgb(0x6f, 0xd3, 0xbd);
        private static readonly Color Acc2 = Color.FromArgb(0x7f, 0xb6, 0xea);
        private static readonly Color Warn = Color.FromArgb(0xe0, 0xa8, 0x78);
        private static readonly Color Err = Color.FromArgb(0xe8, 0x7b, 0x7b);

        private readonly List<Vault> _vaults = new List<Vault>();
        private readonly List<Rectangle> _rowRects = new List<Rectangle>();

        private int _sel = -1;
        private int _hover = -1;       // 0=关闭 1=主按钮 2=次按钮 3=行
        private int _hoverRow = -1;
        private int _scroll;
        private float _s = 1f;
        private string _status = "";
        private int _statusKind;       // 0 普通 1 成功 2 警告 3 失败
        private string _doneTarget;    // 安装成功后填
        private string _pending;       // 待二次确认的目录
        private string _version;
        private bool _busy;

        private Font _fTitle;
        private Font _fSub;
        private Font _fRowName;
        private Font _fRowPath;
        private Font _fSmall;
        private Font _fBtn;

        public SetupForm()
        {
            _version = ReadEmbeddedVersion();

            Text = "Pulsewright " + _version;
            FormBorderStyle = FormBorderStyle.None;
            StartPosition = FormStartPosition.CenterScreen;
            MaximizeBox = false;
            MinimizeBox = false;
            DoubleBuffered = true;
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint, true);
            BackColor = Bg;
            KeyPreview = true;

            MakeFonts();

            _status = "选中一个库，点「安装到这个库」。";
            LoadVaults();
        }

        private void MakeFonts()
        {
            var yahei = "Microsoft YaHei UI";
            var latin = "Segoe UI";
            try
            {
                _fTitle = new Font(latin, 20f, FontStyle.Bold, GraphicsUnit.Point);
                _fSub = new Font(yahei, 9.5f, FontStyle.Regular, GraphicsUnit.Point);
                _fRowName = new Font(yahei, 10.5f, FontStyle.Regular, GraphicsUnit.Point);
                _fRowPath = new Font(latin, 8.25f, FontStyle.Regular, GraphicsUnit.Point);
                _fSmall = new Font(yahei, 8.75f, FontStyle.Regular, GraphicsUnit.Point);
                _fBtn = new Font(yahei, 9.75f, FontStyle.Regular, GraphicsUnit.Point);
            }
            catch (Exception)
            {
                _fTitle = new Font(FontFamily.GenericSansSerif, 20f, FontStyle.Bold);
                _fSub = new Font(FontFamily.GenericSansSerif, 9.5f);
                _fRowName = new Font(FontFamily.GenericSansSerif, 10.5f);
                _fRowPath = new Font(FontFamily.GenericSansSerif, 8.25f);
                _fSmall = new Font(FontFamily.GenericSansSerif, 8.75f);
                _fBtn = new Font(FontFamily.GenericSansSerif, 9.75f);
            }
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);

            using (var g = Graphics.FromHwnd(Handle))
            {
                _s = g.DpiX / 96f;
            }
            if (_s < 1f) _s = 1f;

            ClientSize = new Size((int)Math.Round(W * _s), (int)Math.Round(H * _s));
            TryDarkTitleBar();
        }

        [DllImport("dwmapi.dll", PreserveSig = true)]
        private static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int value, int size);

        private void TryDarkTitleBar()
        {
            try
            {
                int on = 1;
                DwmSetWindowAttribute(Handle, 20, ref on, sizeof(int));
                DwmSetWindowAttribute(Handle, 19, ref on, sizeof(int));
            }
            catch (Exception)
            {
            }
        }

        // ---------- 绘制 ----------

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.PixelOffsetMode = PixelOffsetMode.HighQuality;
            g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;
            g.InterpolationMode = InterpolationMode.HighQualityBicubic;

            g.Clear(Bg);
            g.ScaleTransform(_s, _s);

            DrawBackdrop(g);
            DrawHeader(g);
            DrawBody(g);
            DrawFooter(g);

            g.ResetTransform();
        }

        private void DrawBackdrop(Graphics g)
        {
            // 顶部一层冷色微光，营造纵深
            using (var path = new GraphicsPath())
            {
                path.AddRectangle(new RectangleF(-60f, -180f, W + 120f, 520f));
                using (var br = new PathGradientBrush(path))
                {
                    br.CenterPoint = new PointF(W * 0.16f, -40f);
                    br.CenterColor = Color.FromArgb(46, 0x7f, 0xb6, 0xea);
                    br.SurroundColors = new[] { Color.FromArgb(0, 0x7f, 0xb6, 0xea) };
                    g.FillRectangle(br, -60f, -180f, W + 120f, 520f);
                }
            }

            using (var path = new GraphicsPath())
            {
                path.AddRectangle(new RectangleF(W * 0.35f, -220f, W, 480f));
                using (var br = new PathGradientBrush(path))
                {
                    br.CenterPoint = new PointF(W * 0.86f, -60f);
                    br.CenterColor = Color.FromArgb(34, 0x6f, 0xd3, 0xbd);
                    br.SurroundColors = new[] { Color.FromArgb(0, 0x6f, 0xd3, 0xbd) };
                    g.FillRectangle(br, W * 0.35f, -220f, W, 480f);
                }
            }

            // 极淡的网格，收在头部区域内
            using (var pen = new Pen(Color.FromArgb(9, 255, 255, 255), 1f))
            {
                for (var x = 0f; x < W; x += 24f)
                {
                    g.DrawLine(pen, x, 0f, x, 152f);
                }
                for (var y = 0f; y < 152f; y += 24f)
                {
                    g.DrawLine(pen, 0f, y, W, y);
                }
            }

            using (var br = new LinearGradientBrush(new RectangleF(0, 0, W, 170f),
                Color.FromArgb(150, Bg), Color.FromArgb(0, Bg), LinearGradientMode.Vertical))
            {
                g.FillRectangle(br, 0f, 0f, W, 170f);
            }
        }

        private void DrawMark(Graphics g, RectangleF box)
        {
            var cx = box.X + box.Width / 2f;
            var cy = box.Y + box.Height / 2f;
            var r = box.Width / 2f;

            using (var br = new LinearGradientBrush(
                new PointF(box.X, box.Y), new PointF(box.Right, box.Bottom), Acc, Acc2))
            {
                using (var glow = new Pen(Color.FromArgb(38, Acc), 6f))
                {
                    g.DrawEllipse(glow, cx - r + 1f, cy - r + 1f, (r - 1f) * 2f, (r - 1f) * 2f);
                }

                // 外环缺口（与原 logo 一致：留右下 100 度口）
                using (var arc = new Pen(Color.FromArgb(110, Acc), 2.6f))
                {
                    arc.StartCap = LineCap.Round;
                    arc.EndCap = LineCap.Round;
                    g.DrawArc(arc, cx - r + 3f, cy - r + 3f, (r - 3f) * 2f, (r - 3f) * 2f, 128f, 292f);
                }

                // 脉冲线
                var pen = new Pen(br, 2.8f);
                pen.StartCap = LineCap.Round;
                pen.EndCap = LineCap.Round;
                pen.LineJoin = LineJoin.Round;

                var w = box.Width;
                var h = box.Height;
                var pts = new[]
                {
                    new PointF(box.X + w * 0.06f, cy),
                    new PointF(box.X + w * 0.30f, cy),
                    new PointF(box.X + w * 0.42f, cy - h * 0.16f),
                    new PointF(box.X + w * 0.55f, cy + h * 0.22f),
                    new PointF(box.X + w * 0.68f, cy - h * 0.26f),
                    new PointF(box.X + w * 0.78f, cy),
                    new PointF(box.X + w * 0.96f, cy),
                };
                g.DrawLines(pen, pts);
                pen.Dispose();
            }
        }

        private void DrawHeader(Graphics g)
        {
            DrawMark(g, new RectangleF(Pad + 2f, 44f, 46f, 46f));

            using (var br = new SolidBrush(Fg))
            {
                g.DrawString("Pulsewright", _fTitle, br, Pad + 62f, 40f);
            }

            // 版本胶囊
            var ver = _version;
            var verSize = g.MeasureString(ver, _fSmall);
            var chip = new RectangleF(Pad + 62f + g.MeasureString("Pulsewright", _fTitle).Width + 8f, 50f,
                verSize.Width + 16f, 20f);
            using (var path = Round(chip, 10f))
            using (var br = new SolidBrush(Color.FromArgb(28, Acc)))
            using (var pen = new Pen(Color.FromArgb(70, Acc), 1f))
            {
                g.FillPath(br, path);
                g.DrawPath(pen, path);
            }
            using (var br = new SolidBrush(Acc))
            {
                g.DrawString(ver, _fSmall, br, chip.X + 8f, chip.Y + 2.5f);
            }

            using (var br = new SolidBrush(Dim))
            {
                g.DrawString("知识脉冲 · Obsidian 插件安装程序", _fSub, br, Pad + 62f, 74f);
                g.DrawString("只读你的库来统计，装插件只复制三个文件，不写注册表。", _fSmall, br, Pad + 62f, 96f);
            }

            // 关闭按钮
            var close = new RectangleF(W - Pad - 22f, 30f, 30f, 30f);
            if (_hover == 0)
            {
                using (var path = Round(close, 8f))
                using (var br = new SolidBrush(Color.FromArgb(28, 255, 255, 255)))
                {
                    g.FillPath(br, path);
                }
            }
            using (var pen = new Pen(_hover == 0 ? Fg : Faint, 1.6f))
            {
                pen.StartCap = LineCap.Round;
                pen.EndCap = LineCap.Round;
                var c = new PointF(close.X + close.Width / 2f, close.Y + close.Height / 2f);
                g.DrawLine(pen, c.X - 5f, c.Y - 5f, c.X + 5f, c.Y + 5f);
                g.DrawLine(pen, c.X + 5f, c.Y - 5f, c.X - 5f, c.Y + 5f);
            }

            using (var pen = new Pen(Color.FromArgb(18, 255, 255, 255), 1f))
            {
                g.DrawLine(pen, 0f, 151f, W, 151f);
            }
        }

        private void DrawBody(Graphics g)
        {
            if (_doneTarget != null)
            {
                DrawSuccess(g);
                return;
            }

            using (var br = new SolidBrush(Faint))
            {
                var label = _vaults.Count == 0 ? "没有读到已登记的库" : "检测到 " + _vaults.Count + " 个库";
                g.DrawString(label, _fSmall, br, Pad, ListTop - 26f);
            }

            var box = new RectangleF(Pad, ListTop, W - Pad * 2f, ListH);
            using (var path = Round(box, 12f))
            using (var br = new SolidBrush(Panel))
            using (var pen = new Pen(Color.FromArgb(24, 255, 255, 255), 1f))
            {
                g.FillPath(br, path);
                g.DrawPath(pen, path);
            }

            if (_vaults.Count == 0)
            {
                using (var br = new SolidBrush(Faint))
                {
                    var s = "点下面的「浏览其他库…」自己选一个放 .md 的文件夹。";
                    var size = g.MeasureString(s, _fSmall);
                    g.DrawString(s, _fSmall, br, box.X + (box.Width - size.Width) / 2f, box.Y + box.Height / 2f - 8f);
                }
                return;
            }

            _rowRects.Clear();

            // 裁剪到列表圆角内
            var prev = g.Clip;
            using (var clipPath = Round(box, 12f))
            {
                g.SetClip(clipPath, CombineMode.Replace);

                var visible = (int)Math.Floor((double)ListH / RowH);
                for (var i = _scroll; i < _vaults.Count && i < _scroll + visible + 1; i++)
                {
                    var y = box.Y + (i - _scroll) * RowH;
                    var row = new RectangleF(box.X, y, box.Width, RowH);
                    _rowRects.Add(new Rectangle((int)row.X, (int)row.Y, (int)row.Width, (int)row.Height));

                    var active = i == _sel;
                    var hovered = i == _hoverRow;

                    if (active || hovered)
                    {
                        using (var br = new SolidBrush(Color.FromArgb(active ? 30 : 14, Acc)))
                        {
                            g.FillRectangle(br, row);
                        }
                    }
                    if (active)
                    {
                        using (var br = new SolidBrush(Acc))
                        {
                            g.FillRectangle(br, row.X, row.Y + 10f, 3f, row.Height - 20f);
                        }
                    }
                    if (i > _scroll)
                    {
                        using (var pen = new Pen(Color.FromArgb(14, 255, 255, 255), 1f))
                        {
                            g.DrawLine(pen, row.X + 16f, row.Y, row.Right - 16f, row.Y);
                        }
                    }

                    var v = _vaults[i];
                    using (var br = new SolidBrush(active ? Fg : Color.FromArgb(0xd4, 0xd8, 0xdf)))
                    {
                        g.DrawString(v.Label, _fRowName, br, row.X + 20f, row.Y + 11f);
                    }

                    var pathColor = v.Usable ? Faint : Err;
                    using (var br = new SolidBrush(pathColor))
                    using (var fmt = new StringFormat(StringFormatFlags.NoWrap))
                    {
                        fmt.Trimming = StringTrimming.EllipsisPath;
                        g.DrawString(v.Path, _fRowPath, br,
                            new RectangleF(row.X + 20f, row.Y + 31f, row.Width - 96f, 18f), fmt);
                    }

                    if (active)
                    {
                        // 右侧对勾
                        using (var pen = new Pen(Acc, 1.9f))
                        {
                            pen.StartCap = LineCap.Round;
                            pen.EndCap = LineCap.Round;
                            var cx = row.Right - 32f;
                            var cy = row.Y + RowH / 2f;
                            g.DrawLines(pen, new[]
                            {
                                new PointF(cx - 4f, cy),
                                new PointF(cx - 1f, cy + 4f),
                                new PointF(cx + 5f, cy - 5f),
                            });
                        }
                    }
                }
            }
            g.Clip = prev;

            if (_vaults.Count > 3)
            {
                // 滚动条
                var track = new RectangleF(box.Right - 6f, box.Y + 6f, 3f, box.Height - 12f);
                var ratio = 3f / _vaults.Count;
                var th = Math.Max(24f, track.Height * ratio);
                var maxScroll = Math.Max(1, _vaults.Count - 3);
                var ty = track.Y + (track.Height - th) * ((float)_scroll / maxScroll);
                using (var br = new SolidBrush(Color.FromArgb(40, 255, 255, 255)))
                {
                    g.FillRectangle(br, track.X, ty, track.Width, th);
                }
            }
        }

        private void DrawSuccess(Graphics g)
        {
            var box = new RectangleF(Pad, ListTop - 26f, W - Pad * 2f, ListH + 26f);
            using (var path = Round(box, 14f))
            using (var br = new SolidBrush(Panel))
            using (var pen = new Pen(Color.FromArgb(60, Acc), 1f))
            {
                g.FillPath(br, path);
                g.DrawPath(pen, path);
            }

            var cx = box.X + 46f;
            var cy = box.Y + 46f;
            using (var br = new SolidBrush(Color.FromArgb(34, Acc)))
            {
                g.FillEllipse(br, cx - 20f, cy - 20f, 40f, 40f);
            }
            using (var pen = new Pen(Acc, 2.4f))
            {
                pen.StartCap = LineCap.Round;
                pen.EndCap = LineCap.Round;
                g.DrawLines(pen, new[]
                {
                    new PointF(cx - 8f, cy + 1f),
                    new PointF(cx - 2f, cy + 7f),
                    new PointF(cx + 9f, cy - 8f),
                });
            }

            using (var br = new SolidBrush(Fg))
            {
                g.DrawString("装好了", _fRowName, br, box.X + 80f, box.Y + 30f);
            }
            using (var br = new SolidBrush(Faint))
            using (var fmt = new StringFormat(StringFormatFlags.NoWrap))
            {
                fmt.Trimming = StringTrimming.EllipsisPath;
                g.DrawString(_doneTarget, _fRowPath, br,
                    new RectangleF(box.X + 80f, box.Y + 54f, box.Width - 110f, 18f), fmt);
            }

            var stepY = box.Y + 92f;
            var steps = new[]
            {
                "打开 Obsidian 的这个库",
                "设置 → 第三方插件，关掉「受限模式」",
                "在已安装列表里启用 Pulsewright（本来开着就 Ctrl + R 重载一次）",
            };
            for (var i = 0; i < steps.Length; i++)
            {
                using (var br = new SolidBrush(Color.FromArgb(28, Acc)))
                {
                    g.FillEllipse(br, box.X + 24f, stepY + i * 30f + 5f, 14f, 14f);
                }
                using (var br = new SolidBrush(Acc))
                using (var fmt = new StringFormat())
                {
                    fmt.Alignment = StringAlignment.Center;
                    fmt.LineAlignment = StringAlignment.Center;
                    g.DrawString((i + 1).ToString(), _fSmall, br,
                        new RectangleF(box.X + 24f, stepY + i * 30f + 5f, 14f, 14f), fmt);
                }
                using (var br = new SolidBrush(Dim))
                {
                    g.DrawString(steps[i], _fSmall, br, box.X + 48f, stepY + i * 30f + 3f);
                }
            }
        }

        private void DrawFooter(Graphics g)
        {
            // 状态行
            var color = _statusKind == 1 ? Acc
                : _statusKind == 2 ? Warn
                : _statusKind == 3 ? Err
                : Faint;

            if (!string.IsNullOrEmpty(_status))
            {
                using (var br = new SolidBrush(color))
                using (var fmt = new StringFormat(StringFormatFlags.NoWrap))
                {
                    fmt.Trimming = StringTrimming.EllipsisPath;
                    g.DrawString(_status, _fSmall, br, new RectangleF(Pad, BtnY - 26f, W - Pad * 2f, 20f), fmt);
                }
            }

            // 主按钮
            var primaryText = _doneTarget != null ? "打开插件目录" : (_pending != null ? "仍然装到这个目录" : "安装到这个库");
            var primaryW = _doneTarget != null ? 132f : 160f;
            var primary = new RectangleF(W - Pad - primaryW, BtnY, primaryW, BtnH);
            DrawButton(g, primary, primaryText, true, _hover == 1, _vaults.Count > 0 || _doneTarget != null);

            // 次按钮
            if (_doneTarget == null)
            {
                var ghostW = _pending != null ? 96f : 138f;
                var ghost = new RectangleF(primary.X - 12f - ghostW, BtnY, ghostW, BtnH);
                DrawButton(g, ghost, _pending != null ? "取消" : "浏览其他库…", false, _hover == 2, true);
            }
            else
            {
                var ghost = new RectangleF(primary.X - 12f - 96f, BtnY, 96f, BtnH);
                DrawButton(g, ghost, "关闭", false, _hover == 2, true);
            }
        }

        private void DrawButton(Graphics g, RectangleF r, string text, bool primary, bool hover, bool enabled)
        {
            var path = Round(r, 10f);
            if (primary)
            {
                if (!enabled)
                {
                    using (var br = new SolidBrush(Color.FromArgb(18, 255, 255, 255)))
                    {
                        g.FillPath(br, path);
                    }
                    using (var br = new SolidBrush(Faint))
                    using (var fmt = Centered())
                    {
                        g.DrawString(text, _fBtn, br, r, fmt);
                    }
                    path.Dispose();
                    return;
                }

                using (var br = new LinearGradientBrush(
                    new PointF(r.X, r.Y), new PointF(r.Right, r.Bottom),
                    hover ? Color.FromArgb(0x86, 0xe6, 0xcf) : Acc,
                    hover ? Color.FromArgb(0x94, 0xc6, 0xf2) : Acc2))
                {
                    g.FillPath(br, path);
                }
                using (var br = new SolidBrush(Color.FromArgb(0x0d, 0x11, 0x16)))
                using (var fmt = Centered())
                {
                    g.DrawString(text, _fBtn, br, r, fmt);
                }
            }
            else
            {
                using (var br = new SolidBrush(Color.FromArgb(hover ? 22 : 10, 255, 255, 255)))
                {
                    g.FillPath(br, path);
                }
                using (var pen = new Pen(Color.FromArgb(hover ? 52 : 28, 255, 255, 255), 1f))
                {
                    g.DrawPath(pen, path);
                }
                using (var br = new SolidBrush(hover ? Fg : Dim))
                using (var fmt = Centered())
                {
                    g.DrawString(text, _fBtn, br, r, fmt);
                }
            }
            path.Dispose();
        }

        private static StringFormat Centered()
        {
            var fmt = new StringFormat();
            fmt.Alignment = StringAlignment.Center;
            fmt.LineAlignment = StringAlignment.Center;
            return fmt;
        }

        private static GraphicsPath Round(RectangleF r, float rad)
        {
            var p = new GraphicsPath();
            var d = rad * 2f;
            p.AddArc(r.X, r.Y, d, d, 180f, 90f);
            p.AddArc(r.Right - d, r.Y, d, d, 270f, 90f);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0f, 90f);
            p.AddArc(r.X, r.Bottom - d, d, d, 90f, 90f);
            p.CloseFigure();
            return p;
        }

        // ---------- 交互 ----------

        private PointF Pt(MouseEventArgs e)
        {
            return new PointF(e.X / _s, e.Y / _s);
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            var p = Pt(e);

            var hover = -1;
            var hoverRow = -1;

            if (new RectangleF(W - Pad - 22f, 30f, 30f, 30f).Contains(p))
            {
                hover = 0;
            }
            else
            {
                var primaryText = _doneTarget != null ? 132f : 160f;
                var primary = new RectangleF(W - Pad - primaryText, BtnY, primaryText, BtnH);
                if (primary.Contains(p))
                {
                    hover = 1;
                }
                else if (_doneTarget != null)
                {
                    if (new RectangleF(primary.X - 12f - 96f, BtnY, 96f, BtnH).Contains(p)) hover = 2;
                }
                else
                {
                    var ghostW = _pending != null ? 96f : 138f;
                    if (new RectangleF(primary.X - 12f - ghostW, BtnY, ghostW, BtnH).Contains(p)) hover = 2;
                }

                if (hover < 0)
                {
                    for (var i = 0; i < _rowRects.Count; i++)
                    {
                        if (_rowRects[i].Contains((int)p.X, (int)p.Y))
                        {
                            hoverRow = _scroll + i;
                            break;
                        }
                    }
                }
            }

            if (hover != _hover || hoverRow != _hoverRow)
            {
                _hover = hover;
                _hoverRow = hoverRow;
                Cursor = (hover >= 0 || hoverRow >= 0) ? Cursors.Hand : Cursors.Default;
                Invalidate();
            }
        }

        protected override void OnMouseLeave(EventArgs e)
        {
            base.OnMouseLeave(e);
            if (_hover != -1 || _hoverRow != -1)
            {
                _hover = -1;
                _hoverRow = -1;
                Cursor = Cursors.Default;
                Invalidate();
            }
        }

        protected override void OnMouseDown(MouseEventArgs e)
        {
            base.OnMouseDown(e);
            var p = Pt(e);

            if (e.Button == MouseButtons.Left && p.Y < 151f && _hover != 0)
            {
                // 点空白处拖动窗口
                ReleaseCapture();
                SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero);
                return;
            }
        }

        [DllImport("user32.dll")]
        private static extern bool ReleaseCapture();

        [DllImport("user32.dll")]
        private static extern IntPtr SendMessage(IntPtr hWnd, int msg, IntPtr wParam, IntPtr lParam);

        protected override void OnMouseUp(MouseEventArgs e)
        {
            base.OnMouseUp(e);
            var p = Pt(e);

            if (new RectangleF(W - Pad - 22f, 30f, 30f, 30f).Contains(p))
            {
                Close();
                return;
            }

            var primaryW = _doneTarget != null ? 132f : 160f;
            var primary = new RectangleF(W - Pad - primaryW, BtnY, primaryW, BtnH);
            if (primary.Contains(p))
            {
                if (_doneTarget != null) OpenFolder(_doneTarget);
                else DoInstall();
                return;
            }

            if (_doneTarget != null)
            {
                if (new RectangleF(primary.X - 12f - 96f, BtnY, 96f, BtnH).Contains(p)) Close();
                return;
            }

            var ghostW = _pending != null ? 96f : 138f;
            var ghost = new RectangleF(primary.X - 12f - ghostW, BtnY, ghostW, BtnH);
            if (ghost.Contains(p))
            {
                if (_pending != null)
                {
                    _pending = null;
                    SetStatus("已取消。", 0);
                }
                else
                {
                    DoBrowse();
                }
                return;
            }

            for (var i = 0; i < _rowRects.Count; i++)
            {
                if (_rowRects[i].Contains((int)p.X, (int)p.Y))
                {
                    _sel = _scroll + i;
                    _pending = null;
                    SetStatus(_vaults[_sel].Usable
                        ? "已选「" + _vaults[_sel].Label + "」，点「安装到这个库」。"
                        : "这个目录现在不存在，选别的或点「浏览其他库…」。", 0);
                    Invalidate();
                    break;
                }
            }
        }

        protected override void OnMouseWheel(MouseEventArgs e)
        {
            base.OnMouseWheel(e);
            if (_vaults.Count <= 3) return;
            _scroll -= Math.Sign(e.Delta);
            _scroll = Math.Max(0, Math.Min(_vaults.Count - 3, _scroll));
            Invalidate();
        }

        protected override bool ProcessCmdKey(ref Message msg, Keys keyData)
        {
            if (keyData == Keys.Escape)
            {
                Close();
                return true;
            }
            if (keyData == Keys.Enter || keyData == (Keys.Control | Keys.Enter))
            {
                if (_doneTarget == null) DoInstall();
                return true;
            }
            if (keyData == Keys.Down && _vaults.Count > 0)
            {
                _sel = Math.Min(_vaults.Count - 1, _sel + 1);
                Invalidate();
                return true;
            }
            if (keyData == Keys.Up && _vaults.Count > 0)
            {
                _sel = Math.Max(0, _sel - 1);
                Invalidate();
                return true;
            }
            return base.ProcessCmdKey(ref msg, keyData);
        }

        private void SetStatus(string text, int kind)
        {
            _status = text;
            _statusKind = kind;
            Invalidate();
        }

        // ---------- 逻辑 ----------

        private void LoadVaults()
        {
            _vaults.Clear();
            foreach (var v in DetectVaults()) _vaults.Add(v);

            if (_vaults.Count > 0)
            {
                _sel = 0;
                SetStatus("共 " + _vaults.Count + " 个库。选中一个，点「安装到这个库」。", 0);
            }
            else
            {
                _sel = -1;
                SetStatus("没读到已登记的库，点「浏览其他库…」自己选文件夹。", 0);
            }
        }

        private static List<Vault> DetectVaults()
        {
            var result = new List<Vault>();
            var file = System.IO.Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                "obsidian", "obsidian.json");
            if (!File.Exists(file)) return result;

            string text;
            try { text = File.ReadAllText(file, Encoding.UTF8); }
            catch (Exception) { return result; }

            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (Match m in Regex.Matches(text, "\"path\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\""))
            {
                var raw = Unescape(m.Groups[1].Value);
                if (string.IsNullOrEmpty(raw) || !seen.Add(raw)) continue;

                var exists = Directory.Exists(raw);
                result.Add(new Vault
                {
                    Path = exists ? raw : raw + "  （目录不存在）",
                    Label = System.IO.Path.GetFileName(raw.TrimEnd('\\', '/')),
                    Usable = exists,
                });
            }

            return result;
        }

        private static string Unescape(string s)
        {
            var sb = new StringBuilder(s.Length);
            for (var i = 0; i < s.Length; i++)
            {
                if (s[i] != '\\' || i + 1 >= s.Length)
                {
                    sb.Append(s[i]);
                    continue;
                }

                var c = s[i + 1];
                if (c == 'u' && i + 5 < s.Length)
                {
                    int code;
                    if (int.TryParse(s.Substring(i + 2, 4),
                        System.Globalization.NumberStyles.HexNumber, null, out code))
                    {
                        sb.Append((char)code);
                        i += 5;
                        continue;
                    }
                }

                i++;
                if (c == 'n') sb.Append('\n');
                else if (c == 't') sb.Append('\t');
                else sb.Append(c);
            }
            return sb.ToString();
        }

        private void DoBrowse()
        {
            using (var dlg = new FolderBrowserDialog())
            {
                dlg.Description = "选一个 Obsidian 库目录（就是放 .md 文件的那一层）";
                dlg.ShowNewFolderButton = true;
                if (dlg.ShowDialog(this) != DialogResult.OK) return;

                var path = dlg.SelectedPath;
                var looksOk = Directory.Exists(System.IO.Path.Combine(path, ".obsidian"));
                if (!looksOk)
                {
                    _pending = path;
                    _vaults.Add(new Vault
                    {
                        Path = path,
                        Label = System.IO.Path.GetFileName(path.TrimEnd('\\', '/')),
                        Usable = true,
                    });
                    _sel = _vaults.Count - 1;
                    SetStatus("这个目录里没有 .obsidian。确认是库的话点「仍然装到这个目录」。", 2);
                    Invalidate();
                    return;
                }

                _pending = null;
                _vaults.Add(new Vault
                {
                    Path = path,
                    Label = System.IO.Path.GetFileName(path.TrimEnd('\\', '/')),
                    Usable = true,
                });
                _sel = _vaults.Count - 1;
                SetStatus("已选「" + _vaults[_sel].Label + "」，点「安装到这个库」。", 0);
                Invalidate();
            }
        }

        private void DoInstall()
        {
            if (_busy) return;
            var v = _sel >= 0 && _sel < _vaults.Count ? _vaults[_sel] : null;
            if (v == null || !v.Usable)
            {
                SetStatus("先选一个存在的库。", 2);
                return;
            }

            var target = System.IO.Path.Combine(v.Path, ".obsidian", "plugins", PluginId);
            _busy = true;
            try
            {
                Directory.CreateDirectory(target);
                foreach (var name in Payload)
                {
                    using (var src = OpenPayload(name))
                    {
                        if (src == null) throw new InvalidOperationException("安装包内部缺少 " + name);
                        using (var dst = File.Create(System.IO.Path.Combine(target, name)))
                        {
                            src.CopyTo(dst);
                        }
                    }
                }
            }
            catch (UnauthorizedAccessException)
            {
                SetStatus("写不进去：" + target + "。关掉 Obsidian 再试一次。", 3);
                _busy = false;
                return;
            }
            catch (Exception ex)
            {
                SetStatus("安装失败：" + ex.Message, 3);
                _busy = false;
                return;
            }

            _busy = false;
            _doneTarget = target;
            _pending = null;
            SetStatus("", 1);
            Invalidate();
        }

        private void OpenFolder(string path)
        {
            try
            {
                System.Diagnostics.Process.Start("explorer.exe", "\"" + path + "\"");
            }
            catch (Exception ex)
            {
                SetStatus("打不开目录：" + ex.Message, 3);
            }
        }

        private static Stream OpenPayload(string name)
        {
            return Assembly.GetExecutingAssembly().GetManifestResourceStream("payload/" + name);
        }

        private static string ReadEmbeddedVersion()
        {
            try
            {
                using (var s = OpenPayload("manifest.json"))
                {
                    if (s == null) return "2.0.0";
                    using (var r = new StreamReader(s, Encoding.UTF8))
                    {
                        var m = Regex.Match(r.ReadToEnd(), "\"version\"\\s*:\\s*\"([^\"]+)\"");
                        if (m.Success) return m.Groups[1].Value;
                    }
                }
            }
            catch (Exception)
            {
            }
            return "2.0.0";
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                foreach (var f in new[] { _fTitle, _fSub, _fRowName, _fRowPath, _fSmall, _fBtn })
                {
                    if (f != null) f.Dispose();
                }
            }
            base.Dispose(disposing);
        }
    }
}
