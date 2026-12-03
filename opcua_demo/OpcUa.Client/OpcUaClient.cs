using System.Globalization;
using Opc.Ua;
using Opc.Ua.Client;
using Opc.Ua.Configuration;

namespace OpcUa.Client;

/// <summary>One child found by Browse.</summary>
public sealed record BrowseItem(string NodeId, string DisplayName, NodeClass NodeClass, bool HasChildren);

/// <summary>One attribute of a node, as read from the server.</summary>
public sealed record AttributeItem(string Name, string Value);

/// <summary>One input or output argument of a method.</summary>
public sealed record MethodArgument(string Name, string DataType, string Description);

/// <summary>
/// A general OPC UA client: it knows nothing about any particular server.
/// Connect (with or without security, anonymous or user name), Browse, Read, Write,
/// Call, Subscribe to data changes and to events. Events are raised on background threads.
/// </summary>
public sealed class OpcUaClient
{
    private ApplicationConfiguration? _config;
    private Session? _session;
    private Subscription? _subscription;
    private readonly Dictionary<string, MonitoredItem> _items = new();

    public event Action<string>? Log;
    /// <summary>NodeId, value, status code, source timestamp.</summary>
    public event Action<string, string, string, DateTime>? DataChanged;
    /// <summary>Time, severity, source, message.</summary>
    public event Action<DateTime, ushort, string, string>? EventReceived;
    public event Action<bool>? ConnectionChanged;

    public bool IsConnected => _session is { Connected: true };
    public string SecurityText => _session is null ? "-" :
        $"{_session.Endpoint.SecurityMode} · {_session.Endpoint.SecurityPolicyUri.Split('#').Last()}";
    public string UserText => _session?.Identity?.DisplayName ?? "-";

    // ---------- Connect ----------

    public async Task ConnectAsync(string url, bool secure, string? user, string? password)
    {
        if (IsConnected) Disconnect();
        _config ??= await CreateConfigAsync();

        EndpointDescription endpoint = CoreClientUtils.SelectEndpoint(_config, url, useSecurity: secure);
        var configured = new ConfiguredEndpoint(null, endpoint, EndpointConfiguration.Create(_config));
        IUserIdentity identity = string.IsNullOrEmpty(user)
            ? new UserIdentity(new AnonymousIdentityToken())
            : new UserIdentity(user, password ?? "");

        _session = await Session.Create(_config, configured, false, "OPC UA Lab Client", 60000, identity, null);
        _session.KeepAlive += OnKeepAlive;

        _subscription = new Subscription(_session.DefaultSubscription) { DisplayName = "Lab", PublishingInterval = 250 };
        _session.AddSubscription(_subscription);
        _subscription.Create();

        Log?.Invoke($"Connected {endpoint.EndpointUrl} · {SecurityText} · user {UserText}");
        ConnectionChanged?.Invoke(true);
    }

    public void Disconnect()
    {
        if (_session is null) return;
        try { _subscription?.Delete(true); } catch { /* the session may already be gone */ }
        try { _session.Close(); } catch { }
        _session.KeepAlive -= OnKeepAlive;
        _session.Dispose();
        _session = null;
        _subscription = null;
        _items.Clear();
        Log?.Invoke("Disconnected");
        ConnectionChanged?.Invoke(false);
    }

    private void OnKeepAlive(ISession session, KeepAliveEventArgs e)
    {
        if (ServiceResult.IsBad(e.Status)) Log?.Invoke($"Keep-alive failed: {e.Status}");
    }

    // ---------- Browse ----------

    public IReadOnlyList<BrowseItem> Browse(string? nodeId)
    {
        var session = RequireSession();
        NodeId start = string.IsNullOrEmpty(nodeId) ? ObjectIds.ObjectsFolder : NodeId.Parse(nodeId);
        var browser = new Browser(session)
        {
            BrowseDirection = BrowseDirection.Forward,
            ReferenceTypeId = ReferenceTypeIds.HierarchicalReferences,
            IncludeSubtypes = true,
            NodeClassMask = (int)(NodeClass.Object | NodeClass.Variable | NodeClass.Method)
        };
        var list = new List<BrowseItem>();
        foreach (ReferenceDescription r in browser.Browse(start))
        {
            NodeId id = ExpandedNodeId.ToNodeId(r.NodeId, session.NamespaceUris);
            list.Add(new BrowseItem(id.ToString(), r.DisplayName.Text, r.NodeClass, r.NodeClass != NodeClass.Method));
        }
        return list;
    }

    // ---------- Read ----------

    private static readonly (uint Id, string Name)[] Attributes_ =
    {
        (Attributes.NodeId, "NodeId"), (Attributes.NodeClass, "NodeClass"), (Attributes.BrowseName, "BrowseName"),
        (Attributes.DisplayName, "DisplayName"), (Attributes.Description, "Description"), (Attributes.DataType, "DataType"),
        (Attributes.Value, "Value"), (Attributes.AccessLevel, "AccessLevel"), (Attributes.UserAccessLevel, "UserAccessLevel"),
        (Attributes.Executable, "Executable"), (Attributes.UserExecutable, "UserExecutable")
    };

    public IReadOnlyList<AttributeItem> ReadAttributes(string nodeId)
    {
        var session = RequireSession();
        NodeId id = NodeId.Parse(nodeId);
        var request = new ReadValueIdCollection(Attributes_.Select(a => new ReadValueId { NodeId = id, AttributeId = a.Id }));
        session.Read(null, 0, TimestampsToReturn.Both, request, out DataValueCollection values, out _);

        var result = new List<AttributeItem>();
        for (int i = 0; i < Attributes_.Length; i++)
        {
            DataValue dv = values[i];
            if (dv.StatusCode == StatusCodes.BadAttributeIdInvalid) continue;   // not valid for this node class
            string name = Attributes_[i].Name;
            string text = Format(session, name, dv);
            result.Add(new AttributeItem(name, text));
            if (name == "Value")
            {
                result.Add(new AttributeItem("StatusCode", dv.StatusCode.ToString()));
                result.Add(new AttributeItem("SourceTimestamp", dv.SourceTimestamp.ToLocalTime().ToString("HH:mm:ss.fff")));
            }
        }
        return result;
    }

    private static string Format(Session session, string attribute, DataValue dv)
    {
        object? v = dv.Value;
        if (StatusCode.IsBad(dv.StatusCode)) return dv.StatusCode.ToString();
        return attribute switch
        {
            "NodeClass" => ((NodeClass)(int)v!).ToString(),
            "DataType" => v is NodeId dt ? (session.NodeCache.GetDisplayText(dt) ?? dt.ToString()) : v?.ToString() ?? "",
            "AccessLevel" or "UserAccessLevel" => AccessText((byte)v!),
            _ => v switch
            {
                double d => d.ToString("0.###", CultureInfo.InvariantCulture),
                LocalizedText lt => lt.Text,
                _ => v?.ToString() ?? ""
            }
        };
    }

    private static string AccessText(byte level)
    {
        var parts = new List<string>();
        if ((level & AccessLevels.CurrentRead) != 0) parts.Add("Read");
        if ((level & AccessLevels.CurrentWrite) != 0) parts.Add("Write");
        return parts.Count == 0 ? "None" : string.Join(" / ", parts);
    }

    // ---------- Write ----------

    /// <summary>Converts the text to the node's data type, then writes it. Returns the status code.</summary>
    public StatusCode Write(string nodeId, string text)
    {
        var session = RequireSession();
        NodeId id = NodeId.Parse(nodeId);
        DataValue current = session.ReadValue(id);
        object value = Convert(text, current.WrappedValue.TypeInfo?.BuiltInType ?? BuiltInType.String);

        var write = new WriteValue { NodeId = id, AttributeId = Attributes.Value, Value = new DataValue(new Variant(value)) };
        session.Write(null, new WriteValueCollection { write }, out StatusCodeCollection results, out _);
        Log?.Invoke($"Write {nodeId} = {text} -> {results[0]}");
        return results[0];
    }

    private static object Convert(string text, BuiltInType type) => type switch
    {
        BuiltInType.Double => double.Parse(text, CultureInfo.InvariantCulture),
        BuiltInType.Float => float.Parse(text, CultureInfo.InvariantCulture),
        BuiltInType.Int32 => int.Parse(text, CultureInfo.InvariantCulture),
        BuiltInType.UInt32 => uint.Parse(text, CultureInfo.InvariantCulture),
        BuiltInType.Int16 => short.Parse(text, CultureInfo.InvariantCulture),
        BuiltInType.Boolean => bool.Parse(text),
        _ => text
    };

    // ---------- Call ----------

    /// <summary>Input arguments of a method, read from its InputArguments property.</summary>
    public IReadOnlyList<MethodArgument> GetInputArguments(string methodId) => ReadArguments(methodId, BrowseNames.InputArguments);

    private IReadOnlyList<MethodArgument> ReadArguments(string methodId, string propertyName)
    {
        var session = RequireSession();
        var browser = new Browser(session)
        {
            BrowseDirection = BrowseDirection.Forward,
            ReferenceTypeId = ReferenceTypeIds.HasProperty,
            IncludeSubtypes = true,
            NodeClassMask = (int)NodeClass.Variable
        };
        foreach (ReferenceDescription r in browser.Browse(NodeId.Parse(methodId)))
        {
            if (r.BrowseName.Name != propertyName) continue;
            DataValue dv = session.ReadValue(ExpandedNodeId.ToNodeId(r.NodeId, session.NamespaceUris));
            if (dv.Value is ExtensionObject[] args)
            {
                return args.Select(a => a.Body).OfType<Argument>()
                    .Select(a => new MethodArgument(a.Name, session.NodeCache.GetDisplayText(a.DataType) ?? a.DataType.ToString(), a.Description?.Text ?? ""))
                    .ToList();
            }
        }
        return Array.Empty<MethodArgument>();
    }

    /// <summary>Calls a method on its parent object; arguments are given as text, comma separated.</summary>
    public string Call(string objectId, string methodId, string argumentText)
    {
        var session = RequireSession();
        IReadOnlyList<MethodArgument> inputs = GetInputArguments(methodId);
        string[] parts = string.IsNullOrWhiteSpace(argumentText)
            ? Array.Empty<string>()
            : argumentText.Split(',').Select(p => p.Trim()).ToArray();
        if (parts.Length != inputs.Count)
        {
            return $"Needs {inputs.Count} argument(s): {string.Join(", ", inputs.Select(i => $"{i.Name} ({i.DataType})"))}";
        }

        var args = new object[inputs.Count];
        for (int i = 0; i < inputs.Count; i++)
        {
            args[i] = inputs[i].DataType switch
            {
                "Double" => double.Parse(parts[i], CultureInfo.InvariantCulture),
                "Int32" => int.Parse(parts[i], CultureInfo.InvariantCulture),
                "Boolean" => bool.Parse(parts[i]),
                _ => parts[i]
            };
        }

        try
        {
            IList<object> outputs = session.Call(NodeId.Parse(objectId), NodeId.Parse(methodId), args);
            string result = outputs.Count == 0 ? "Good" : "Good · " + string.Join(", ", outputs.Select(o => o is double d ? d.ToString("0.###", CultureInfo.InvariantCulture) : o?.ToString()));
            Log?.Invoke($"Call {methodId}({argumentText}) -> {result}");
            return result;
        }
        catch (ServiceResultException ex)
        {
            Log?.Invoke($"Call {methodId}({argumentText}) -> {ex.StatusCode}");
            return $"{StatusCodes.GetBrowseName(ex.StatusCode)}: {ex.Message}";
        }
    }

    /// <summary>The object a method belongs to (its parent through HasComponent).</summary>
    public string? GetParent(string nodeId)
    {
        var session = RequireSession();
        var browser = new Browser(session)
        {
            BrowseDirection = BrowseDirection.Inverse,
            ReferenceTypeId = ReferenceTypeIds.HierarchicalReferences,
            IncludeSubtypes = true,
            NodeClassMask = (int)NodeClass.Object
        };
        ReferenceDescription? parent = browser.Browse(NodeId.Parse(nodeId)).FirstOrDefault();
        return parent is null ? null : ExpandedNodeId.ToNodeId(parent.NodeId, session.NamespaceUris).ToString();
    }

    // ---------- Subscriptions ----------

    public bool IsMonitored(string nodeId) => _items.ContainsKey(nodeId);

    public void Monitor(string nodeId, string displayName)
    {
        if (_subscription is null || _items.ContainsKey(nodeId)) return;
        var item = new MonitoredItem(_subscription.DefaultItem)
        {
            DisplayName = displayName,
            StartNodeId = NodeId.Parse(nodeId),
            AttributeId = Attributes.Value,
            SamplingInterval = 250,
            QueueSize = 10
        };
        item.Notification += (mi, e) =>
        {
            if (e.NotificationValue is not MonitoredItemNotification n) return;
            object? v = n.Value.Value;
            string text = v is double d ? d.ToString("0.#", CultureInfo.InvariantCulture) : v?.ToString() ?? "";
            DataChanged?.Invoke(nodeId, text, n.Value.StatusCode.ToString(), n.Value.SourceTimestamp);
        };
        _subscription.AddItem(item);
        _subscription.ApplyChanges();
        _items[nodeId] = item;
        Log?.Invoke($"Monitor {nodeId}");
    }

    public void Unmonitor(string nodeId)
    {
        if (_subscription is null || !_items.Remove(nodeId, out MonitoredItem? item)) return;
        _subscription.RemoveItem(item);
        _subscription.ApplyChanges();
        Log?.Invoke($"Unmonitor {nodeId}");
    }

    /// <summary>Subscribes to every event the server reports through its Server object.</summary>
    public void MonitorEvents()
    {
        if (_subscription is null || _items.ContainsKey("events")) return;
        var filter = new EventFilter();
        filter.AddSelectClause(ObjectTypeIds.BaseEventType, BrowseNames.Time);
        filter.AddSelectClause(ObjectTypeIds.BaseEventType, BrowseNames.Severity);
        filter.AddSelectClause(ObjectTypeIds.BaseEventType, BrowseNames.SourceName);
        filter.AddSelectClause(ObjectTypeIds.BaseEventType, BrowseNames.Message);

        var item = new MonitoredItem(_subscription.DefaultItem)
        {
            DisplayName = "Server events",
            StartNodeId = ObjectIds.Server,
            AttributeId = Attributes.EventNotifier,
            NodeClass = NodeClass.Object,
            SamplingInterval = 0,
            QueueSize = 100,
            Filter = filter
        };
        item.Notification += (mi, e) =>
        {
            if (e.NotificationValue is not EventFieldList list || list.EventFields.Count < 4) return;
            DateTime time = list.EventFields[0].Value is DateTime t ? t : DateTime.UtcNow;
            ushort severity = list.EventFields[1].Value is ushort s ? s : (ushort)0;
            string source = list.EventFields[2].Value?.ToString() ?? "";
            string message = list.EventFields[3].Value is LocalizedText lt ? lt.Text : list.EventFields[3].Value?.ToString() ?? "";
            EventReceived?.Invoke(time, severity, source, message);
        };
        _subscription.AddItem(item);
        _subscription.ApplyChanges();
        _items["events"] = item;
        Log?.Invoke("Monitor events on the Server object");
    }

    // ---------- Helpers ----------

    private Session RequireSession() => _session ?? throw new InvalidOperationException("Not connected");

    private static async Task<ApplicationConfiguration> CreateConfigAsync()
    {
        string pki = Path.Combine(AppContext.BaseDirectory, "pki", "client");
        var config = new ApplicationConfiguration
        {
            ApplicationName = "OPC UA Lab Client",
            ApplicationUri = Utils.Format("urn:{0}:OpcUaLabClient", System.Net.Dns.GetHostName()),
            ApplicationType = ApplicationType.Client,
            SecurityConfiguration = new SecurityConfiguration
            {
                ApplicationCertificate = new CertificateIdentifier
                {
                    StoreType = CertificateStoreType.Directory,
                    StorePath = Path.Combine(pki, "own"),
                    SubjectName = "CN=OpcUaLabClient, O=TNG Demo"
                },
                TrustedIssuerCertificates = new CertificateTrustList { StoreType = CertificateStoreType.Directory, StorePath = Path.Combine(pki, "issuer") },
                TrustedPeerCertificates = new CertificateTrustList { StoreType = CertificateStoreType.Directory, StorePath = Path.Combine(pki, "trusted") },
                RejectedCertificateStore = new CertificateTrustList { StoreType = CertificateStoreType.Directory, StorePath = Path.Combine(pki, "rejected") },
                AutoAcceptUntrustedCertificates = true,
                AddAppCertToTrustedStore = true
            },
            TransportConfigurations = new TransportConfigurationCollection(),
            TransportQuotas = new TransportQuotas { OperationTimeout = 15000 },
            ClientConfiguration = new ClientConfiguration { DefaultSessionTimeout = 60000 },
            TraceConfiguration = new TraceConfiguration()
        };
        await config.Validate(ApplicationType.Client);
        var app = new ApplicationInstance { ApplicationName = config.ApplicationName, ApplicationType = ApplicationType.Client, ApplicationConfiguration = config };
        await app.CheckApplicationInstanceCertificate(false, 2048);
        return config;
    }
}
