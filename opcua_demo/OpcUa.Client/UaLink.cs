using Opc.Ua;
using Opc.Ua.Client;
using Opc.Ua.Configuration;

namespace OpcUa.Client;

/// <summary>
/// One OPC UA connection that looks after itself: it connects, subscribes the tags and events it was
/// asked to watch, notices a dead server through the session keep-alive, and reconnects every few
/// seconds until the server is back, then subscribes again. Used by the EAP (one link per machine,
/// or one to the gateway) and by the gateway (one link per machine).
///
/// Node paths are string identifiers in one namespace, given by URI: the index is looked up after
/// every connect, never hard-coded. Callbacks run on the OPC UA publish thread: keep them short.
/// </summary>
public sealed class UaLink : IDisposable
{
    private readonly string _namespaceUri, _appName;
    private readonly bool _secure;
    private readonly string? _user, _password;
    private readonly List<(string Path, Action<DataValue> OnChange)> _watches = new();
    private readonly List<Action<DateTime, ushort, string>> _eventWatches = new();
    private readonly object _gate = new();
    private readonly CancellationTokenSource _stop = new();
    private Session? _session;
    private ushort _ns;
    private bool _wasConnected, _reportedDown;

    public UaLink(string name, string url, string namespaceUri, string appName, bool secure = true,
                  string? user = "operator", string? password = "operator123")
    {
        Name = name;
        Url = url;
        _namespaceUri = namespaceUri;
        _appName = appName;
        _secure = secure;
        _user = user;
        _password = password;
    }

    public string Name { get; }
    public string Url { get; }

    public event Action<string>? Log;
    /// <summary>True after a (re)connect and subscribe, false when the server is lost.</summary>
    public event Action<UaLink, bool>? ConnectionChanged;

    public bool IsConnected { get { lock (_gate) return _session is { Connected: true }; } }
    public string SecurityText { get { lock (_gate) return _session is null ? "-" : $"{_session.Endpoint.SecurityMode} · {_session.Endpoint.SecurityPolicyUri.Split('#').Last()}"; } }
    public string UserText { get { lock (_gate) return _session?.Identity?.DisplayName ?? "-"; } }

    /// <summary>Watch a variable (before <see cref="StartAsync"/>); re-subscribed after every reconnect.</summary>
    public void Watch(string path, Action<DataValue> onChange) => _watches.Add((path, onChange));

    /// <summary>Watch the server's events (Time, Severity, Message).</summary>
    public void WatchEvents(Action<DateTime, ushort, string> onEvent) => _eventWatches.Add(onEvent);

    /// <summary>Tries once right away, then keeps the link up in the background.</summary>
    public async Task StartAsync()
    {
        await TryConnectAsync();
        _ = Task.Run(KeepUpAsync);
    }

    private async Task KeepUpAsync()
    {
        while (!_stop.IsCancellationRequested)
        {
            try { await Task.Delay(3000, _stop.Token); } catch (OperationCanceledException) { return; }
            if (!IsConnected) await TryConnectAsync();
        }
    }

    private async Task TryConnectAsync()
    {
        if (_stop.IsCancellationRequested) return;
        try
        {
            ApplicationConfiguration config = await ClientConfig.GetAsync(_appName);
            EndpointDescription endpoint = CoreClientUtils.SelectEndpoint(config, Url, _secure, 3000);
            var configured = new ConfiguredEndpoint(null, endpoint, EndpointConfiguration.Create(config));
            IUserIdentity identity = string.IsNullOrEmpty(_user)
                ? new UserIdentity(new AnonymousIdentityToken())
                : new UserIdentity(_user, _password ?? "");
            Session session = await Session.Create(config, configured, false, $"{_appName} -> {Name}", 60000, identity, null);
            session.KeepAliveInterval = 1000;
            session.KeepAlive += OnKeepAlive;

            ushort ns = (ushort)session.NamespaceUris.GetIndex(_namespaceUri);
            var subscription = new Subscription(session.DefaultSubscription) { DisplayName = Name, PublishingInterval = 200 };
            foreach (var (path, onChange) in _watches)
            {
                var item = new MonitoredItem(subscription.DefaultItem)
                {
                    DisplayName = path,
                    StartNodeId = new NodeId(path, ns),
                    AttributeId = Attributes.Value,
                    SamplingInterval = 100,
                    QueueSize = 10
                };
                item.Notification += (_, e) => { if (e.NotificationValue is MonitoredItemNotification n) onChange(n.Value); };
                subscription.AddItem(item);
            }
            if (_eventWatches.Count > 0) subscription.AddItem(EventItem(subscription));
            session.AddSubscription(subscription);
            subscription.Create();

            lock (_gate) { _session = session; _ns = ns; }
            _reportedDown = false;
            Log?.Invoke($"[{Name}] connected {endpoint.EndpointUrl} · {SecurityText} · user {UserText} · {_watches.Count} items");
            _wasConnected = true;
            ConnectionChanged?.Invoke(this, true);
        }
        catch (Exception ex)
        {
            if (!_reportedDown) Log?.Invoke($"[{Name}] cannot connect to {Url}: {Short(ex)} (retry every 3 s)");
            _reportedDown = true;
            if (_wasConnected) { _wasConnected = false; ConnectionChanged?.Invoke(this, false); }
        }
    }

    private MonitoredItem EventItem(Subscription subscription)
    {
        var filter = new EventFilter();
        filter.AddSelectClause(ObjectTypeIds.BaseEventType, BrowseNames.Time);
        filter.AddSelectClause(ObjectTypeIds.BaseEventType, BrowseNames.Severity);
        filter.AddSelectClause(ObjectTypeIds.BaseEventType, BrowseNames.Message);
        var item = new MonitoredItem(subscription.DefaultItem)
        {
            DisplayName = "Server events",
            StartNodeId = ObjectIds.Server,
            AttributeId = Attributes.EventNotifier,
            NodeClass = NodeClass.Object,
            SamplingInterval = 0,
            QueueSize = 100,
            Filter = filter
        };
        item.Notification += (_, e) =>
        {
            if (e.NotificationValue is not EventFieldList list || list.EventFields.Count < 3) return;
            DateTime time = list.EventFields[0].Value is DateTime t ? t : DateTime.UtcNow;
            ushort severity = list.EventFields[1].Value is ushort sv ? sv : (ushort)0;
            string message = list.EventFields[2].Value is LocalizedText lt ? lt.Text : list.EventFields[2].Value?.ToString() ?? "";
            foreach (var handler in _eventWatches) handler(time, severity, message);
        };
        return item;
    }

    // The session pings the server every second; a bad keep-alive means the server is gone.
    private void OnKeepAlive(ISession session, KeepAliveEventArgs e)
    {
        if (!ServiceResult.IsBad(e.Status)) return;
        Session? dead;
        lock (_gate)
        {
            if (!ReferenceEquals(_session, session)) return;
            dead = _session;
            _session = null;
        }
        dead!.KeepAlive -= OnKeepAlive;
        _ = Task.Run(() => { try { dead.Close(500); } catch { } dead.Dispose(); });
        Log?.Invoke($"[{Name}] connection lost ({e.Status}); reconnecting");
        _wasConnected = false;
        ConnectionChanged?.Invoke(this, false);
    }

    // ---------- Services on the current session ----------

    private (Session Session, ushort Ns) Current()
    {
        lock (_gate)
        {
            if (_session is not { Connected: true } s) throw new ServiceResultException(StatusCodes.BadNotConnected, $"{Name} is offline");
            return (s, _ns);
        }
    }

    public DataValueCollection Read(params string[] paths)
    {
        var (session, ns) = Current();
        var nodes = new ReadValueIdCollection(paths.Select(p => new ReadValueId { NodeId = new NodeId(p, ns), AttributeId = Attributes.Value }));
        session.Read(null, 0, TimestampsToReturn.Source, nodes, out DataValueCollection values, out _);
        return values;
    }

    public StatusCode Write(string path, object value)
    {
        var (session, ns) = Current();
        var write = new WriteValue { NodeId = new NodeId(path, ns), AttributeId = Attributes.Value, Value = new DataValue(new Variant(value)) };
        session.Write(null, new WriteValueCollection { write }, out StatusCodeCollection results, out _);
        return results[0];
    }

    public IList<object> Call(string objectPath, string methodPath, params object[] args)
    {
        var (session, ns) = Current();
        return session.Call(new NodeId(objectPath, ns), new NodeId(methodPath, ns), args);
    }

    public void Dispose()
    {
        _stop.Cancel();
        Session? s;
        lock (_gate) { s = _session; _session = null; }
        if (s is null) return;
        s.KeepAlive -= OnKeepAlive;
        try { s.Close(500); } catch { /* the server may already be gone */ }
        s.Dispose();
    }

    private static string Short(Exception ex) =>
        ex is ServiceResultException sre ? (StatusCodes.GetBrowseName(sre.StatusCode) is { Length: > 0 } n ? n : $"0x{sre.StatusCode:X8}") : ex.Message;
}

/// <summary>One client application configuration (and certificate) per application name, created once.</summary>
public static class ClientConfig
{
    private static readonly Dictionary<string, Task<ApplicationConfiguration>> Configs = new();

    public static Task<ApplicationConfiguration> GetAsync(string appName)
    {
        lock (Configs)
        {
            if (!Configs.TryGetValue(appName, out var task)) Configs[appName] = task = CreateAsync(appName);
            return task;
        }
    }

    private static async Task<ApplicationConfiguration> CreateAsync(string appName)
    {
        string pki = Path.Combine(AppContext.BaseDirectory, "pki", "client");
        string id = appName.Replace(" ", "");
        var config = new ApplicationConfiguration
        {
            ApplicationName = appName,
            ApplicationUri = Utils.Format("urn:{0}:{1}", System.Net.Dns.GetHostName(), id),
            ApplicationType = ApplicationType.Client,
            SecurityConfiguration = new SecurityConfiguration
            {
                ApplicationCertificate = new CertificateIdentifier
                {
                    StoreType = CertificateStoreType.Directory,
                    StorePath = Path.Combine(pki, "own"),
                    SubjectName = $"CN={id}, O=TNG Demo"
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
        var application = new ApplicationInstance { ApplicationName = appName, ApplicationType = ApplicationType.Client, ApplicationConfiguration = config };
        await application.CheckApplicationInstanceCertificate(false, 2048);
        return config;
    }
}
