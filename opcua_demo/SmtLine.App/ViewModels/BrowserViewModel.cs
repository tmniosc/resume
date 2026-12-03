using System.Collections.ObjectModel;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using OpcUa.Client;
using SmtLine.Server;

namespace SmtLine.App.ViewModels;

/// <summary>
/// OPC UA BROWSER tab: a general OPC UA client. It browses whatever server it connects to;
/// nothing here is specific to the SMT line.
/// </summary>
public sealed class BrowserViewModel : ObservableObject
{
    private const int MaxRows = 400;

    private readonly OpcUaClient _client = new();
    private readonly Dictionary<string, WatchRow> _watchById = new();
    private bool _isConnected, _busy, _secure = true;
    private string _endpointUrl = LineLayout.Stations[0].EndpointUrl, _userName = "operator";   // a machine: the gateway only runs in Gateway mode
    private string _securityText = "-", _userText = "-", _writeText = "", _callArgs = "", _argsHint = "", _result = "";
    private NodeItem? _selected;
    private WatchRow? _selectedWatch;

    public BrowserViewModel()
    {
        _client.Log += AddLog;
        _client.DataChanged += OnDataChanged;
        _client.EventReceived += OnEvent;

        ConnectCommand = new RelayCommand(async p => await ConnectAsync((p as PasswordBox)?.Password), () => !IsConnected && !_busy);
        DisconnectCommand = new RelayCommand(Disconnect, () => IsConnected && !_busy);
        ReadCommand = new RelayCommand(ReadSelected, () => IsConnected && Selected is not null);
        WriteCommand = new RelayCommand(WriteSelected, () => IsConnected && Selected?.NodeClass == "Variable");
        CallCommand = new RelayCommand(CallSelected, () => IsConnected && Selected?.NodeClass == "Method");
        MonitorCommand = new RelayCommand(MonitorSelected, () => IsConnected && Selected?.NodeClass == "Variable");
        UnmonitorCommand = new RelayCommand(UnmonitorSelected, () => IsConnected && SelectedWatch is not null);
    }

    public ObservableCollection<NodeItem> Roots { get; } = new();
    public ObservableCollection<AttributeItem> Attributes { get; } = new();
    public ObservableCollection<WatchRow> Watch { get; } = new();
    public ObservableCollection<EventRow> Events { get; } = new();
    public ObservableCollection<LogLine> Log { get; } = new();

    public RelayCommand ConnectCommand { get; }
    public RelayCommand DisconnectCommand { get; }
    public RelayCommand ReadCommand { get; }
    public RelayCommand WriteCommand { get; }
    public RelayCommand CallCommand { get; }
    public RelayCommand MonitorCommand { get; }
    public RelayCommand UnmonitorCommand { get; }

    public bool IsConnected { get => _isConnected; private set => Set(ref _isConnected, value); }
    public string EndpointUrl { get => _endpointUrl; set => Set(ref _endpointUrl, value); }
    /// <summary>The gateway and the eight machine servers; any other URL can be typed in.</summary>
    public IReadOnlyList<string> KnownEndpoints { get; } =
        new[] { LineLayout.GatewayUrl }.Concat(LineLayout.Stations.Select(st => st.EndpointUrl)).ToList();
    public bool Secure { get => _secure; set => Set(ref _secure, value); }
    public string UserName { get => _userName; set => Set(ref _userName, value); }
    public string SecurityText { get => _securityText; private set => Set(ref _securityText, value); }
    public string UserText { get => _userText; private set => Set(ref _userText, value); }
    public string WriteText { get => _writeText; set => Set(ref _writeText, value); }
    public string CallArgs { get => _callArgs; set => Set(ref _callArgs, value); }
    public string ArgsHint { get => _argsHint; private set => Set(ref _argsHint, value); }
    public string Result { get => _result; private set => Set(ref _result, value); }
    public NodeItem? Selected { get => _selected; private set => Set(ref _selected, value); }
    public WatchRow? SelectedWatch { get => _selectedWatch; set => Set(ref _selectedWatch, value); }

    // ---------- Connect ----------

    public async Task ConnectAsync(string? password)
    {
        _busy = true;
        try
        {
            string url = EndpointUrl, user = UserName.Trim();
            bool secure = Secure;
            await Task.Run(() => _client.ConnectAsync(url, secure, user.Length == 0 ? null : user, password));
            IsConnected = true;
            SecurityText = _client.SecurityText;
            UserText = _client.UserText;
            _client.MonitorEvents();
            Roots.Clear();
            foreach (NodeItem n in LoadChildren(null)) Roots.Add(n);
        }
        catch (Exception ex)
        {
            AddLog($"Connect failed: {ex.Message}");
            Result = ex.Message;
        }
        finally { _busy = false; CommandManager.InvalidateRequerySuggested(); }
    }

    public void Disconnect()
    {
        _client.Disconnect();
        IsConnected = false;
        SecurityText = UserText = "-";
        Roots.Clear();
        Attributes.Clear();
        Watch.Clear();
        _watchById.Clear();
        Selected = null;
        CommandManager.InvalidateRequerySuggested();
    }

    public void Shutdown() { if (IsConnected) _client.Disconnect(); }

    // ---------- Tree ----------

    private IReadOnlyList<NodeItem> LoadChildren(NodeItem? parent)
    {
        try
        {
            return _client.Browse(parent?.NodeId)
                .Select(b => new NodeItem(b.NodeId, b.DisplayName, b.NodeClass.ToString(), LoadChildren, OnSelected, b.HasChildren))
                .ToList();
        }
        catch (Exception ex)
        {
            AddLog($"Browse failed: {ex.Message}");
            return Array.Empty<NodeItem>();
        }
    }

    private void OnSelected(NodeItem node)
    {
        Selected = node;
        Result = "";
        CallArgs = "";
        ArgsHint = "";
        ReadSelected();
        if (node.NodeClass == "Method")
        {
            var inputs = _client.GetInputArguments(node.NodeId);
            ArgsHint = inputs.Count == 0 ? "(no arguments)" : string.Join(", ", inputs.Select(i => $"{i.Name} : {i.DataType}"));
        }
        CommandManager.InvalidateRequerySuggested();
    }

    // ---------- Read / Write / Call / Monitor ----------

    private void ReadSelected()
    {
        if (Selected is null) return;
        try
        {
            Attributes.Clear();
            foreach (AttributeItem a in _client.ReadAttributes(Selected.NodeId)) Attributes.Add(a);
            AttributeItem? value = Attributes.FirstOrDefault(a => a.Name == "Value");
            if (value is not null) WriteText = value.Value;
        }
        catch (Exception ex) { Result = ex.Message; }
    }

    private void WriteSelected()
    {
        if (Selected is null) return;
        try
        {
            Result = _client.Write(Selected.NodeId, WriteText).ToString();
            ReadSelected();
        }
        catch (Exception ex) { Result = ex.Message; }
    }

    private void CallSelected()
    {
        if (Selected is null) return;
        try
        {
            string? parent = _client.GetParent(Selected.NodeId);
            Result = parent is null ? "No parent object" : _client.Call(parent, Selected.NodeId, CallArgs);
        }
        catch (Exception ex) { Result = ex.Message; }
    }

    private void MonitorSelected()
    {
        if (Selected is null || _watchById.ContainsKey(Selected.NodeId)) return;
        var row = new WatchRow(Selected.NodeId, Selected.Name);
        _watchById[row.NodeId] = row;
        Watch.Add(row);
        _client.Monitor(Selected.NodeId, Selected.Name);
    }

    private void UnmonitorSelected()
    {
        if (SelectedWatch is null) return;
        _client.Unmonitor(SelectedWatch.NodeId);
        _watchById.Remove(SelectedWatch.NodeId);
        Watch.Remove(SelectedWatch);
    }

    // ---------- Notifications (background threads) ----------

    private void OnDataChanged(string nodeId, string value, string status, DateTime time)
    {
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            if (!_watchById.TryGetValue(nodeId, out WatchRow? row)) return;
            row.Value = value;
            row.Status = status;
            row.Time = time.ToLocalTime().ToString("HH:mm:ss.fff");
        });
    }

    private void OnEvent(DateTime time, ushort severity, string source, string message)
    {
        var row = new EventRow(time.ToLocalTime().ToString("HH:mm:ss"), severity, source, message);
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            Events.Insert(0, row);
            while (Events.Count > MaxRows) Events.RemoveAt(Events.Count - 1);
        });
    }

    private void AddLog(string text)
    {
        var line = new LogLine(DateTime.Now.ToString("HH:mm:ss"), text);
        Application.Current?.Dispatcher.BeginInvoke(() =>
        {
            Log.Insert(0, line);
            while (Log.Count > MaxRows) Log.RemoveAt(Log.Count - 1);
        });
    }
}
