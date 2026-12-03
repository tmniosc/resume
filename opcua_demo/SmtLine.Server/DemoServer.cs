using Opc.Ua;
using Opc.Ua.Configuration;
using Opc.Ua.Server;

namespace SmtLine.Server;

/// <summary>
/// One OPC UA server (a machine, or the gateway). StandardServer handles sessions, security and
/// services; we plug in one node manager and check the user at login.
/// </summary>
public sealed class DemoServer : StandardServer
{
    private readonly string _product;
    private readonly Func<IServerInternal, ApplicationConfiguration, CustomNodeManager2> _createNodeManager;
    private readonly Action<string> _log;

    public DemoServer(string product, Func<IServerInternal, ApplicationConfiguration, CustomNodeManager2> createNodeManager, Action<string> log)
    {
        _product = product;
        _createNodeManager = createNodeManager;
        _log = log;
    }

    public CustomNodeManager2? NodeManager { get; private set; }

    public int SessionCount => CurrentInstance?.SessionManager?.GetSessions()?.Count ?? 0;

    protected override MasterNodeManager CreateMasterNodeManager(IServerInternal server, ApplicationConfiguration configuration)
    {
        NodeManager = _createNodeManager(server, configuration);
        return new MasterNodeManager(server, configuration, null, new INodeManager[] { NodeManager });
    }

    protected override void OnServerStarted(IServerInternal server)
    {
        base.OnServerStarted(server);
        server.SessionManager.ImpersonateUser += (session, args) => OnImpersonateUser(args);
    }

    /// <summary>Called on ActivateSession: anonymous may read; the operator may also write and call.</summary>
    private void OnImpersonateUser(ImpersonateEventArgs args)
    {
        switch (args.NewIdentity)
        {
            case UserNameIdentityToken token:
                if (token.UserName == LineLayout.OperatorUser && token.DecryptedPassword == LineLayout.OperatorPassword)
                {
                    args.Identity = new UserIdentity(token);
                    _log($"[{_product}] [LOGIN] {token.UserName}");
                    return;
                }
                _log($"[{_product}] [LOGIN] rejected user '{token.UserName}'");
                throw ServiceResultException.Create(StatusCodes.BadUserAccessDenied, "Invalid user name or password");
            case AnonymousIdentityToken:
            case null:
                args.Identity = new UserIdentity();
                _log($"[{_product}] [LOGIN] anonymous (read only)");
                return;
            default:
                throw ServiceResultException.Create(StatusCodes.BadIdentityTokenInvalid, "Unsupported identity token");
        }
    }

    public static bool IsOperator(ISystemContext context) =>
        context.UserIdentity is { TokenType: UserTokenType.UserName } id && id.DisplayName == LineLayout.OperatorUser;

    public static string Who(ISystemContext context) =>
        context.UserIdentity?.TokenType == UserTokenType.UserName ? context.UserIdentity.DisplayName : "anonymous";

    protected override ServerProperties LoadServerProperties() => new()
    {
        ManufacturerName = "TNG Demo",
        ProductName = _product,
        ProductUri = LineLayout.NamespaceUri,
        SoftwareVersion = Utils.GetAssemblySoftwareVersion(),
        BuildNumber = Utils.GetAssemblyBuildNumber(),
        BuildDate = Utils.GetAssemblyTimestamp()
    };

    /// <summary>
    /// Builds the configuration in code (two endpoints: None and SignAndEncrypt / Basic256Sha256;
    /// tokens Anonymous and UserName), creates the certificate on first run and starts the server.
    /// </summary>
    public static async Task<DemoServer> StartAsync(string name, string url, string product,
        Func<IServerInternal, ApplicationConfiguration, CustomNodeManager2> createNodeManager, Action<string> log)
    {
        string pki = Path.Combine(AppContext.BaseDirectory, "pki", "server");
        var config = new ApplicationConfiguration
        {
            ApplicationName = product,
            ApplicationUri = Utils.Format("urn:{0}:SmtLine:{1}", System.Net.Dns.GetHostName(), name),
            ApplicationType = ApplicationType.Server,
            SecurityConfiguration = new SecurityConfiguration
            {
                ApplicationCertificate = new CertificateIdentifier
                {
                    StoreType = CertificateStoreType.Directory,
                    StorePath = Path.Combine(pki, "own"),
                    SubjectName = $"CN=SmtLine {name}, O=TNG Demo"
                },
                TrustedIssuerCertificates = new CertificateTrustList { StoreType = CertificateStoreType.Directory, StorePath = Path.Combine(pki, "issuer") },
                TrustedPeerCertificates = new CertificateTrustList { StoreType = CertificateStoreType.Directory, StorePath = Path.Combine(pki, "trusted") },
                RejectedCertificateStore = new CertificateTrustList { StoreType = CertificateStoreType.Directory, StorePath = Path.Combine(pki, "rejected") },
                AutoAcceptUntrustedCertificates = true,
                AddAppCertToTrustedStore = true
            },
            TransportConfigurations = new TransportConfigurationCollection(),
            TransportQuotas = new TransportQuotas { OperationTimeout = 15000 },
            ServerConfiguration = new ServerConfiguration
            {
                BaseAddresses = { url },
                // the SDK waits 5 s by default before shutting down (it tells clients first); not needed here
                ShutdownDelay = 0,
                SecurityPolicies =
                {
                    new ServerSecurityPolicy { SecurityMode = MessageSecurityMode.None, SecurityPolicyUri = SecurityPolicies.None },
                    new ServerSecurityPolicy { SecurityMode = MessageSecurityMode.SignAndEncrypt, SecurityPolicyUri = SecurityPolicies.Basic256Sha256 }
                },
                UserTokenPolicies =
                {
                    new UserTokenPolicy(UserTokenType.Anonymous),
                    // the password is encrypted with Basic256Sha256 even on the None endpoint
                    new UserTokenPolicy(UserTokenType.UserName) { SecurityPolicyUri = SecurityPolicies.Basic256Sha256 }
                }
            },
            TraceConfiguration = new TraceConfiguration()
        };
        await config.Validate(ApplicationType.Server);

        var application = new ApplicationInstance
        {
            ApplicationName = product,
            ApplicationType = ApplicationType.Server,
            ApplicationConfiguration = config
        };
        if (!await application.CheckApplicationInstanceCertificate(false, 2048))
        {
            throw new InvalidOperationException($"{product}: application certificate is invalid.");
        }

        var server = new DemoServer(product, createNodeManager, log);
        await application.Start(server);
        return server;
    }
}
