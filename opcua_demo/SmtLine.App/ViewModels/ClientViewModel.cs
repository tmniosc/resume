using System.Collections.ObjectModel;
using System.Globalization;
using System.Windows;
using System.Windows.Input;
using System.Windows.Threading;
using Mes.Client;

namespace SmtLine.App.ViewModels;

/// <summary>
/// Shared by the EAP tab and the MES tab, which show the two halves of <see cref="MesClient"/>:
/// the EAP holds the OPC UA links to the machines, directly (8 sessions) or through the gateway
/// (1 session): commands, machine states, events, collected results. The line status is worked out
/// here from the eight machines. The MES receives the CFX messages, stores them in SQL and applies its rules.
/// </summary>
public sealed class ClientViewModel : ObservableObject
{
    private const int MaxRows = 400;

    private readonly MesClient _client = new();
    private readonly DispatcherTimer _reportTimer = new() { Interval = TimeSpan.FromSeconds(2) };

    private bool _isConnected, _isBusy, _alarmActive;
    private int _modeIndex;
    private string _onlineText = "-";
    private string _status = "-", _ok = "-", _ng = "-", _taktActual = "-", _taktInput = "1.0", _alarmMessage = "";
    private string _recipeActual = "-", _selectedRecipe = "MODEL_A", _securityText = "-", _userText = "-";
    private string _reportSummary = "-", _yield = "-", _traceSerial = "-";

    public ClientViewModel()
    {
        _client.Log += AddLog;
        _client.EventReceived += OnEvent;
        _client.MessageCollected += OnCollected;
        LoadRecipeCommand = new RelayCommand(() => Task.Run(() => _client.LoadRecipe(SelectedRecipe)), () => IsConnected);
        _client.MessageProcessed += OnMessage;
        _client.TagChanged += OnTagChanged;
        _client.LinkChanged += OnLinkChanged;
        Machines = new ObservableCollection<MachineRow>(MesClient.Machines.Select(m => new MachineRow(m.Name)));
        _reportTimer.Tick += (_, _) => RefreshReport();

        ConnectCommand = new RelayCommand(async () => await ConnectAsync(), () => !IsConnected && !_isBusy);
        DisconnectCommand = new RelayCommand(async () => await DisconnectAsync(), () => IsConnected && !_isBusy);
        StartLineCommand = new RelayCommand(() => Run(() => _client.StartLine()), () => IsConnected);
        StopLineCommand = new RelayCommand(() => Run(() => _client.StopLine()), () => IsConnected);
        ResetAlarmCommand = new RelayCommand(() => Run(() => _client.ResetAlarm()), () => IsConnected);
        WriteTaktCommand = new RelayCommand(WriteTakt, () => IsConnected);
        RefreshReportCommand = new RelayCommand(RefreshReport, () => IsConnected);
        ClearMessagesCommand = new RelayCommand(() => Messages.Clear());
    }

    public ObservableCollection<MachineRow> Machines { get; }

    public IReadOnlyList<string> Modes { get; } = new[] { "Direct · 8 machine servers", "Gateway · 1 server :4840" };
    public int ModeIndex { get => _modeIndex; set { if (Set(ref _modeIndex, value)) { Raise(nameof(ModeText)); RaiseTopology(); RecomputeLine(); } } }

    // For the diagram on CONNECTIONS: which path is chosen, and whether it is up.
    private bool _gatewayLinkUp;
    public bool IsDirectMode => ModeIndex == 0;
    public bool IsGatewayMode => ModeIndex == 1;
    public bool DirectConnected => IsConnected && IsDirectMode;
    public bool ViaGateway => IsConnected && IsGatewayMode && _gatewayLinkUp;
    private void RaiseTopology()
    {
        Raise(nameof(IsDirectMode)); Raise(nameof(IsGatewayMode));
        Raise(nameof(DirectConnected)); Raise(nameof(ViaGateway));
    }
    /// <summary>How the EAP is linked now, for the status strips.</summary>
    public string ModeText => !IsConnected ? "not connected" : ModeIndex == 0 ? "Direct · 8 links" : "Gateway · 1 link";
    public string OnlineText { get => _onlineText; private set => Set(ref _onlineText, value); }

    public ObservableCollection<MessageRow> Messages { get; } = new();     // MES inbox
    public ObservableCollection<MessageRow> Collected { get; } = new();    // EAP: results read from the line
    public ObservableCollection<EventRow> Events { get; } = new();         // EAP: OPC UA events
    public ObservableCollection<LogLine> EapLog { get; } = new();
    public ObservableCollection<LogLine> MesLog { get; } = new();
    public ObservableCollection<StationStat> StationStats { get; } = new();
    public ObservableCollection<DefectStat> Defects { get; } = new();
    public ObservableCollection<TraceStep> Trace { get; } = new();

    public RelayCommand ConnectCommand { get; }
    public RelayCommand DisconnectCommand { get; }
    public RelayCommand StartLineCommand { get; }
    public RelayCommand StopLineCommand { get; }
    public RelayCommand ResetAlarmCommand { get; }
    public RelayCommand WriteTaktCommand { get; }
    public RelayCommand RefreshReportCommand { get; }
    public RelayCommand ClearMessagesCommand { get; }

    public bool IsConnected { get => _isConnected; private set { if (Set(ref _isConnected, value)) { Raise(nameof(CanChangeMode)); Raise(nameof(ModeText)); RaiseTopology(); } } }
    public bool CanChangeMode => !IsConnected;
    public string LineStatus { get => _status; private set => Set(ref _status, value); }
    public string Ok { get => _ok; private set => Set(ref _ok, value); }
    public string Ng { get => _ng; private set => Set(ref _ng, value); }
    public string TaktActual { get => _taktActual; private set => Set(ref _taktActual, value); }
    public string RecipeActual { get => _recipeActual; private set => Set(ref _recipeActual, value); }
    public IReadOnlyList<string> Recipes { get; } = SmtLine.Server.LineLayout.Recipes.Keys.ToList();
    public string SelectedRecipe { get => _selectedRecipe; set => Set(ref _selectedRecipe, value); }
    public string SecurityText { get => _securityText; private set => Set(ref _securityText, value); }
    public string UserText { get => _userText; private set => Set(ref _userText, value); }
    public RelayCommand LoadRecipeCommand { get; }
    public string TaktInput { get => _taktInput; set => Set(ref _taktInput, value); }
    public bool AlarmActive { get => _alarmActive; private set => Set(ref _alarmActive, value); }
    public string AlarmMessage { get => _alarmMessage; private set => Set(ref _alarmMessage, value); }
    public string ReportSummary { get => _reportSummary; private set => Set(ref _reportSummary, value); }
    public string Yield { get => _yield; private set => Set(ref _yield, value); }
    public string TraceSerial { get => _traceSerial; private set => Set(ref _traceSerial, value); }

    public bool AutoResetAlarm
    {
        get => _client.AutoResetAlarm;
        set { _client.AutoResetAlarm = value; Raise(); }
    }

    public bool InterlockEnabled
    {
        get => _client.InterlockEnabled;
        set { _client.InterlockEnabled = value; Raise(); }
    }

    public async Task ConnectAsync()
    {
        if (IsConnected) return;
        _isBusy = true;
        Messages.Clear();
        Collected.Clear();
        Events.Clear();
        try
        {
            LinkMode mode = ModeIndex == 0 ? LinkMode.Direct : LinkMode.Gateway;
            await Task.Run(() => _client.ConnectAsync(mode));
            SecurityText = _client.SecurityText;
            UserText = _client.UserText;
            IsConnected = true;
            _reportTimer.Start();
            RefreshReport();
        }
        catch (Exception ex)
        {
            AddLog($"Connect failed: {ex.Message}");
        }
        finally
        {
            _isBusy = false;
            CommandManager.InvalidateRequerySuggested();
        }
    }

    public async Task DisconnectAsync()
    {
        if (!IsConnected) return;
        _isBusy = true;
        _reportTimer.Stop();
        RefreshReport();
        await Task.Run(_client.Disconnect);
        _gatewayLinkUp = false;
        IsConnected = false;
        foreach (MachineRow m in Machines) { m.Online = false; m.Status = "-"; m.Recipe = "-"; m.AlarmActive = false; }
        RecomputeLine();
        LineStatus = "-";
        _isBusy = false;
        CommandManager.InvalidateRequerySuggested();
    }

    /// <summary>Synchronous shutdown for window closing.</summary>
    public void Shutdown()
    {
        _reportTimer.Stop();
        if (IsConnected) _client.Disconnect();
    }

    private void WriteTakt()
    {
        if (!double.TryParse(TaktInput, NumberStyles.Float, CultureInfo.InvariantCulture, out double seconds))
        {
            AddLog($"TaktTime '{TaktInput}' is not a number");
            return;
        }
        Run(() => _client.WriteTakt(seconds));
    }

    // OPC UA calls block until the server answers: keep them off the UI thread.
    private static void Run(Action call) => Task.Run(call);

    private void OnMessage(CfxMessage msg) => AddRow(Messages, msg);
    private void OnCollected(CfxMessage msg) => AddRow(Collected, msg);

    private static void AddRow(ObservableCollection<MessageRow> target, CfxMessage msg)
    {
        var row = new MessageRow(msg.TimeStamp.ToLocalTime().ToString("HH:mm:ss"), msg.Serial, msg.Station, msg.Result, msg.Measurement, msg.Value);
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            target.Insert(0, row);
            while (target.Count > MaxRows) target.RemoveAt(target.Count - 1);
        });
    }

    private void OnEvent(DateTime time, ushort severity, string message)
    {
        var row = new EventRow(time.ToLocalTime().ToString("HH:mm:ss"), severity, "", message);
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            Events.Insert(0, row);
            while (Events.Count > MaxRows) Events.RemoveAt(Events.Count - 1);
        });
    }

    private void OnTagChanged(string machine, string tag, object? value)
    {
        string text = value is double d ? d.ToString("0.0#", CultureInfo.InvariantCulture) : value?.ToString() ?? "-";
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            MachineRow? m = Machines.FirstOrDefault(r => r.Name == machine);
            if (m is null) return;
            switch (tag)
            {
                case "Status": if (value is not null) m.Status = text; break;   // Bad (stale) values are skipped
                case "Recipe": m.Recipe = text; break;
                case "Alarm.Active": m.AlarmActive = value is true; break;
                case "Alarm.Message": m.AlarmMessage = text; break;
                case "Online": if (value is true) m.Online = true; else MarkOffline(m); break;   // Gateway mode: the gateway's link
                case "TaktTime": TaktActual = text; break;
                case "Counter.OK": Ok = text; break;
                case "Counter.NG": Ng = text; break;
            }
            RecomputeLine();
        });
    }

    // Direct mode: a link is a machine; Gateway mode: one link, the machines' Online tags say the rest.
    private void OnLinkChanged(string link, bool up)
    {
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            if (link == "Gateway") { _gatewayLinkUp = up; Raise(nameof(ViaGateway)); if (!up) foreach (MachineRow m in Machines) MarkOffline(m); }
            else if (Machines.FirstOrDefault(r => r.Name == link) is { } m) { if (up) m.Online = true; else MarkOffline(m); }
            SecurityText = _client.SecurityText;
            UserText = _client.UserText;
            RecomputeLine();
        });
    }

    // Unreachable: its last values are no longer true, so do not show them.
    private static void MarkOffline(MachineRow m)
    {
        m.Online = false;
        m.Status = "OFFLINE";
        m.AlarmActive = false;
    }

    // The line has no tag of its own: the EAP works it out from the eight machines.
    private void RecomputeLine()
    {
        var online = Machines.Where(m => m.Online).ToList();
        OnlineText = $"{online.Count}/{Machines.Count}";
        MachineRow? alarm = online.FirstOrDefault(m => m.AlarmActive);
        AlarmActive = alarm is not null;
        AlarmMessage = alarm?.AlarmMessage ?? "";
        LineStatus = online.Count == 0 ? (IsConnected ? "OFFLINE" : "-")
            : alarm is not null ? "ALARM"
            : online.Count == Machines.Count && online.All(m => m.Status == "RUNNING") ? "RUNNING"
            : online.Any(m => m.Status == "RUNNING") ? "PARTIAL"
            : "STOPPED";
        var recipes = online.Select(m => m.Recipe).Distinct().ToList();
        RecipeActual = recipes.Count == 0 ? "-" : recipes.Count == 1 ? recipes[0] : "MIXED";
        foreach (MachineRow m in Machines) m.DirectLink = DirectConnected && m.Online;
    }

    private void RefreshReport()
    {
        MesReport? report = _client.GetReport();
        if (report is null) return;

        Yield = report.Total == 0 ? "-" : $"{report.Yield:F1}%";
        ReportSummary = $"{report.Total} boards   PASS {report.Pass}   FAIL {report.Fail}";
        TraceSerial = report.TraceSerial ?? "-";
        Replace(StationStats, report.Stations);
        Replace(Defects, report.Defects);
        Replace(Trace, report.Trace);
    }

    private static void Replace<T>(ObservableCollection<T> target, IReadOnlyList<T> items)
    {
        target.Clear();
        foreach (T item in items) target.Add(item);
    }

    // MES lines (rules, interlock, database) go to the MES log; the rest (session, reads, commands) to the EAP log.
    private void AddLog(string text)
    {
        var line = new LogLine(DateTime.Now.ToString("HH:mm:ss"), text);
        var target = text.StartsWith("MES") ? MesLog : EapLog;
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            target.Insert(0, line);
            while (target.Count > MaxRows) target.RemoveAt(target.Count - 1);
        });
    }
}
