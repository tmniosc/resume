namespace SmtLine.Server;

/// <summary>
/// Runs the line: the simulator plus one OPC UA server per machine (ports 4841 - 4848).
/// A machine's server can be taken offline and back, like a network cable pulled out:
/// the machine keeps working, only its data stops reaching the EAP.
/// </summary>
public sealed class SmtLineHost
{
    private readonly DemoServer?[] _servers = new DemoServer?[LineLayout.Stations.Length];

    public LineSimulator? Sim { get; private set; }

    /// <summary>Server-side log lines. Raised on worker threads.</summary>
    public event Action<string>? Log;

    public bool IsRunning => Sim is not null;
    public bool IsOnline(int station) => _servers[station] is not null;
    public int SessionCount(int station) => _servers[station]?.SessionCount ?? 0;
    public int TotalSessions => _servers.Sum(s => s?.SessionCount ?? 0);

    public async Task StartAsync()
    {
        if (Sim is not null) return;
        Sim = new LineSimulator();
        Sim.Log += text => Log?.Invoke(text);
        for (int i = 0; i < _servers.Length; i++) await StartStationAsync(i);
        Log?.Invoke("Line1: Printer -> SPI -> Mounter -> Reflow -> AOI -> ICT -> Programming -> FCT, one OPC UA server per machine");
    }

    public async Task StartStationAsync(int i)
    {
        if (_servers[i] is not null || Sim is not { } sim) return;
        StationInfo s = LineLayout.Stations[i];
        _servers[i] = await DemoServer.StartAsync(s.Name, s.EndpointUrl, $"SMT {s.Name}",
            (server, config) => new StationNodeManager(server, config, s, sim, text => Log?.Invoke(text)),
            text => Log?.Invoke(text));
        Log?.Invoke($"[{s.Name}] server online at {s.EndpointUrl}");
    }

    public void StopStation(int i)
    {
        if (_servers[i] is not { } server) return;
        _servers[i] = null;
        server.Stop();
        server.Dispose();
        Log?.Invoke($"[{LineLayout.Stations[i].Name}] server offline (the machine keeps running)");
    }

    /// <summary>All variables of all machine servers, read straight from their memory.</summary>
    public IReadOnlyList<TagSnapshot> GetTags() =>
        _servers.Where(s => s?.NodeManager is StationNodeManager)
                .SelectMany(s => ((StationNodeManager)s!.NodeManager!).Snapshot())
                .ToList();

    public void Stop()
    {
        // each server closes its sessions on Stop; doing the eight at once keeps the wait short
        Parallel.For(0, _servers.Length, StopStation);
        Sim?.Dispose();
        Sim = null;
        Log?.Invoke("Line stopped");
    }
}
