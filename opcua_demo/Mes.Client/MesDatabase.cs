using Microsoft.Data.Sqlite;

namespace Mes.Client;

/// <summary>
/// Minimal MES traceability database (SQLite, same SQL as SQL Server for these queries).
///
///   Board          one row per serial number: final result and defect code
///   StationResult  one row per board per station: full process history
///
/// Written by the MES worker thread and read by the screen, so every call takes one lock.
/// </summary>
internal sealed class MesDatabase : IDisposable
{
    private readonly SqliteConnection _cn;
    private readonly object _gate = new();

    public MesDatabase(string path, bool recreate)
    {
        if (recreate && File.Exists(path))
        {
            SqliteConnection.ClearAllPools();
            File.Delete(path);
        }

        _cn = new SqliteConnection($"Data Source={path}");
        _cn.Open();
        Execute("""
            CREATE TABLE IF NOT EXISTS Board (
                Serial      TEXT PRIMARY KEY,
                FinalResult TEXT,
                DefectCode  TEXT
            );
            CREATE TABLE IF NOT EXISTS StationResult (
                Id          INTEGER PRIMARY KEY AUTOINCREMENT,
                Serial      TEXT NOT NULL,
                Station     TEXT NOT NULL,
                Result      TEXT NOT NULL,
                Measurement TEXT,
                Value       TEXT,
                Time        TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS IX_StationResult_Serial ON StationResult(Serial);
            """);
    }

    public void Save(CfxMessage msg)
    {
        string station = msg.Station;
        lock (_gate)
        {
            using var tx = _cn.BeginTransaction();

            Execute("INSERT INTO Board (Serial) VALUES (@s) ON CONFLICT(Serial) DO NOTHING;", tx, ("@s", msg.Serial));
            Execute("""
                INSERT INTO StationResult (Serial, Station, Result, Measurement, Value, Time)
                VALUES (@s, @st, @r, @m, @v, @t);
                """, tx,
                ("@s", msg.Serial), ("@st", station), ("@r", msg.Result),
                ("@m", msg.Measurement), ("@v", msg.Value), ("@t", msg.TimeStamp.ToString("O")));

            // The first failing station names the board's defect.
            if (msg.Result == "FAIL")
            {
                Execute("UPDATE Board SET DefectCode = @d WHERE Serial = @s AND DefectCode IS NULL;", tx,
                    ("@d", DefectCode(station, msg.Value)), ("@s", msg.Serial));
            }

            // FCT is the last station: its result is the board's final result.
            if (station == "FCT")
            {
                Execute("UPDATE Board SET FinalResult = @r WHERE Serial = @s;", tx, ("@r", msg.Result), ("@s", msg.Serial));
            }

            tx.Commit();
        }
    }

    private static string DefectCode(string station, string value) => station switch
    {
        "Printer" => "PRINT_OFFSET",
        "SPI" => "INSUFFICIENT_SOLDER",
        "Mounter" => "MISSING_COMPONENT",
        "Reflow" => "OVERHEAT",
        "AOI" => value,
        "ICT" => "OPEN_SHORT",
        "Programming" => "FIRMWARE_VERIFY",
        "FCT" => "FCT_OVERCURRENT",
        _ => value
    };

    public MesReport GetReport()
    {
        lock (_gate)
        {
            long total = 0, pass = 0;
            Query("""
                SELECT COUNT(*),
                       SUM(CASE WHEN FinalResult = 'PASS' THEN 1 ELSE 0 END)
                FROM Board WHERE FinalResult IS NOT NULL;
                """, r => { total = r.GetInt64(0); pass = r.IsDBNull(1) ? 0 : r.GetInt64(1); });

            var stations = new List<StationStat>();
            Query("""
                SELECT Station, COUNT(*) AS Processed,
                       SUM(CASE WHEN Result = 'FAIL' THEN 1 ELSE 0 END) AS Fail
                FROM StationResult
                GROUP BY Station
                ORDER BY CASE Station WHEN 'Printer' THEN 1 WHEN 'SPI' THEN 2 WHEN 'Mounter' THEN 3 WHEN 'Reflow' THEN 4
                                      WHEN 'AOI' THEN 5 WHEN 'ICT' THEN 6 WHEN 'Programming' THEN 7 ELSE 8 END;
                """, r => stations.Add(new StationStat(r.GetString(0), r.GetInt64(1), r.GetInt64(2))));

            var defects = new List<DefectStat>();
            Query("""
                SELECT DefectCode, COUNT(*) FROM Board
                WHERE FinalResult = 'FAIL'
                GROUP BY DefectCode ORDER BY COUNT(*) DESC;
                """, r => defects.Add(new DefectStat(r.GetString(0), r.GetInt64(1))));

            // Traceability: full route of the latest NG board.
            string? ngSerial = null;
            Query("SELECT Serial FROM Board WHERE FinalResult = 'FAIL' ORDER BY Serial DESC LIMIT 1;", r => ngSerial = r.GetString(0));
            var trace = new List<TraceStep>();
            if (ngSerial is not null)
            {
                Query("""
                    SELECT Station, Result, Measurement, Value FROM StationResult
                    WHERE Serial = @s ORDER BY Id;
                    """, r => trace.Add(new TraceStep(r.GetString(0), r.GetString(1), r.GetString(2), r.GetString(3))),
                    ("@s", ngSerial));
            }

            double yield = total == 0 ? 0 : 100.0 * pass / total;
            return new MesReport(total, pass, yield, stations, defects, ngSerial, trace);
        }
    }

    private void Execute(string sql, SqliteTransaction? tx = null, params (string Name, object Value)[] parameters)
    {
        using var cmd = _cn.CreateCommand();
        cmd.CommandText = sql;
        cmd.Transaction = tx;
        foreach (var (name, value) in parameters) cmd.Parameters.AddWithValue(name, value);
        cmd.ExecuteNonQuery();
    }

    private void Query(string sql, Action<SqliteDataReader> onRow, params (string Name, object Value)[] parameters)
    {
        using var cmd = _cn.CreateCommand();
        cmd.CommandText = sql;
        foreach (var (name, value) in parameters) cmd.Parameters.AddWithValue(name, value);
        using var r = cmd.ExecuteReader();
        while (r.Read()) onRow(r);
    }

    public void Dispose()
    {
        lock (_gate) _cn.Dispose();
    }
}

public sealed record StationStat(string Station, long Processed, long Fail);
public sealed record DefectStat(string DefectCode, long Count);
public sealed record TraceStep(string Station, string Result, string Measurement, string Value);

public sealed record MesReport(
    long Total, long Pass, double Yield,
    IReadOnlyList<StationStat> Stations,
    IReadOnlyList<DefectStat> Defects,
    string? TraceSerial,
    IReadOnlyList<TraceStep> Trace)
{
    public long Fail => Total - Pass;
}
