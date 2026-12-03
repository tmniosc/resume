using Opc.Ua;

namespace SmtLine.Server;

/// <summary>One machine of the line: its OPC UA server port and what it measures.</summary>
public sealed record StationInfo(
    int Index, string Name, int Port, string Measurement, string MeasurementLabel,
    NodeId DataType, object Initial, double CycleSeconds)
{
    public string EndpointUrl => $"opc.tcp://localhost:{Port}/{Name}";
}

/// <summary>
/// The line: eight machines, each with its own OPC UA server (as on a real shop floor,
/// where every machine has its own PC or PLC), plus an optional gateway that gathers them.
/// </summary>
public static class LineLayout
{
    /// <summary>Namespace of every machine server; node ids look like "Reflow.PeakTemp".</summary>
    public const string NamespaceUri = "urn:tng:smtline";

    /// <summary>Namespace of the gateway; node ids look like "Line1.Reflow.PeakTemp".</summary>
    public const string GatewayNamespaceUri = "urn:tng:smtline:gateway";
    public const string GatewayUrl = "opc.tcp://localhost:4840/SmtLine";

    public const string OperatorUser = "operator";
    public const string OperatorPassword = "operator123";   // demo credentials

    public static readonly StationInfo[] Stations =
    {
        new(0, "Printer",     4841, "AlignOffset",  "Align offset (um)", DataTypeIds.Double, 0.0, 1.5),
        new(1, "SPI",         4842, "SolderVolume", "Solder volume (%)", DataTypeIds.Double, 0.0, 1.0),
        new(2, "Mounter",     4843, "PickErrors",   "Pick errors",       DataTypeIds.Int32,  0,   2.5),
        new(3, "Reflow",      4844, "PeakTemp",     "Peak temp (degC)",  DataTypeIds.Double, 0.0, 3.0),
        new(4, "AOI",         4845, "DefectCode",   "Defect code",       DataTypeIds.String, "",  1.0),
        new(5, "ICT",         4846, "FailedNets",   "Failed nets",       DataTypeIds.Int32,  0,   1.5),
        new(6, "Programming", 4847, "Checksum",     "Checksum",          DataTypeIds.String, "",  2.0),
        new(7, "FCT",         4848, "Current",      "Current (mA)",      DataTypeIds.Double, 0.0, 2.0),
    };

    /// <summary>Recipe -> loader takt (seconds between boards in AUTO feed).</summary>
    public static readonly IReadOnlyDictionary<string, double> Recipes = new Dictionary<string, double>
    {
        ["MODEL_A"] = 2.0,
        ["MODEL_B"] = 3.0,
        ["MODEL_C"] = 1.5,
    };
}
