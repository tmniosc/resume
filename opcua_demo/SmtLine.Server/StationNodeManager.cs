using Opc.Ua;
using Opc.Ua.Server;

namespace SmtLine.Server;

/// <summary>
/// Address space of one machine's OPC UA server, for example opc.tcp://localhost:4844/Reflow:
///
/// Objects
///  └ Reflow                         (one object: the machine)
///     ├ Status          String      STOPPED / RUNNING / ALARM
///     ├ Recipe          String      MODEL_A / MODEL_B / MODEL_C
///     ├ SerialNumber    String      last board finished
///     ├ Result          String      PASS / FAIL
///     ├ PeakTemp        Double      the measurement of this machine
///     ├ Seq             Int32       +1 after each board: the trigger
///     ├ Alarm / Active, Message
///     ├ TaktTime        Double      Printer only: AUTO feed interval (read + write, operator)
///     ├ Counter / OK, NG            FCT only: final results
///     ├ Start(), Stop(), ResetAlarm()
///     └ LoadRecipe(String Name) -> Boolean Loaded, String Previous
///
/// Anonymous sessions may browse, read and subscribe; writes and calls need the operator user.
/// The machine's events (start, stop, alarm, recipe) go out through the standard Server object.
/// </summary>
public sealed class StationNodeManager : CustomNodeManager2
{
    private readonly StationInfo _s;
    private readonly LineSimulator _sim;
    private readonly Action<string> _log;
    private readonly List<BaseDataVariableState> _all = new();

    private BaseObjectState _obj = null!;
    private BaseDataVariableState _status = null!, _recipe = null!, _serial = null!, _result = null!, _value = null!, _seq = null!;
    private BaseDataVariableState _alarmActive = null!, _alarmMessage = null!;
    private BaseDataVariableState? _takt, _ok, _ng;

    public StationNodeManager(IServerInternal server, ApplicationConfiguration configuration, StationInfo station, LineSimulator sim, Action<string> log)
        : base(server, configuration, LineLayout.NamespaceUri)
    {
        _s = station;
        _sim = sim;
        _log = log;
        SystemContext.NodeIdFactory = this;
    }

    public StationInfo Station => _s;

    // Node ids are assigned explicitly (string ids like "Reflow.PeakTemp").
    public override NodeId New(ISystemContext context, NodeState node) => node.NodeId;

    public override void CreateAddressSpace(IDictionary<NodeId, IList<IReference>> externalReferences)
    {
        lock (Lock)
        {
            if (!externalReferences.TryGetValue(ObjectIds.ObjectsFolder, out var references))
            {
                externalReferences[ObjectIds.ObjectsFolder] = references = new List<IReference>();
            }

            string n = _s.Name;
            _obj = new BaseObjectState(null)
            {
                SymbolicName = n,
                NodeId = new NodeId(n, NamespaceIndex),
                BrowseName = new QualifiedName(n, NamespaceIndex),
                DisplayName = new LocalizedText("en", n),
                TypeDefinitionId = ObjectTypeIds.BaseObjectType,
                EventNotifier = EventNotifiers.None
            };
            _obj.AddReference(ReferenceTypeIds.Organizes, true, ObjectIds.ObjectsFolder);
            references.Add(new NodeStateReference(ReferenceTypeIds.Organizes, false, _obj.NodeId));

            _status = Var(_obj, $"{n}.Status", "Status", DataTypeIds.String, "STOPPED");
            _recipe = Var(_obj, $"{n}.Recipe", "Recipe", DataTypeIds.String, "MODEL_A");
            if (_s.Index == 0)
            {
                _takt = Var(_obj, $"{n}.TaktTime", "TaktTime", DataTypeIds.Double, 2.0, AccessLevels.CurrentReadOrWrite);
                _takt.OnSimpleWriteValue = OnWriteTakt;
            }
            _serial = Var(_obj, $"{n}.SerialNumber", "SerialNumber", DataTypeIds.String, "");
            _result = Var(_obj, $"{n}.Result", "Result", DataTypeIds.String, "");
            _value = Var(_obj, $"{n}.{_s.Measurement}", _s.Measurement, _s.DataType, _s.Initial);
            _seq = Var(_obj, $"{n}.Seq", "Seq", DataTypeIds.Int32, 0);

            var alarm = Folder(_obj, $"{n}.Alarm", "Alarm");
            _alarmActive = Var(alarm, $"{n}.Alarm.Active", "Active", DataTypeIds.Boolean, false);
            _alarmMessage = Var(alarm, $"{n}.Alarm.Message", "Message", DataTypeIds.String, "");

            if (_s.Index == LineLayout.Stations.Length - 1)
            {
                var counter = Folder(_obj, $"{n}.Counter", "Counter");
                _ok = Var(counter, $"{n}.Counter.OK", "OK", DataTypeIds.Int32, 0);
                _ng = Var(counter, $"{n}.Counter.NG", "NG", DataTypeIds.Int32, 0);
            }

            Method(_obj, $"{n}.Start", "Start").OnCallMethod = (c, m, i, o) => Command(c, "Start", () => _sim.Start(_s.Index, Who(c)));
            Method(_obj, $"{n}.Stop", "Stop").OnCallMethod = (c, m, i, o) => Command(c, "Stop", () => _sim.Stop(_s.Index, Who(c)));
            Method(_obj, $"{n}.ResetAlarm", "ResetAlarm").OnCallMethod = (c, m, i, o) => Command(c, "ResetAlarm", () => _sim.ResetAlarm(_s.Index, Who(c)));

            var loadRecipe = Method(_obj, $"{n}.LoadRecipe", "LoadRecipe");
            loadRecipe.OnCallMethod = OnLoadRecipe;
            loadRecipe.InputArguments = Arguments(loadRecipe, "InputArguments",
                new Argument { Name = "Name", Description = new LocalizedText(string.Join(" | ", LineLayout.Recipes.Keys)), DataType = DataTypeIds.String, ValueRank = ValueRanks.Scalar });
            loadRecipe.OutputArguments = Arguments(loadRecipe, "OutputArguments",
                new Argument { Name = "Loaded", Description = new LocalizedText("True when the recipe exists"), DataType = DataTypeIds.Boolean, ValueRank = ValueRanks.Scalar },
                new Argument { Name = "Previous", Description = new LocalizedText("Recipe before the call"), DataType = DataTypeIds.String, ValueRank = ValueRanks.Scalar });

            AddPredefinedNode(SystemContext, _obj);
        }

        _sim.StationChanged += OnStationChanged;
        _sim.MachineEvent += OnMachineEvent;
        Refresh();
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            _sim.StationChanged -= OnStationChanged;
            _sim.MachineEvent -= OnMachineEvent;
        }
        base.Dispose(disposing);
    }

    // ---------- From the simulator to the address space ----------

    private void OnStationChanged(int station)
    {
        if (station == _s.Index) Refresh();
    }

    private void Refresh()
    {
        StationSnapshot s = _sim.Get(_s.Index);
        lock (Lock)
        {
            if (_obj is null) return;
            DateTime now = DateTime.UtcNow;
            Update(_status, s.Status, now);
            Update(_recipe, s.Recipe, now);
            Update(_alarmActive, s.AlarmActive, now);
            Update(_alarmMessage, s.AlarmMessage, now);
            if (_takt is not null) Update(_takt, _sim.Takt, now);
            if (_ok is not null) Update(_ok, _sim.Ok, now);
            if (_ng is not null) Update(_ng, _sim.Ng, now);
            // data first, Seq last
            Update(_serial, s.Serial, s.ValueTime);
            Update(_result, s.Result, s.ValueTime);
            Update(_value, s.Value, s.ValueTime);
            Update(_seq, s.Seq, s.ValueTime);
            _obj.ClearChangeMasks(SystemContext, true);
        }
    }

    private static void Update(BaseDataVariableState v, object value, DateTime time)
    {
        if (Equals(v.Value, value)) return;
        v.Value = value;
        v.Timestamp = time;
    }

    private void OnMachineEvent(int station, ushort severity, string message)
    {
        if (station != _s.Index || _obj is null) return;
        var e = new BaseEventState(null);
        e.Initialize(SystemContext, _obj, (EventSeverity)severity, new LocalizedText("en", message));
        Server.ReportEvent(SystemContext, e);
    }

    // ---------- Write + method handlers (operator only) ----------

    private ServiceResult OnWriteTakt(ISystemContext context, NodeState node, ref object value)
    {
        if (!DemoServer.IsOperator(context)) return Denied(context, "write TaktTime");
        if (value is not double takt || !_sim.SetTakt(takt, Who(context)))
        {
            return new ServiceResult(StatusCodes.BadOutOfRange, "TaktTime must be 1.0 - 5.0 s");
        }
        return ServiceResult.Good;
    }

    private ServiceResult Command(ISystemContext context, string name, Func<StatusCode> action)
    {
        if (!DemoServer.IsOperator(context)) return Denied(context, $"call {name}");
        StatusCode result = action();
        if (StatusCode.IsBad(result))
        {
            _log($"[{_s.Name}] {name} by {Who(context)}: refused, {result}");
            return new ServiceResult(result, name == "Start" ? "Reset the alarm before starting" : name);
        }
        return ServiceResult.Good;
    }

    private ServiceResult OnLoadRecipe(ISystemContext context, MethodState method, IList<object> inputs, IList<object> outputs)
    {
        if (!DemoServer.IsOperator(context)) return Denied(context, "call LoadRecipe");
        string name = inputs.Count > 0 ? inputs[0] as string ?? "" : "";
        var (loaded, previous) = _sim.LoadRecipe(_s.Index, name, Who(context));
        if (!loaded) _log($"[{_s.Name}] LoadRecipe({name}) by {Who(context)}: unknown recipe");
        outputs[0] = loaded;
        outputs[1] = previous;
        return ServiceResult.Good;
    }

    private static string Who(ISystemContext context) => DemoServer.Who(context);

    private ServiceResult Denied(ISystemContext context, string action)
    {
        _log($"[{_s.Name}] [DENIED] {action} by {Who(context)}");
        return new ServiceResult(StatusCodes.BadUserAccessDenied, "Operator login required");
    }

    // ---------- Node helpers ----------

    private PropertyState<Argument[]> Arguments(MethodState method, string browseName, params Argument[] args) => new(method)
    {
        NodeId = new NodeId($"{method.NodeId.Identifier}.{browseName}", NamespaceIndex),
        BrowseName = browseName,
        DisplayName = new LocalizedText(browseName),
        TypeDefinitionId = VariableTypeIds.PropertyType,
        ReferenceTypeId = ReferenceTypeIds.HasProperty,
        DataType = DataTypeIds.Argument,
        ValueRank = ValueRanks.OneDimension,
        Value = args
    };

    private FolderState Folder(NodeState parent, string id, string name)
    {
        var folder = new FolderState(parent)
        {
            SymbolicName = name,
            ReferenceTypeId = ReferenceTypeIds.Organizes,
            TypeDefinitionId = ObjectTypeIds.FolderType,
            NodeId = new NodeId(id, NamespaceIndex),
            BrowseName = new QualifiedName(name, NamespaceIndex),
            DisplayName = new LocalizedText("en", name),
            EventNotifier = EventNotifiers.None
        };
        parent.AddChild(folder);
        return folder;
    }

    private BaseDataVariableState Var(NodeState parent, string id, string name, NodeId dataType, object value, byte accessLevel = AccessLevels.CurrentRead)
    {
        var variable = new BaseDataVariableState(parent)
        {
            SymbolicName = name,
            ReferenceTypeId = ReferenceTypeIds.Organizes,
            TypeDefinitionId = VariableTypeIds.BaseDataVariableType,
            NodeId = new NodeId(id, NamespaceIndex),
            BrowseName = new QualifiedName(name, NamespaceIndex),
            DisplayName = new LocalizedText("en", name),
            DataType = dataType,
            ValueRank = ValueRanks.Scalar,
            AccessLevel = accessLevel,
            UserAccessLevel = accessLevel,
            Historizing = false,
            Value = value,
            StatusCode = StatusCodes.Good,
            Timestamp = DateTime.UtcNow
        };
        parent.AddChild(variable);
        _all.Add(variable);
        return variable;
    }

    private MethodState Method(NodeState parent, string id, string name)
    {
        var method = new MethodState(parent)
        {
            SymbolicName = name,
            ReferenceTypeId = ReferenceTypeIds.HasComponent,
            NodeId = new NodeId(id, NamespaceIndex),
            BrowseName = new QualifiedName(name, NamespaceIndex),
            DisplayName = new LocalizedText("en", name),
            Executable = true,
            UserExecutable = true
        };
        parent.AddChild(method);
        return method;
    }

    // ---------- Snapshot for the SMT LINE tab (not part of OPC UA) ----------

    public IReadOnlyList<TagSnapshot> Snapshot()
    {
        lock (Lock)
        {
            return _all.Select(v => new TagSnapshot(
                _s.Name,
                v.NodeId.Identifier?.ToString() ?? "",
                DataTypeName(v.DataType),
                (v.AccessLevel & AccessLevels.CurrentWrite) != 0 ? "Read / Write" : "Read",
                v.Value is double d ? d.ToString("0.##") : v.Value?.ToString() ?? "",
                v.Timestamp.ToLocalTime())).ToList();
        }
    }

    internal static string DataTypeName(NodeId dataType) =>
        dataType == DataTypeIds.Double ? "Double" :
        dataType == DataTypeIds.Int32 ? "Int32" :
        dataType == DataTypeIds.Boolean ? "Boolean" :
        dataType == DataTypeIds.String ? "String" : dataType.ToString();
}

/// <summary>One variable of an address space as its server holds it right now.</summary>
public sealed record TagSnapshot(string Server, string NodeId, string DataType, string Access, string Value, DateTime Timestamp);
