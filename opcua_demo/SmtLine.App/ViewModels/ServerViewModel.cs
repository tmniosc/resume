using System.Collections.ObjectModel;
using System.Windows;
using System.Windows.Threading;
using SmtLine.Gateway;
using SmtLine.Server;

namespace SmtLine.App.ViewModels;

/// <summary>
/// SMT LINE tab: the machines, seen from the shop floor. It runs the simulator, one OPC UA server per
/// machine (ports 4841 - 4848) and the gateway (port 4840, only when the EAP option is Gateway), and reads them straight from
/// memory (not over OPC UA).
/// </summary>
public sealed class ServerViewModel : ObservableObject
{
    private const int MaxLogLines = 400;

    private readonly SmtLineHost _host = new();
    private readonly GatewayHost _gateway = new();
    private readonly DispatcherTimer _refresh = new() { Interval = TimeSpan.FromMilliseconds(300) };
    private readonly Dictionary<string, TagRow> _tagByKey = new();
    private readonly HashSet<int> _starting = new();   // servers being brought back online

    private bool _isRunning, _isBusy, _alarmActive, _isAuto, _gatewayRunning, _gatewayWanted;
    private int _buffer, _sessions;
    private string _status = "STOPPED", _ok = "0", _ng = "0", _takt = "-", _alarmMessage = "";
    private string _bufferText = $"0 / {LineSimulator.BufferCapacity}", _gatewayText = "off", _serversText = "-";
    private string _serversOnline = "-", _gatewayLinks = "-";

    public ServerViewModel()
    {
        Stations = new ObservableCollection<StationViewModel>(
            LineLayout.Stations.Select(s => new StationViewModel(s.Index, s.Name, s.MeasurementLabel, s.Port, SetStationOnline)));
        for (int i = 0; i < LineSimulator.BufferCapacity; i++) BufferSlots.Add(new BufferSlot());

        _host.Log += AddLog;
        _gateway.Log += AddLog;
        _refresh.Tick += (_, _) => RefreshFromServer();

        StartCommand = new RelayCommand(async () => await StartAsync(), () => !IsRunning && !_isBusy);
        StopCommand = new RelayCommand(async () => await StopAsync(), () => IsRunning && !_isBusy);
        LoadBoardCommand = new RelayCommand(() => _host.Sim?.LoadBoard(),
            () => IsRunning && !IsAuto && _buffer < LineSimulator.BufferCapacity);
    }

    public string GatewayUrl => LineLayout.GatewayUrl;

    public ObservableCollection<StationViewModel> Stations { get; }
    public ObservableCollection<TagRow> Tags { get; } = new();
    public ObservableCollection<LogLine> Log { get; } = new();

    /// <summary>The loader buffer in front of the printer, one box per slot (filled from the left).</summary>
    public ObservableCollection<BufferSlot> BufferSlots { get; } = new();

    public RelayCommand StartCommand { get; }
    public RelayCommand StopCommand { get; }
    public RelayCommand LoadBoardCommand { get; }

    public bool IsRunning { get => _isRunning; private set => Set(ref _isRunning, value); }
    public int Sessions { get => _sessions; private set => Set(ref _sessions, value); }
    public string ServersText { get => _serversText; private set => Set(ref _serversText, value); }
    public string ServersOnline { get => _serversOnline; private set => Set(ref _serversOnline, value); }
    public string GatewayLinks { get => _gatewayLinks; private set => Set(ref _gatewayLinks, value); }
    public string LineStatus { get => _status; private set => Set(ref _status, value); }
    public string Ok { get => _ok; private set => Set(ref _ok, value); }
    public string Ng { get => _ng; private set => Set(ref _ng, value); }
    public string Takt { get => _takt; private set => Set(ref _takt, value); }
    public bool AlarmActive { get => _alarmActive; private set => Set(ref _alarmActive, value); }
    public string AlarmMessage { get => _alarmMessage; private set => Set(ref _alarmMessage, value); }
    public string BufferText { get => _bufferText; private set => Set(ref _bufferText, value); }

    /// <summary>Board feed at the head of the line: off = MANUAL (operator loads PCBs), on = AUTO (the program loads one every takt). Simulator only.</summary>
    public bool IsAuto
    {
        get => _isAuto;
        set
        {
            if (!IsRunning || value == _isAuto) return;
            _host.Sim?.SetManual(!value);
            Set(ref _isAuto, value);
        }
    }

    public bool GatewayRunning { get => _gatewayRunning; private set => Set(ref _gatewayRunning, value); }

    /// <summary>
    /// Follows the EAP option (CONNECTIONS, EAP block): Gateway = the line has a gateway, Direct = it has none.
    /// Starts or stops the gateway at once when the machine servers are running.
    /// </summary>
    public void UseGateway(bool on)
    {
        _gatewayWanted = on;
        if (!IsRunning || _isBusy) return;
        if (on && !_gateway.IsRunning) _ = StartGatewayAsync();
        else if (!on && _gateway.IsRunning) { Task.Run(_gateway.Stop); GatewayRunning = false; }
    }
    public string GatewayText { get => _gatewayText; private set => Set(ref _gatewayText, value); }

    public async Task StartAsync()
    {
        if (IsRunning) return;
        _isBusy = true;
        try
        {
            await Task.Run(_host.StartAsync);
            IsRunning = true;
            if (_gatewayWanted) await StartGatewayAsync();
            _refresh.Start();
        }
        catch (Exception ex)
        {
            AddLog($"Server start failed: {ex.Message}");
        }
        finally
        {
            _isBusy = false;
            CommandManager_Invalidate();
        }
    }

    private async Task StartGatewayAsync()
    {
        try
        {
            await Task.Run(_gateway.StartAsync);
            GatewayRunning = true;
        }
        catch (Exception ex)
        {
            AddLog($"Gateway start failed: {ex.Message}");
        }
    }

    /// <summary>Stop Server button: closing nine servers and their sessions takes a moment, so it runs off the UI thread.</summary>
    public async Task StopAsync()
    {
        if (!IsRunning || _isBusy) return;
        _isBusy = true;
        _refresh.Stop();
        CommandManager_Invalidate();
        AddLog("Stopping the gateway and the 8 machine servers...");
        await Task.Run(StopServers);
        ResetAfterStop();
        _isBusy = false;
        CommandManager_Invalidate();
    }

    /// <summary>Synchronous stop for window closing.</summary>
    public void Stop()
    {
        if (!IsRunning) return;
        _refresh.Stop();
        StopServers();
        ResetAfterStop();
    }

    // The gateway first (its links would only see eight machines disappear), then the machines, in parallel.
    private void StopServers()
    {
        var sw = System.Diagnostics.Stopwatch.StartNew();
        _gateway.Stop();
        long gateway = sw.ElapsedMilliseconds;
        _host.Stop();
        AddLog($"Stopped in {sw.ElapsedMilliseconds} ms (gateway {gateway} ms, machine servers {sw.ElapsedMilliseconds - gateway} ms)");
    }

    private void ResetAfterStop()
    {
        GatewayRunning = false;
        IsRunning = false;
        Sessions = 0;
        ServersText = "-";
        ServersOnline = "-";
        GatewayLinks = "-";
        GatewayText = "off";
        LineStatus = "STOPPED";
        Set(ref _isAuto, false, nameof(IsAuto));
        _buffer = 0;
        BufferText = $"0 / {LineSimulator.BufferCapacity}";
        foreach (var slot in BufferSlots) slot.Filled = false;
        AlarmActive = false;
        AlarmMessage = "";
        foreach (var s in Stations) s.Clear();
        CommandManager_Invalidate();
    }

    // The station card's Online box: stop or start that machine's OPC UA server.
    private void SetStationOnline(int index, bool online)
    {
        if (!IsRunning) return;
        if (online)
        {
            _starting.Add(index);
            Task.Run(() => _host.StartStationAsync(index))
                .ContinueWith(_ => Application.Current?.Dispatcher.BeginInvoke(() => _starting.Remove(index)));
        }
        else _host.StopStation(index);
    }

    private void RefreshFromServer()
    {
        if (_host.Sim is not { } sim) return;

        // the line, from the simulator
        LineStatus = sim.LineStatus;
        Takt = sim.Takt.ToString("0.0");
        Ok = sim.Ok.ToString();
        Ng = sim.Ng.ToString();
        AlarmMessage = sim.AlarmText;
        AlarmActive = AlarmMessage.Length > 0;
        Set(ref _isAuto, !sim.IsManual, nameof(IsAuto));
        _buffer = sim.BufferCount;
        BufferText = $"{_buffer} / {LineSimulator.BufferCapacity}";
        for (int i = 0; i < BufferSlots.Count; i++) BufferSlots[i].Filled = i < _buffer;

        // the board in each station, and each machine's server
        IReadOnlyList<SlotInfo> slots = sim.Slots();
        int online = 0;
        for (int i = 0; i < Stations.Count; i++)
        {
            StationViewModel s = Stations[i];
            SlotInfo slot = slots[i];
            s.State = slot.State;
            s.Serial = slot.Serial ?? "-";
            s.Value = slot.Value;
            s.Progress = slot.Progress * 100;
            s.MachineStatus = sim.Get(i).Status;
            s.Sessions = _host.SessionCount(i);
            s.GatewayLinked = _gateway.IsLinked(i);
            if (!_starting.Contains(i)) s.ShowOnline(_host.IsOnline(i));
            if (_host.IsOnline(i)) online++;
        }
        Sessions = _host.TotalSessions + _gateway.SessionCount;
        ServersText = $"{online}/8 machine servers :4841 - :4848";
        ServersOnline = $"{online}/8";
        GatewayLinks = _gateway.IsRunning ? $"{_gateway.MachinesOnline}/8" : "-";
        GatewayText = _gateway.IsRunning ? $"{_gateway.MachinesOnline}/8 machines linked · {_gateway.SessionCount} session(s)" : "off";

        // address spaces of all machine servers
        foreach (TagSnapshot t in _host.GetTags())
        {
            string key = t.Server + "|" + t.NodeId;
            if (!_tagByKey.TryGetValue(key, out TagRow? row))
            {
                row = new TagRow(t.Server, t.NodeId, t.DataType, t.Access);
                _tagByKey[key] = row;
                Tags.Add(row);
            }
            row.Value = t.Value;
            row.Time = t.Timestamp.ToString("HH:mm:ss.fff");
        }
        CommandManager_Invalidate();
    }

    private void AddLog(string text)
    {
        var line = new LogLine(DateTime.Now.ToString("HH:mm:ss"), text);
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            Log.Insert(0, line);
            while (Log.Count > MaxLogLines) Log.RemoveAt(Log.Count - 1);
        });
    }

    private static void CommandManager_Invalidate() => System.Windows.Input.CommandManager.InvalidateRequerySuggested();
}

/// <summary>One box in the loader buffer visual: filled = a PCB waiting in that slot.</summary>
public sealed class BufferSlot : ObservableObject
{
    private bool _filled;
    public bool Filled { get => _filled; set => Set(ref _filled, value); }
}
