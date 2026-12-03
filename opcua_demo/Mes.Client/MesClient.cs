using System.Collections.Concurrent;
using System.Text.Json;
using Opc.Ua;
using OpcUa.Client;

namespace Mes.Client;

/// <summary>How the EAP reaches the machines.</summary>
public enum LinkMode
{
    /// <summary>One OPC UA session per machine server (ports 4841 - 4848).</summary>
    Direct,
    /// <summary>One OPC UA session to the gateway (port 4840), which gathers the eight machines.</summary>
    Gateway
}

/// <summary>
/// EAP / MES client for the SMT line. The EAP keeps the links to the machines; the MES only sees messages.
///
///   OPC UA links (Direct: 8 · Gateway: 1)   EAP worker                        MES worker
///   Seq changed ──► TriggerQueue ──► read Serial/Result/Value ──► MessageQueue ──► SQLite + CFX log
///                                    (build CFX-style message)                     interlock rule
///
/// Every link reconnects by itself. Each machine is addressed by its own node paths:
/// "Reflow.PeakTemp" on the machine server, "Line1.Reflow.PeakTemp" on the gateway.
/// All events are raised on background threads.
/// </summary>
public sealed class MesClient
{
    public const string GatewayUrl = "opc.tcp://localhost:4840/SmtLine";
    private const string MachineNs = "urn:tng:smtline", GatewayNs = "urn:tng:smtline:gateway";
    private const string AppName = "EAP OPC UA Client";
    private const int InterlockConsecutiveNg = 3;

    /// <summary>The EAP's own list of machines: name, server port, measurement tag.</summary>
    public static readonly (string Name, int Port, string Measurement)[] Machines =
    {
        ("Printer", 4841, "AlignOffset"), ("SPI", 4842, "SolderVolume"), ("Mounter", 4843, "PickErrors"), ("Reflow", 4844, "PeakTemp"),
        ("AOI", 4845, "DefectCode"), ("ICT", 4846, "FailedNets"), ("Programming", 4847, "Checksum"), ("FCT", 4848, "Current")
    };

    private sealed record Route(UaLink Link, string Object)
    {
        public string Tag(string tag) => $"{Object}.{tag}";
    }

    private readonly List<UaLink> _links = new();
    private readonly Dictionary<string, Route> _route = new();
    private readonly ConcurrentDictionary<string, int> _lastSeq = new();
    private BlockingCollection<string>? _triggerQueue;
    private BlockingCollection<CfxMessage>? _messageQueue;
    private Task? _eapWorker, _mesWorker;
    private MesDatabase? _db;
    private StreamWriter? _cfxLog;
    private int _consecutiveAoiNg;

    public string DbPath { get; } = Path.Combine(AppContext.BaseDirectory, "mes.db");
    public string CfxLogPath { get; } = Path.Combine(AppContext.BaseDirectory, "cfx_messages.jsonl");

    /// <summary>MES rule: reset a machine alarm by itself 3 s after it appears.</summary>
    public bool AutoResetAlarm { get; set; } = true;

    /// <summary>MES rule: hold the line for 5 s after 3 AOI NG boards in a row.</summary>
    public bool InterlockEnabled { get; set; } = true;

    public LinkMode Mode { get; private set; }
    public bool IsConnected => _links.Count > 0;
    public string SecurityText => _links.FirstOrDefault(l => l.IsConnected)?.SecurityText ?? "-";
    public string UserText => _links.FirstOrDefault(l => l.IsConnected)?.UserText ?? "-";

    /// <summary>OPC UA events from the machines (or passed on by the gateway): time, severity, message.</summary>
    public event Action<DateTime, ushort, string>? EventReceived;
    public event Action<string>? Log;
    /// <summary>The EAP worker built a message from the machine data (before the MES has it).</summary>
    public event Action<CfxMessage>? MessageCollected;
    /// <summary>The MES worker stored a message (SQL + CFX log).</summary>
    public event Action<CfxMessage>? MessageProcessed;
    /// <summary>A machine tag changed: machine, tag (Status, Recipe, Alarm.Active, Online, ...), value.</summary>
    public event Action<string, string, object?>? TagChanged;
    /// <summary>A link went up or down: link name (a machine, or "Gateway"), connected.</summary>
    public event Action<string, bool>? LinkChanged;

    // ---------- Connect / disconnect ----------

    /// <summary>
    /// Starts the links. The EAP logs in as the operator over SignAndEncrypt, because it sends commands.
    /// Returns after the first connection attempt; links that failed keep retrying in the background.
    /// </summary>
    public async Task ConnectAsync(LinkMode mode)
    {
        if (IsConnected) return;
        Mode = mode;

        _db = new MesDatabase(DbPath, recreate: true);
        _cfxLog = new StreamWriter(CfxLogPath, append: false);
        _triggerQueue = new BlockingCollection<string>();
        _messageQueue = new BlockingCollection<CfxMessage>();
        _consecutiveAoiNg = 0;
        _lastSeq.Clear();
        _eapWorker = Task.Run(EapWorkerLoop);
        _mesWorker = Task.Run(MesWorkerLoop);

        if (mode == LinkMode.Direct)
        {
            foreach (var (name, port, _) in Machines)
            {
                var link = new UaLink(name, $"opc.tcp://localhost:{port}/{name}", MachineNs, AppName);
                _links.Add(link);
                _route[name] = new Route(link, name);
            }
        }
        else
        {
            var link = new UaLink("Gateway", GatewayUrl, GatewayNs, AppName);
            _links.Add(link);
            foreach (var (name, _, _) in Machines) _route[name] = new Route(link, $"Line1.{name}");
        }

        foreach (var (name, _, _) in Machines)
        {
            Route r = _route[name];
            r.Link.Watch(r.Tag("Seq"), dv => OnSeq(name, dv));
            var tags = new List<string> { "Status", "Recipe", "Alarm.Active", "Alarm.Message" };
            if (name == "Printer") tags.Add("TaktTime");
            if (name == "FCT") { tags.Add("Counter.OK"); tags.Add("Counter.NG"); }
            if (mode == LinkMode.Gateway) tags.Add("Online");
            foreach (string tag in tags) r.Link.Watch(r.Tag(tag), dv => OnTag(name, tag, dv));
        }
        foreach (UaLink link in _links)
        {
            link.WatchEvents((time, severity, message) => EventReceived?.Invoke(time, severity, message));
            link.Log += text => Log?.Invoke(text);
            link.ConnectionChanged += (l, up) => LinkChanged?.Invoke(l.Name, up);
        }

        Log?.Invoke(mode == LinkMode.Direct
            ? $"[1] Direct: {Machines.Length} links, one per machine server (:4841 - :4848)"
            : $"[1] Gateway: 1 link to {GatewayUrl}");
        await Task.WhenAll(_links.Select(l => l.StartAsync()));
        Log?.Invoke($"[2] Subscribed per machine: Seq (trigger) + Status, Recipe, Alarm{(mode == LinkMode.Gateway ? ", Online" : "")}; Printer TaktTime; FCT counters; events");
    }

    public void Disconnect()
    {
        if (!IsConnected) return;
        foreach (UaLink link in _links) link.Dispose();
        _links.Clear();
        _route.Clear();

        _triggerQueue?.CompleteAdding();
        _eapWorker?.Wait(3000);
        _messageQueue?.CompleteAdding();
        _mesWorker?.Wait(3000);

        _cfxLog?.Dispose();
        _cfxLog = null;
        _db?.Dispose();
        _db = null;
        Log?.Invoke("Disconnected");
    }

    // ---------- Commands to the machines (OPC UA Write / Call) ----------

    public void StartLine() { foreach (var m in Machines) CallMachine(m.Name, "Start"); }
    public void StopLine() { foreach (var m in Machines) CallMachine(m.Name, "Stop"); }
    public void ResetAlarm() { foreach (var m in Machines) CallMachine(m.Name, "ResetAlarm"); }

    /// <summary>Calls Start / Stop / ResetAlarm on one machine (through the gateway in Gateway mode).</summary>
    public StatusCode CallMachine(string machine, string method)
    {
        Route r = _route[machine];
        try
        {
            r.Link.Call(r.Object, r.Tag(method));
            Log?.Invoke($"[3] Call {r.Tag(method)}() -> Good");
            return StatusCodes.Good;
        }
        catch (ServiceResultException ex)
        {
            Log?.Invoke($"[3] Call {r.Tag(method)}() -> {Name(ex.StatusCode)}");
            return ex.StatusCode;
        }
    }

    /// <summary>Loads the recipe into every machine; returns a one-line summary.</summary>
    public string LoadRecipe(string recipe)
    {
        int ok = 0;
        foreach (var (name, _, _) in Machines)
        {
            Route r = _route[name];
            try
            {
                IList<object> outputs = r.Link.Call(r.Object, r.Tag("LoadRecipe"), recipe);
                if (outputs[0] is true) ok++;
                Log?.Invoke($"[3] Call {r.Tag("LoadRecipe")}(\"{recipe}\") -> Loaded {outputs[0]}, previous {outputs[1]}");
            }
            catch (ServiceResultException ex)
            {
                Log?.Invoke($"[3] Call {r.Tag("LoadRecipe")}(\"{recipe}\") -> {Name(ex.StatusCode)}");
            }
        }
        return $"{recipe} loaded on {ok}/{Machines.Length} machines";
    }

    /// <summary>The AUTO feed interval is a Printer setting.</summary>
    public StatusCode WriteTakt(double seconds)
    {
        Route r = _route["Printer"];
        try
        {
            StatusCode sc = r.Link.Write(r.Tag("TaktTime"), seconds);
            Log?.Invoke($"[3] Write {r.Tag("TaktTime")} = {seconds} -> {sc}");
            return sc;
        }
        catch (ServiceResultException ex)
        {
            Log?.Invoke($"[3] Write {r.Tag("TaktTime")} -> {Name(ex.StatusCode)}");
            return ex.StatusCode;
        }
    }

    public MesReport? GetReport() => _db?.GetReport();

    private static string Name(uint code) => StatusCodes.GetBrowseName(code) is { Length: > 0 } n ? n : $"0x{code:X8}";

    // ---------- Publish threads: keep it short, just hand off ----------

    // Seq is the trigger. After a (re)connect the first value only sets the baseline; a jump of more
    // than one means results were produced while the link was down: only the latest can still be read.
    private void OnSeq(string machine, DataValue dv)
    {
        if (dv.Value is not int seq || StatusCode.IsBad(dv.StatusCode)) return;
        if (!_lastSeq.TryGetValue(machine, out int last)) { _lastSeq[machine] = seq; return; }
        if (seq <= last) return;
        if (seq > last + 1) Log?.Invoke($"EAP: {machine} missed {seq - last - 1} result(s) while offline; only the latest is still readable");
        _lastSeq[machine] = seq;
        _triggerQueue?.Add(machine);
    }

    private void OnTag(string machine, string tag, DataValue dv)
    {
        object? value = StatusCode.IsBad(dv.StatusCode) && tag != "Online" ? null : dv.Value;
        TagChanged?.Invoke(machine, tag, value);

        if (tag == "Alarm.Active" && value is true && AutoResetAlarm)
        {
            Log?.Invoke($"MES rule: {machine} alarm -> reset and restart it in 3 s");
            _ = Task.Run(async () =>
            {
                await Task.Delay(3000);
                if (!IsConnected) return;
                CallMachine(machine, "ResetAlarm");
                CallMachine(machine, "Start");
            });
        }
    }

    // ---------- EAP worker: trigger -> read data -> CFX-style message ----------

    private void EapWorkerLoop()
    {
        var measurementOf = Machines.ToDictionary(m => m.Name, m => m.Measurement);

        foreach (string machine in _triggerQueue!.GetConsumingEnumerable())
        {
            try
            {
                Route r = _route[machine];
                string measurement = measurementOf[machine];
                DataValueCollection values = r.Link.Read(r.Tag("SerialNumber"), r.Tag("Result"), r.Tag(measurement));
                if (values.Any(v => StatusCode.IsBad(v.StatusCode)))
                {
                    Log?.Invoke($"EAP read {machine}: {values.First(v => StatusCode.IsBad(v.StatusCode)).StatusCode}, skipped");
                    continue;
                }

                var msg = new CfxMessage(
                    MessageName: "CFX.Production.Processing.UnitsProcessed",
                    Source: $"Line1.{machine}",
                    Serial: values[0].Value?.ToString() ?? "",
                    Result: values[1].Value?.ToString() ?? "",
                    Measurement: measurement,
                    Value: values[2].Value?.ToString() ?? "",
                    TimeStamp: values[0].SourceTimestamp);
                MessageCollected?.Invoke(msg);
                _messageQueue!.Add(msg);
            }
            catch (Exception ex)
            {
                Log?.Invoke($"EAP read failed ({machine}): {ex.Message}");
            }
        }
    }

    // ---------- MES worker: persist, log, interlock ----------

    private void MesWorkerLoop()
    {
        foreach (CfxMessage msg in _messageQueue!.GetConsumingEnumerable())
        {
            try
            {
                _cfxLog!.WriteLine(JsonSerializer.Serialize(msg));
                _cfxLog.Flush();
                _db!.Save(msg);
                MessageProcessed?.Invoke(msg);

                if (msg.Station == "FCT")
                    Log?.Invoke($"MES board {msg.Serial} closed: {msg.Result} (saved to SQL)");
                if (msg.Station != "AOI") continue;

                _consecutiveAoiNg = msg.Result == "FAIL" ? _consecutiveAoiNg + 1 : 0;
                if (InterlockEnabled && _consecutiveAoiNg >= InterlockConsecutiveNg)
                {
                    _consecutiveAoiNg = 0;
                    Log?.Invoke($"MES INTERLOCK: {InterlockConsecutiveNg} AOI NG in a row -> line held for 5 s");
                    StopLine();
                    _ = Task.Run(async () =>
                    {
                        await Task.Delay(5000);
                        if (IsConnected) StartLine();
                    });
                }
            }
            catch (Exception ex)
            {
                Log?.Invoke($"MES save failed ({msg.Serial}): {ex.Message}");
            }
        }
    }
}

/// <summary>
/// Message shaped after IPC-CFX "UnitsProcessed" (the SMT industry's machine-to-MES standard).
/// Real CFX sends JSON like this over AMQP (a message broker); here it goes through an in-process queue.
/// </summary>
public sealed record CfxMessage(
    string MessageName, string Source, string Serial, string Result,
    string Measurement, string Value, DateTime TimeStamp)
{
    [System.Text.Json.Serialization.JsonIgnore]
    public string Station => Source.Split('.')[1];
}
