using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Security.Principal;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class Launcher : Form
{
    readonly string home;
    readonly EventWaitHandle reopen;
    readonly bool noBrowser;
    readonly int port;
    readonly Label title = new Label(), status = new Label();
    readonly Button open, backups, restore, change, exit, confirm, cancel;
    readonly ComboBox snapshots = new ComboBox();
    readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer();
    readonly Stopwatch clock = new Stopwatch();
    readonly ConcurrentQueue<string> messages = new ConcurrentQueue<string>();
    string app, mode, pendingMode, pendingBackup, failure;
    Process worker;
    bool ready, closing, stopping, busy, restored;

    [STAThread]
    static int Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        try
        {
            // Automation uses a disposable profile and never signals a real session.
            bool test = args.Length == 3 && args[0] == "--acceptance";
            int port = test ? int.Parse(args[2]) : 5000;
            string home = test ? Path.GetFullPath(args[1]) :
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PAGMS");
            if (!Path.IsPathRooted(home) || port < 1 || port > 65535) throw new IOException();
            string id = @"Local\PAGMS-" + WindowsIdentity.GetCurrent().User.Value +
                (test ? "-test-" + port : "");
            using (var signal = new EventWaitHandle(false, EventResetMode.AutoReset, id + "-open"))
            using (var mutex = new Mutex(false, id))
            {
                bool owned;
                try { owned = mutex.WaitOne(0); }
                catch (AbandonedMutexException) { owned = true; }
                if (!owned) { signal.Set(); return 0; }
                try { Application.Run(new Launcher(home, port, test, signal)); }
                finally { mutex.ReleaseMutex(); }
            }
            return 0;
        }
        catch (Exception)
        {
            MessageBox.Show("Cannot start the PAGMS launcher. Check your Windows account permissions or use the portable ZIP.",
                "PAGMS", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    Button ActionButton(string text, int x, int y, int width, Action action)
    {
        var button = new Button { Text = text, Left = x, Top = y, Width = width, Height = 36,
            FlatStyle = FlatStyle.Flat, BackColor = Color.White, ForeColor = ForeColor };
        button.FlatAppearance.BorderColor = Color.FromArgb(173, 193, 206);
        button.Click += delegate { action(); };
        Controls.Add(button);
        return button;
    }

    Launcher(string root, int number, bool test, EventWaitHandle signal)
    {
        home = root; port = number; noBrowser = test; reopen = signal;
        Text = "PAGMS " + Build.Version + "  |  Perth Art Gallery";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(244, 248, 251);
        ForeColor = Color.FromArgb(21, 49, 73);
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        ClientSize = new Size(546, 268);
        title.SetBounds(22, 16, 504, 35);
        title.Font = new Font(Font.FontFamily, 16, FontStyle.Bold);
        status.SetBounds(23, 59, 500, 71);
        status.UseMnemonic = false;
        Controls.AddRange(new Control[] {title, status});
        open = ActionButton("Open Dashboard", 24, 137, 165, () => Request("OPEN"));
        open.BackColor = ForeColor; open.ForeColor = Color.White;
        backups = ActionButton("Create backup...", 199, 137, 155, () => Request("BACKUPS"));
        restore = ActionButton("Restore backup", 364, 137, 158, Choose);
        change = ActionButton("", 24, 206, 242, () => Restart(mode == "demo" ? "empty" : "demo", null));
        exit = ActionButton("Exit PAGMS", 364, 206, 158, Close);
        snapshots.SetBounds(24, 140, 498, 28);
        snapshots.DropDownStyle = ComboBoxStyle.DropDownList;
        Controls.Add(snapshots);
        confirm = ActionButton("Confirm restore", 24, 206, 174,
            () => Restart(mode, (string)snapshots.SelectedItem));
        cancel = ActionButton("Cancel", 211, 206, 122, () => { Choices(false); ShowState(); });
        Choices(false);
        EnableActions(false);
        title.Text = "Preparing PAGMS";
        status.Text = "Checking your local copy and preparing the Windows runtime...";
        Shown += async delegate {
            try
            {
                app = await Task.Run(() => Payload.Prepare(home));
                string setting = Path.Combine(home, "workspace.txt");
                mode = File.Exists(setting) && File.ReadAllText(setting) == "empty" ? "empty" : "demo";
                StartWorker(null);
            }
            catch (Exception)
            {
                Error("Cannot unpack or verify PAGMS. Check free space and write access in %LOCALAPPDATA%\\PAGMS, then download a fresh copy if needed.");
            }
        };
        FormClosing += (sender, e) => {
            if (worker == null) return;
            e.Cancel = true;
            closing = true;
            StopWorker();
        };
        timer.Interval = 100;
        timer.Tick += Tick;
        timer.Start();
    }

    string Workspace { get { return mode == "empty" ? "Empty Database" : "Demo Database"; } }
    string Url { get { return "http://127.0.0.1:" + port + "/"; } }

    void EnableActions(bool enabled)
    {
        open.Enabled = backups.Enabled = restore.Enabled = change.Enabled = enabled;
    }

    void Choices(bool visible)
    {
        snapshots.Visible = confirm.Visible = cancel.Visible = visible;
        open.Visible = backups.Visible = restore.Visible = change.Visible = !visible;
    }

    void Log(string detail)
    {
        try
        {
            Payload.Regular(home);
            var file = Path.Combine(home, "launcher.log");
            if (File.Exists(file)) Payload.Regular(file);
            File.AppendAllText(file, DateTime.UtcNow.ToString("s") + "Z " + detail + Environment.NewLine);
        }
        catch (Exception) { }
    }

    void Error(string detail)
    {
        if (failure != detail) Log(detail);
        failure = detail;
        title.Text = "PAGMS needs attention";
        status.Text = detail;
        Choices(false);
        EnableActions(false);
        if (app != null && worker == null && mode != null)
        {
            restore.Enabled = change.Enabled = true;
            open.Enabled = true;
            open.Text = "Retry";
        }
    }

    void ShowState()
    {
        if (!ready) { Error(failure); return; }
        title.Text = Workspace + "  /  Running";
        status.Text = (restored ? "Backup restored. " : "") + Url +
            "\nKeep this window open while you work. Exit PAGMS stops the service. Both databases keep their own records.";
    }

    void Choose()
    {
        try
        {
            string folder = Path.Combine(home, "data", mode, "backups");
            snapshots.Items.Clear();
            if (Directory.Exists(folder))
            {
                Payload.Regular(folder);
                foreach (string item in Directory.GetFiles(folder, "*.sqlite3").OrderByDescending(File.GetLastWriteTimeUtc))
                    if (!item.EndsWith("-unverified.sqlite3")) snapshots.Items.Add(Path.GetFileName(item));
            }
            if (snapshots.Items.Count == 0)
            {
                status.Text = "No snapshots found for " + Workspace + ". Use Create backup first.";
                return;
            }
            snapshots.SelectedIndex = 0;
            Choices(true);
            title.Text = "Restore " + Workspace + "?";
            status.Text = "Save your work first. Confirming stops the server and replaces this database with the selected snapshot. The previous database is backed up automatically.";
        }
        catch (Exception) { status.Text = "Cannot read this backup folder. Check your access permissions."; }
    }

    void Restart(string next, string snapshot)
    {
        Choices(false);
        pendingMode = next;
        pendingBackup = snapshot;
        if (worker == null) Resume();
        else StopWorker();
    }

    void Resume()
    {
        mode = pendingMode; pendingMode = null;
        string snapshot = pendingBackup; pendingBackup = null;
        StartWorker(snapshot);
    }

    void StartWorker(string snapshot)
    {
        failure = null;
        ready = stopping = restored = false;
        busy = snapshot != null;
        EnableActions(false);
        open.Text = "Open Dashboard";
        change.Text = mode == "demo" ? "Switch to Empty Database" : "Switch to Demo Database";
        title.Text = Workspace;
        status.Text = busy ? "Checking and restoring the selected backup..." : "Starting and verifying your local gallery...";
        try
        {
            string data = Path.Combine(home, "data");
            Payload.Folder(data);
            Payload.Folder(Path.Combine(data, mode));
            Payload.Folder(Path.Combine(data, mode, "backups"));
            var info = new ProcessStartInfo(Path.Combine(app, "runtime", "python.exe"),
                "-I -B -u -X utf8 -m scripts.desktop") {
                WorkingDirectory = app, UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true
            };
            info.EnvironmentVariables["PAGMS_STORAGE"] = home;
            info.EnvironmentVariables["PAGMS_WORKSPACE"] = mode;
            info.EnvironmentVariables["PAGMS_PORT"] = port.ToString();
            info.EnvironmentVariables["PAGMS_RESTORE"] = snapshot ?? "";
            info.EnvironmentVariables.Remove("PAGMS_SESSION_SECRET");
            var child = new Process { StartInfo = info };
            child.OutputDataReceived += (s, e) => {
                if (e.Data != null && e.Data.StartsWith("@")) messages.Enqueue(e.Data);
            };
            child.Start();
            worker = child;
            clock.Restart();
            child.BeginOutputReadLine();
            child.BeginErrorReadLine();
        }
        catch (Exception)
        {
            Error("Cannot start the embedded runtime. Check Windows application permissions or try the portable ZIP.");
            if (worker != null) StopWorker();
        }
    }

    void StopWorker()
    {
        if (stopping) return;
        stopping = true;
        EnableActions(false);
        status.Text = "Waiting for the local service to stop safely...";
        try { worker.StandardInput.Close(); } catch (Exception) { }
    }

    void Request(string action)
    {
        if (worker == null) { StartWorker(null); return; }
        if (!ready || stopping) return;
        try { worker.StandardInput.WriteLine(action); }
        catch (Exception) { Error("Lost contact with the service. Exit and reopen PAGMS."); }
    }

    void Browse(string page)
    {
        if (closing || stopping || worker.HasExited) return;
        Log("Verified " + mode + " " + Url + page);
        if (noBrowser) return;
        try { Process.Start(new ProcessStartInfo(Url + page) { UseShellExecute = true }); }
        catch (Exception) { status.Text = "Open " + Url + page + " in your browser. Use Exit PAGMS here to stop."; }
    }

    void HandleMessage(string line)
    {
        if (closing || stopping) return;
        switch (line)
        {
            case "@RESTORED": restored = true; busy = false; clock.Restart(); break;
            case "@READY":
                ready = true;
                EnableActions(true);
                ShowState();
                try
                {
                    string path = Path.Combine(home, "workspace.txt");
                    if (File.Exists(path)) Payload.Regular(path);
                    File.WriteAllText(path, mode);
                }
                catch (Exception) { status.Text += " Could not save workspace preference."; }
                Browse("");
                break;
            case "@OPEN": Browse(""); break;
            case "@BACKUPS": Browse("status"); break;
            case "@PORT": Error("Port " + port + " is in use. Close the other service and choose Retry, or run the portable ZIP on another port."); break;
            case "@LOCKED": Error("This database is in use. Stop the other PAGMS session and choose Retry."); break;
            case "@DATABASE": Error("Cannot verify or write " + Workspace + ". Check folder permissions or choose Restore backup."); break;
            case "@RESTORE_ERROR": Error("Restore failed. Check the snapshot and close database tools. Choose Retry to reopen the working database."); break;
        }
    }

    void Tick(object sender, EventArgs args)
    {
        if (reopen.WaitOne(0) && !closing)
        {
            WindowState = FormWindowState.Normal;
            Activate();
            if (ready && !snapshots.Visible) Request("OPEN");
        }
        if (worker == null) return;
        bool ended = worker.HasExited;
        if (ended) worker.WaitForExit(); // drain async output before replacing the child
        string line;
        while (messages.TryDequeue(out line)) HandleMessage(line);
        if (ended)
        {
            worker.Dispose();
            worker = null; ready = false;
            if (closing) { timer.Stop(); Close(); return; }
            if (pendingMode != null) { Resume(); return; }
            Error(failure ?? "The embedded service stopped unexpectedly. Retry or check Windows application permissions.");
        }
        else if (!ready && !stopping && clock.Elapsed.TotalSeconds > 30)
        {
            if (busy) status.Text = "Restore is still running. Please wait while PAGMS protects your data.";
            else
            {
                failure = "Startup timed out. Check disk access and Windows permissions before retrying.";
                StopWorker();
                status.Text = failure + " Waiting for shutdown.";
            }
        }
    }
}
