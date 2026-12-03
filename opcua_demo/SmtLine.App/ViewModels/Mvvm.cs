using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Runtime.CompilerServices;
using System.Windows.Input;

namespace SmtLine.App.ViewModels;

public abstract class ObservableObject : INotifyPropertyChanged
{
    public event PropertyChangedEventHandler? PropertyChanged;

    protected bool Set<T>(ref T field, T value, [CallerMemberName] string? name = null)
    {
        if (EqualityComparer<T>.Default.Equals(field, value)) return false;
        field = value;
        PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
        return true;
    }

    protected void Raise([CallerMemberName] string? name = null) =>
        PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
}

public sealed class RelayCommand : ICommand
{
    private readonly Action<object?> _execute;
    private readonly Func<bool>? _canExecute;

    public RelayCommand(Action<object?> execute, Func<bool>? canExecute = null)
    {
        _execute = execute;
        _canExecute = canExecute;
    }

    public RelayCommand(Action execute, Func<bool>? canExecute = null) : this(_ => execute(), canExecute) { }

    public event EventHandler? CanExecuteChanged
    {
        add => CommandManager.RequerySuggested += value;
        remove => CommandManager.RequerySuggested -= value;
    }

    public bool CanExecute(object? parameter) => _canExecute?.Invoke() ?? true;
    public void Execute(object? parameter) => _execute(parameter);
}

/// <summary>One station card: the board inside the machine now, and the machine's OPC UA server.</summary>
public sealed class StationViewModel : ObservableObject
{
    private string _serial = "-", _value = "-", _state = "EMPTY", _status = "-";
    private double _progress;
    private bool _online, _gatewayLinked;
    private int _sessions;

    public StationViewModel(int index, string name, string measurementName, int port, Action<int, bool> setOnline)
    {
        Index = index;
        Name = name;
        MeasurementName = measurementName;
        Port = $":{port}";
        Url = $"opc.tcp://localhost:{port}/{name}";
        _setOnline = setOnline;
    }

    private readonly Action<int, bool> _setOnline;

    public int Index { get; }
    public string Name { get; }
    public string MeasurementName { get; }
    public string Port { get; }
    public string Url { get; }
    /// <summary>The board in the station now ("-" when empty) and its value once the station finished it.</summary>
    public string Serial { get => _serial; set => Set(ref _serial, value); }
    public string Value { get => _value; set => Set(ref _value, value); }
    /// <summary>EMPTY / PROCESSING / PASS / FAIL.</summary>
    public string State { get => _state; set => Set(ref _state, value); }
    public double Progress { get => _progress; set => Set(ref _progress, value); }
    /// <summary>The machine's own state: STOPPED / RUNNING / ALARM.</summary>
    public string MachineStatus { get => _status; set => Set(ref _status, value); }
    public int Sessions { get => _sessions; set => Set(ref _sessions, value); }
    /// <summary>The gateway (when it runs) reaches this machine.</summary>
    public bool GatewayLinked { get => _gatewayLinked; set => Set(ref _gatewayLinked, value); }

    /// <summary>The machine's OPC UA server is up. Unticking it is like pulling the network cable.</summary>
    public bool Online
    {
        get => _online;
        set { if (Set(ref _online, value)) _setOnline(Index, value); }
    }

    /// <summary>Sets the lamp without starting or stopping the server.</summary>
    public void ShowOnline(bool online) { if (_online != online) { _online = online; Raise(nameof(Online)); } }

    public void Clear()
    {
        Serial = "-";
        Value = "-";
        State = "EMPTY";
        Progress = 0;
        MachineStatus = "-";
        Sessions = 0;
        GatewayLinked = false;
        ShowOnline(false);
    }
}

/// <summary>One machine as the EAP sees it over OPC UA.</summary>
public sealed class MachineRow : ObservableObject
{
    private bool _online, _alarmActive, _directLink;
    private string _status = "-", _recipe = "-", _alarmMessage = "";

    public MachineRow(string name) => Name = name;

    /// <summary>The EAP reaches this machine over its own session (Direct mode), for the diagram.</summary>
    public bool DirectLink { get => _directLink; set => Set(ref _directLink, value); }

    public string Name { get; }
    public bool Online { get => _online; set => Set(ref _online, value); }
    public string Status { get => _status; set => Set(ref _status, value); }
    public string Recipe { get => _recipe; set => Set(ref _recipe, value); }
    public bool AlarmActive { get => _alarmActive; set => Set(ref _alarmActive, value); }
    public string AlarmMessage { get => _alarmMessage; set => Set(ref _alarmMessage, value); }
}

/// <summary>One variable in a server's address space table.</summary>
public sealed class TagRow : ObservableObject
{
    private string _value = "", _time = "";

    public TagRow(string server, string nodeId, string dataType, string access)
    {
        Server = server;
        NodeId = nodeId;
        DataType = dataType;
        Access = access;
    }

    public string Server { get; }
    public string NodeId { get; }
    public string DataType { get; }
    public string Access { get; }
    public string Value { get => _value; set => Set(ref _value, value); }
    public string Time { get => _time; set => Set(ref _time, value); }
}

/// <summary>One CFX message as the MES received it.</summary>
public sealed record MessageRow(string Time, string Serial, string Station, string Result, string Measurement, string Value);

public sealed record LogLine(string Time, string Text);

/// <summary>A node in the OPC UA BROWSER tab's address space tree; children load when it is first expanded.</summary>
public sealed class NodeItem : ObservableObject
{
    private static readonly NodeItem Placeholder = new("", "...", "", null, null);
    private readonly Func<NodeItem, IReadOnlyList<NodeItem>>? _loadChildren;
    private readonly Action<NodeItem>? _onSelected;
    private bool _isExpanded, _isSelected, _loaded;

    public NodeItem(string nodeId, string name, string nodeClass,
                    Func<NodeItem, IReadOnlyList<NodeItem>>? loadChildren, Action<NodeItem>? onSelected, bool hasChildren = false)
    {
        NodeId = nodeId;
        Name = name;
        NodeClass = nodeClass;
        _loadChildren = loadChildren;
        _onSelected = onSelected;
        if (hasChildren) Children.Add(Placeholder);
    }

    public string NodeId { get; }
    public string Name { get; }
    public string NodeClass { get; }
    public string Kind => NodeClass switch { "Object" => "O", "Variable" => "V", "Method" => "M", _ => "" };
    public ObservableCollection<NodeItem> Children { get; } = new();

    public bool IsExpanded
    {
        get => _isExpanded;
        set
        {
            if (!Set(ref _isExpanded, value) || !value || _loaded || _loadChildren is null) return;
            _loaded = true;
            Children.Clear();
            foreach (NodeItem child in _loadChildren(this)) Children.Add(child);
        }
    }

    public bool IsSelected
    {
        get => _isSelected;
        set { if (Set(ref _isSelected, value) && value) _onSelected?.Invoke(this); }
    }
}

/// <summary>A monitored item row on the OPC UA BROWSER tab.</summary>
public sealed class WatchRow : ObservableObject
{
    private string _value = "", _status = "", _time = "";
    public WatchRow(string nodeId, string name) { NodeId = nodeId; Name = name; }
    public string NodeId { get; }
    public string Name { get; }
    public string Value { get => _value; set => Set(ref _value, value); }
    public string Status { get => _status; set => Set(ref _status, value); }
    public string Time { get => _time; set => Set(ref _time, value); }
}

public sealed record EventRow(string Time, ushort Severity, string Source, string Message)
{
    public string Level => Severity >= 700 ? "HIGH" : Severity >= 400 ? "MEDIUM" : "LOW";
}
