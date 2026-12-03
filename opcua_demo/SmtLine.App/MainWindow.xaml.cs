using System.ComponentModel;
using System.Windows;
using SmtLine.App.ViewModels;

namespace SmtLine.App;

public partial class MainWindow : Window
{
    private readonly MainViewModel _vm = new();

    public MainWindow()
    {
        InitializeComponent();
        DataContext = _vm;
        Loaded += OnLoaded;
    }

    // "--autostart": start the machines and the gateway, connect the EAP (Direct), feed AUTO, start the line,
    // and connect the OPC UA browser to the gateway, without clicks.
    private async void OnLoaded(object sender, RoutedEventArgs e)
    {
        if (!Environment.GetCommandLineArgs().Contains("--autostart")) return;
        await _vm.Server.StartAsync();
        _vm.Server.IsAuto = true;             // the line starts in MANUAL; autostart runs it on takt
        await _vm.Client.ConnectAsync();
        _vm.Client.StartLineCommand.Execute(null);
        await _vm.Browser.ConnectAsync("operator123");
    }

    protected override void OnClosing(CancelEventArgs e)
    {
        _vm.Shutdown();
        base.OnClosing(e);
    }
}
