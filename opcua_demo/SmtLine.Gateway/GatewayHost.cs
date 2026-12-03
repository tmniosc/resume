using SmtLine.Server;

namespace SmtLine.Gateway;

/// <summary>Runs the optional gateway server at opc.tcp://localhost:4840/SmtLine.</summary>
public sealed class GatewayHost
{
    private DemoServer? _server;

    public event Action<string>? Log;

    public bool IsRunning => _server is not null;
    public int SessionCount => _server?.SessionCount ?? 0;
    public int MachinesOnline => (_server?.NodeManager as GatewayNodeManager)?.OnlineCount ?? 0;
    public bool IsLinked(int station) => (_server?.NodeManager as GatewayNodeManager)?.IsLinked(station) ?? false;

    public async Task StartAsync()
    {
        if (_server is not null) return;
        _server = await DemoServer.StartAsync("Gateway", LineLayout.GatewayUrl, "SMT Line Gateway",
            (server, config) => new GatewayNodeManager(server, config, text => Log?.Invoke(text)),
            text => Log?.Invoke(text));
        Log?.Invoke($"[Gateway] server online at {LineLayout.GatewayUrl}, linking the 8 machine servers");
    }

    public void Stop()
    {
        if (_server is not { } server) return;
        _server = null;
        (server.NodeManager as GatewayNodeManager)?.StopLinks();
        server.Stop();
        server.Dispose();
        Log?.Invoke("[Gateway] server offline");
    }
}
