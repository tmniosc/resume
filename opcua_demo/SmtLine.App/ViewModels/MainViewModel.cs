namespace SmtLine.App.ViewModels;

public sealed class MainViewModel : ObservableObject
{
    public MainViewModel()
    {
        // The EAP option decides whether the line has a gateway: Gateway runs it, Direct has none.
        Server.UseGateway(Client.IsGatewayMode);
        Client.PropertyChanged += (_, e) =>
        {
            if (e.PropertyName == nameof(ClientViewModel.ModeIndex)) Server.UseGateway(Client.IsGatewayMode);
        };
    }

    public ServerViewModel Server { get; } = new();
    public ClientViewModel Client { get; } = new();
    public BrowserViewModel Browser { get; } = new();

    public void Shutdown()
    {
        Browser.Shutdown();
        Client.Shutdown();
        Server.Stop();
    }
}
