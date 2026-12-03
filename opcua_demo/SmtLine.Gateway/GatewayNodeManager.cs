using Opc.Ua;
using Opc.Ua.Server;
using OpcUa.Client;
using SmtLine.Server;

namespace SmtLine.Gateway;

/// <summary>
/// The gateway: an OPC UA <b>client</b> of the eight machine servers and an OPC UA <b>server</b> for the EAP,
/// at opc.tcp://localhost:4840/SmtLine. It gathers the machines into one address space:
///
/// Objects
///  └ Line1
///     ├ MachinesOnline   Int32       how many machine servers the gateway reaches
///     ├ Printer                      a mirror of the Printer server
///     │  ├ Online        Boolean     the gateway's link to that machine
///     │  ├ Status, Recipe, SerialNumber, Result, AlignOffset, Seq, Alarm / Active, Message, TaktTime
///     │  └ Start(), Stop(), ResetAlarm(), LoadRecipe(Name)   forwarded to the machine
///     ├ SPI ... FCT                  the same for every machine (FCT also has Counter / OK, NG)
///
/// When a machine is unreachable, its Online is false and its values keep the last value with
/// StatusCode BadNoCommunication, so a client sees the data is stale instead of trusting it.
/// The data-ready handshake is kept: on Seq the gateway first reads Serial / Result / value from the
/// machine, writes them, and only then raises its own Seq. Machine events are passed on.
/// </summary>
public sealed class GatewayNodeManager : CustomNodeManager2
{
    private sealed class Mirror
    {
        public required StationInfo Station { get; init; }
        public required UaLink Link { get; init; }
        public BaseObjectState Obj = null!;
        public BaseDataVariableState Online = null!;
        public readonly Dictionary<string, BaseDataVariableState> Vars = new();
    }

    private readonly Action<string> _log;
    private readonly Mirror[] _mirrors;
    private BaseObjectState _line = null!;
    private BaseDataVariableState _machinesOnline = null!;

    public GatewayNodeManager(IServerInternal server, ApplicationConfiguration configuration, Action<string> log)
        : base(server, configuration, LineLayout.GatewayNamespaceUri)
    {
        _log = log;
        SystemContext.NodeIdFactory = this;
        _mirrors = LineLayout.Stations.Select(s => new Mirror
        {
            Station = s,
            Link = new UaLink(s.Name, s.EndpointUrl, LineLayout.NamespaceUri, "SMT Line Gateway")
        }).ToArray();
    }

    public int OnlineCount => _mirrors.Count(m => m.Link.IsConnected);

    /// <summary>The gateway's link to one machine is up.</summary>
    public bool IsLinked(int station) => _mirrors[station].Link.IsConnected;

    public override NodeId New(ISystemContext context, NodeState node) => node.NodeId;

    // Tags mirrored from each machine (besides Seq and the three result values, read on Seq).
    private static IEnumerable<string> StateTags(StationInfo s)
    {
        yield return "Status";
        yield return "Recipe";
        yield return "Alarm.Active";
        yield return "Alarm.Message";
        if (s.Index == 0) yield return "TaktTime";
        if (s.Index == LineLayout.Stations.Length - 1) { yield return "Counter.OK"; yield return "Counter.NG"; }
    }

    public override void CreateAddressSpace(IDictionary<NodeId, IList<IReference>> externalReferences)
    {
        lock (Lock)
        {
            if (!externalReferences.TryGetValue(ObjectIds.ObjectsFolder, out var references))
            {
                externalReferences[ObjectIds.ObjectsFolder] = references = new List<IReference>();
            }
            _line = new BaseObjectState(null)
            {
                SymbolicName = "Line1",
                NodeId = new NodeId("Line1", NamespaceIndex),
                BrowseName = new QualifiedName("Line1", NamespaceIndex),
                DisplayName = new LocalizedText("en", "Line1"),
                TypeDefinitionId = ObjectTypeIds.BaseObjectType,
                EventNotifier = EventNotifiers.None
            };
            _line.AddReference(ReferenceTypeIds.Organizes, true, ObjectIds.ObjectsFolder);
            references.Add(new NodeStateReference(ReferenceTypeIds.Organizes, false, _line.NodeId));
            _machinesOnline = Var(_line, "Line1.MachinesOnline", "MachinesOnline", DataTypeIds.Int32, 0, AccessLevels.CurrentRead);

            foreach (Mirror m in _mirrors) BuildMirror(m);
            AddPredefinedNode(SystemContext, _line);
        }

        foreach (Mirror m in _mirrors) WireLink(m);
        foreach (Mirror m in _mirrors) _ = m.Link.StartAsync();
    }

    private void BuildMirror(Mirror m)
    {
        StationInfo s = m.Station;
        string p = $"Line1.{s.Name}";
        m.Obj = new BaseObjectState(_line)
        {
            SymbolicName = s.Name,
            ReferenceTypeId = ReferenceTypeIds.Organizes,
            TypeDefinitionId = ObjectTypeIds.BaseObjectType,
            NodeId = new NodeId(p, NamespaceIndex),
            BrowseName = new QualifiedName(s.Name, NamespaceIndex),
            DisplayName = new LocalizedText("en", s.Name),
            EventNotifier = EventNotifiers.None
        };
        _line.AddChild(m.Obj);

        m.Online = Var(m.Obj, $"{p}.Online", "Online", DataTypeIds.Boolean, false, AccessLevels.CurrentRead);
        NodeState alarm = Folder(m.Obj, $"{p}.Alarm", "Alarm");
        NodeState? counter = s.Index == LineLayout.Stations.Length - 1 ? Folder(m.Obj, $"{p}.Counter", "Counter") : null;

        void Add(string tag, NodeId type, object initial, byte access = AccessLevels.CurrentRead)
        {
            NodeState parent = tag.StartsWith("Alarm.") ? alarm : tag.StartsWith("Counter.") ? counter! : m.Obj;
            var v = Var(parent, $"{p}.{tag}", tag.Split('.').Last(), type, initial, access);
            v.StatusCode = StatusCodes.BadNoCommunication;
            m.Vars[tag] = v;
        }
        Add("Status", DataTypeIds.String, "");
        Add("Recipe", DataTypeIds.String, "");
        if (s.Index == 0) Add("TaktTime", DataTypeIds.Double, 0.0, AccessLevels.CurrentReadOrWrite);
        Add("SerialNumber", DataTypeIds.String, "");
        Add("Result", DataTypeIds.String, "");
        Add(s.Measurement, s.DataType, s.Initial);
        Add("Seq", DataTypeIds.Int32, 0);
        Add("Alarm.Active", DataTypeIds.Boolean, false);
        Add("Alarm.Message", DataTypeIds.String, "");
        if (counter is not null) { Add("Counter.OK", DataTypeIds.Int32, 0); Add("Counter.NG", DataTypeIds.Int32, 0); }

        if (m.Vars.TryGetValue("TaktTime", out var takt))
        {
            takt.OnSimpleWriteValue = (ISystemContext c, NodeState node, ref object value) => ForwardWrite(c, m, "TaktTime", value);
        }
        foreach (string method in new[] { "Start", "Stop", "ResetAlarm" })
        {
            Method(m.Obj, $"{p}.{method}", method).OnCallMethod = (c, _, inputs, outputs) => ForwardCall(c, m, method, inputs, outputs);
        }
        var load = Method(m.Obj, $"{p}.LoadRecipe", "LoadRecipe");
        load.OnCallMethod = (c, _, inputs, outputs) => ForwardCall(c, m, "LoadRecipe", inputs, outputs);
        load.InputArguments = Arguments(load, "InputArguments",
            new Argument { Name = "Name", Description = new LocalizedText(string.Join(" | ", LineLayout.Recipes.Keys)), DataType = DataTypeIds.String, ValueRank = ValueRanks.Scalar });
        load.OutputArguments = Arguments(load, "OutputArguments",
            new Argument { Name = "Loaded", DataType = DataTypeIds.Boolean, ValueRank = ValueRanks.Scalar },
            new Argument { Name = "Previous", DataType = DataTypeIds.String, ValueRank = ValueRanks.Scalar });
    }

    // ---------- Upstream: one link per machine ----------

    private void WireLink(Mirror m)
    {
        StationInfo s = m.Station;
        foreach (string tag in StateTags(s))
        {
            m.Link.Watch($"{s.Name}.{tag}", dv => SetMirror(m, tag, dv));
        }
        m.Link.Watch($"{s.Name}.Seq", dv => OnSeq(m, dv));
        m.Link.WatchEvents((time, severity, message) => ForwardEvent(m, severity, message));
        m.Link.ConnectionChanged += (_, up) => SetOnline(m, up);
        m.Link.Log += _log;
    }

    private void SetMirror(Mirror m, string tag, DataValue dv)
    {
        lock (Lock)
        {
            BaseDataVariableState v = m.Vars[tag];
            v.Value = dv.Value;
            v.StatusCode = dv.StatusCode;
            v.Timestamp = dv.SourceTimestamp == DateTime.MinValue ? DateTime.UtcNow : dv.SourceTimestamp;
            _line.ClearChangeMasks(SystemContext, true);
        }
    }

    // Keep the handshake: read the data from the machine first, then raise Seq here.
    private void OnSeq(Mirror m, DataValue seq)
    {
        StationInfo s = m.Station;
        try
        {
            DataValueCollection values = m.Link.Read($"{s.Name}.SerialNumber", $"{s.Name}.Result", $"{s.Name}.{s.Measurement}");
            lock (Lock)
            {
                Copy(m.Vars["SerialNumber"], values[0]);
                Copy(m.Vars["Result"], values[1]);
                Copy(m.Vars[s.Measurement], values[2]);
                Copy(m.Vars["Seq"], seq);
                _line.ClearChangeMasks(SystemContext, true);
            }
        }
        catch (Exception ex)
        {
            _log($"[Gateway] {s.Name}: read after Seq failed: {ex.Message}");
        }
    }

    private static void Copy(BaseDataVariableState v, DataValue dv)
    {
        v.Value = dv.Value;
        v.StatusCode = dv.StatusCode;
        v.Timestamp = dv.SourceTimestamp == DateTime.MinValue ? DateTime.UtcNow : dv.SourceTimestamp;
    }

    private void SetOnline(Mirror m, bool up)
    {
        lock (Lock)
        {
            m.Online.Value = up;
            m.Online.Timestamp = DateTime.UtcNow;
            if (!up)
            {
                // last value stays, but marked: the data is no longer live
                foreach (var v in m.Vars.Values) v.StatusCode = StatusCodes.BadNoCommunication;
            }
            _machinesOnline.Value = OnlineCount;
            _machinesOnline.Timestamp = DateTime.UtcNow;
            _line.ClearChangeMasks(SystemContext, true);
        }
        _log($"[Gateway] {m.Station.Name} {(up ? "online" : "OFFLINE")} · {OnlineCount}/{_mirrors.Length} machines");
        ForwardEvent(m, up ? (ushort)300 : (ushort)700, $"Gateway: {m.Station.Name} {(up ? "back online" : "unreachable")}");
    }

    private void ForwardEvent(Mirror m, ushort severity, string message)
    {
        var e = new BaseEventState(null);
        e.Initialize(SystemContext, m.Obj, (EventSeverity)severity, new LocalizedText("en", message));
        Server.ReportEvent(SystemContext, e);
    }

    // ---------- Downstream: commands from the EAP, passed on to the machine ----------

    private ServiceResult ForwardCall(ISystemContext context, Mirror m, string method, IList<object> inputs, IList<object> outputs)
    {
        if (!DemoServer.IsOperator(context)) return new ServiceResult(StatusCodes.BadUserAccessDenied, "Operator login required");
        string name = m.Station.Name;
        try
        {
            IList<object> result = m.Link.Call(name, $"{name}.{method}", inputs.ToArray());
            for (int i = 0; i < outputs.Count && i < result.Count; i++) outputs[i] = result[i];
            return ServiceResult.Good;
        }
        catch (ServiceResultException ex)
        {
            return new ServiceResult(ex.StatusCode, ex.Message);
        }
    }

    private ServiceResult ForwardWrite(ISystemContext context, Mirror m, string tag, object value)
    {
        if (!DemoServer.IsOperator(context)) return new ServiceResult(StatusCodes.BadUserAccessDenied, "Operator login required");
        try
        {
            StatusCode sc = m.Link.Write($"{m.Station.Name}.{tag}", value);
            return StatusCode.IsGood(sc) ? ServiceResult.Good : new ServiceResult(sc);
        }
        catch (ServiceResultException ex)
        {
            return new ServiceResult(ex.StatusCode, ex.Message);
        }
    }

    public void StopLinks()
    {
        Parallel.ForEach(_mirrors, m => m.Link.Dispose());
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

    private BaseDataVariableState Var(NodeState parent, string id, string name, NodeId dataType, object value, byte accessLevel)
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
}
