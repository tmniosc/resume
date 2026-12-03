using Opc.Ua;

namespace SmtLine.Server;

/// <summary>What one machine shows on its OPC UA server right now.</summary>
public sealed record StationSnapshot(
    string Status, bool AlarmActive, string AlarmMessage, string Recipe,
    string Serial, string Result, object Value, int Seq, DateTime ValueTime);

/// <summary>
/// The board sitting in one station: serial (null when empty), state EMPTY / PROCESSING / PASS / FAIL,
/// cycle progress 0..1, and the measured value once the station has finished it.
/// </summary>
public sealed record SlotInfo(string? Serial, string State, double Progress, string Value);

/// <summary>
/// The physical line, without any OPC UA: eight machines in a row, boards moving through them.
/// Each machine's OPC UA server (<see cref="StationNodeManager"/>) shows one machine of it.
///
///   loader buffer (5) -> Printer -> SPI -> Mounter -> Reflow -> AOI -> ICT -> Programming -> FCT -> out
///
/// Every machine has its own state: STOPPED, RUNNING or ALARM. A machine works on a board only
/// while it is RUNNING; a finished board waits a short transfer time, then moves on when the next
/// machine is free and running. A Reflow alarm stops only the Reflow: the machines before it fill up.
///
/// Board feed at the head of the line (simulator only, no OPC UA tag):
///   MANUAL  the operator puts PCBs into the loader buffer by hand;
///   AUTO    the program does it for him, one board every TaktTime (a setting of the Printer).
/// Loading a board, or switching to AUTO, starts the stopped machines, as the operator would.
/// </summary>
public sealed class LineSimulator : IDisposable
{
    public const int BufferCapacity = 5;
    private const double TickSeconds = 0.25;
    private const double TransferSeconds = 0.75;
    private const ushort High = 900, Medium = 500, Low = 100;

    private sealed class Board
    {
        public required string Serial { get; init; }
        public string? FirstDefect { get; set; }
        public bool Done { get; set; }          // the station it sits in has finished it
        public double Busy { get; set; }        // seconds left of the station's cycle
        public double Cycle { get; set; }       // length of that cycle (0 = not started)
        public double Transfer { get; set; }    // seconds left before it may move on
    }

    private sealed class Machine
    {
        public bool Running, AlarmActive;
        public string AlarmMessage = "", Recipe = "MODEL_A", Serial = "", Result = "";
        public object Value = 0;
        public int Seq;
        public DateTime ValueTime = DateTime.UtcNow;
        public string Status => AlarmActive ? "ALARM" : Running ? "RUNNING" : "STOPPED";
    }

    private readonly object _lock = new();
    private readonly Machine[] _m;
    private readonly Board?[] _slots = new Board?[8];
    private readonly Queue<Board> _buffer = new();
    private readonly Random _rnd = new();
    private readonly Timer _timer;
    private bool _manual = true;
    private double _takt = 2.0, _elapsed;
    private int _serialNo, _ok, _ng;

    /// <summary>A machine's data or state changed (station index). Raised outside the lock.</summary>
    public event Action<int>? StationChanged;
    /// <summary>A machine reports an event: station index, severity (1-1000), message.</summary>
    public event Action<int, ushort, string>? MachineEvent;
    public event Action<string>? Log;

    public LineSimulator()
    {
        _m = LineLayout.Stations.Select(s => new Machine { Value = s.Initial }).ToArray();
        _timer = new Timer(_ => Tick(), null, 1000, (int)(TickSeconds * 1000));
    }

    public void Dispose() => _timer.Dispose();

    // ---------- What the OPC UA servers and the panel read ----------

    public StationSnapshot Get(int i)
    {
        lock (_lock)
        {
            Machine m = _m[i];
            return new StationSnapshot(m.Status, m.AlarmActive, m.AlarmMessage, m.Recipe, m.Serial, m.Result, m.Value, m.Seq, m.ValueTime);
        }
    }

    public double Takt { get { lock (_lock) return _takt; } }
    public int Ok { get { lock (_lock) return _ok; } }
    public int Ng { get { lock (_lock) return _ng; } }
    public bool IsManual { get { lock (_lock) return _manual; } }
    public int BufferCount { get { lock (_lock) return _buffer.Count; } }

    /// <summary>For the panel: ALARM if any machine is in alarm, RUNNING if all run, otherwise STOPPED.</summary>
    public string LineStatus
    {
        get
        {
            lock (_lock)
            {
                if (_m.Any(m => m.AlarmActive)) return "ALARM";
                return _m.All(m => m.Running) ? "RUNNING" : "STOPPED";
            }
        }
    }

    public string AlarmText { get { lock (_lock) return _m.FirstOrDefault(m => m.AlarmActive)?.AlarmMessage ?? ""; } }

    public IReadOnlyList<SlotInfo> Slots()
    {
        lock (_lock)
        {
            var list = new List<SlotInfo>();
            for (int i = 0; i < _slots.Length; i++)
            {
                Board? b = _slots[i];
                if (b is null) list.Add(new SlotInfo(null, "EMPTY", 0, "-"));
                else if (b.Done) list.Add(new SlotInfo(b.Serial, _m[i].Result, 1, Format(_m[i].Value)));
                else list.Add(new SlotInfo(b.Serial, "PROCESSING", b.Cycle > 0 ? 1 - b.Busy / b.Cycle : 0, "-"));
            }
            return list;
        }
    }

    private static string Format(object v) => v is double d ? d.ToString("0.#") : v.ToString() ?? "";

    // ---------- Machine commands (from each machine's OPC UA server) ----------

    public StatusCode Start(int i, string who)
    {
        string name = LineLayout.Stations[i].Name;
        lock (_lock)
        {
            if (_m[i].AlarmActive) return StatusCodes.BadInvalidState;
            _m[i].Running = true;
        }
        Done(i, Medium, $"{name}: started by {who}");
        return StatusCodes.Good;
    }

    public StatusCode Stop(int i, string who)
    {
        lock (_lock) _m[i].Running = false;
        Done(i, Medium, $"{LineLayout.Stations[i].Name}: stopped by {who}");
        return StatusCodes.Good;
    }

    public StatusCode ResetAlarm(int i, string who)
    {
        lock (_lock)
        {
            _m[i].AlarmActive = false;
            _m[i].AlarmMessage = "";
        }
        Done(i, Medium, $"{LineLayout.Stations[i].Name}: alarm reset by {who}");
        return StatusCodes.Good;
    }

    /// <summary>Loads a recipe into one machine. On the Printer it also sets the loader takt.</summary>
    public (bool Loaded, string Previous) LoadRecipe(int i, string recipe, string who)
    {
        string previous;
        lock (_lock)
        {
            previous = _m[i].Recipe;
            if (!LineLayout.Recipes.TryGetValue(recipe, out double takt)) return (false, previous);
            _m[i].Recipe = recipe;
            if (i == 0) _takt = takt;
        }
        Done(i, Medium, $"{LineLayout.Stations[i].Name}: recipe {previous} -> {recipe} by {who}");
        return (true, previous);
    }

    /// <summary>Printer setting: seconds between boards in AUTO feed (1.0 - 5.0).</summary>
    public bool SetTakt(double seconds, string who)
    {
        if (seconds < 1.0 || seconds > 5.0) return false;
        lock (_lock) _takt = seconds;
        Done(0, Low, $"Printer: TaktTime set to {seconds:F1} s by {who}");
        return true;
    }

    private void Done(int station, ushort severity, string message)
    {
        Log?.Invoke($"[{LineLayout.Stations[station].Name}] {message}");
        MachineEvent?.Invoke(station, severity, message);
        StationChanged?.Invoke(station);
    }

    // ---------- The operator at the line head (SMT LINE tab) ----------

    /// <summary>MANUAL feed: one PCB into the loader buffer. False when the buffer is full.</summary>
    public bool LoadBoard()
    {
        var started = new List<int>();
        string serial;
        lock (_lock)
        {
            if (!_manual || _buffer.Count >= BufferCapacity) return false;
            Board b = NewBoard();
            _buffer.Enqueue(b);
            serial = b.Serial;
            StartStopped(started);
            MoveBoards();
        }
        Log?.Invoke($"[PANEL] PCB {serial} loaded into the buffer");
        ReportLocalStart(started, "PCB loaded");
        return true;
    }

    public void SetManual(bool manual)
    {
        var started = new List<int>();
        lock (_lock)
        {
            if (_manual == manual) return;
            _manual = manual;
            _elapsed = _takt;   // AUTO: the first board goes in at once
            if (!manual) StartStopped(started);
        }
        Log?.Invoke($"[PANEL] Board feed -> {(manual ? "MANUAL" : "AUTO")}");
        ReportLocalStart(started, "AUTO feed on");
    }

    private void StartStopped(List<int> started)
    {
        for (int i = 0; i < _m.Length; i++)
        {
            if (_m[i].Running || _m[i].AlarmActive) continue;
            _m[i].Running = true;
            started.Add(i);
        }
    }

    private void ReportLocalStart(List<int> started, string why)
    {
        if (started.Count == 0) return;
        Log?.Invoke($"[PANEL] {started.Count} machine(s) started at the line head ({why})");
        foreach (int i in started)
        {
            MachineEvent?.Invoke(i, Low, $"{LineLayout.Stations[i].Name}: started at the line head ({why})");
            StationChanged?.Invoke(i);
        }
    }

    // ---------- Simulation ----------

    private void Tick()
    {
        var changed = new HashSet<int>();
        var events = new List<(int Station, ushort Severity, string Message)>();
        lock (_lock)
        {
            // AUTO feed: the program loads a board every TaktTime while the Printer runs.
            if (!_manual && _m[0].Running && !_m[0].AlarmActive)
            {
                _elapsed += TickSeconds;
                if (_elapsed >= _takt && _buffer.Count < BufferCapacity)
                {
                    _elapsed = 0;
                    _buffer.Enqueue(NewBoard());
                }
            }

            for (int i = 0; i < _slots.Length; i++)
            {
                if (_slots[i] is not { } b) continue;
                if (b.Done) { b.Transfer -= TickSeconds; continue; }
                if (!Works(i)) continue;   // a stopped or alarmed machine holds the board
                if (b.Cycle <= 0) { b.Cycle = LineLayout.Stations[i].CycleSeconds; b.Busy = b.Cycle; continue; }
                b.Busy -= TickSeconds;
                if (b.Busy > 0) continue;
                b.Busy = 0;
                Process(i, b, events);
                b.Done = true;
                b.Transfer = TransferSeconds;
                changed.Add(i);
            }
            MoveBoards();
        }
        foreach (var e in events) MachineEvent?.Invoke(e.Station, e.Severity, e.Message);
        foreach (int i in changed) StationChanged?.Invoke(i);
    }

    private bool Works(int i) => _m[i].Running && !_m[i].AlarmActive;

    // A finished board moves on after its transfer time, when the next machine is free and working.
    // After FCT it leaves the line. The Printer takes the next board from the loader buffer.
    private void MoveBoards()
    {
        for (int i = _slots.Length - 1; i >= 0; i--)
        {
            if (_slots[i] is not { Done: true, Transfer: <= 0 } b) continue;
            if (i == _slots.Length - 1) { _slots[i] = null; continue; }
            if (_slots[i + 1] is not null || !Works(i + 1)) continue;
            _slots[i + 1] = b;
            _slots[i] = null;
            b.Done = false;
            b.Cycle = 0;
        }
        if (_slots[0] is null && _buffer.Count > 0 && Works(0)) _slots[0] = _buffer.Dequeue();
    }

    private Board NewBoard() => new() { Serial = $"PCB{DateTime.Now:yyMMdd}{++_serialNo:D4}" };

    private void Process(int i, Board b, List<(int, ushort, string)> events)
    {
        switch (i)
        {
            case 0:
            {
                double offset = Math.Abs(Gauss() * 8);
                if (_rnd.NextDouble() < 0.03) offset = 30 + _rnd.NextDouble() * 15;   // stencil misaligned
                offset = Math.Round(offset, 1);
                bool pass = offset <= 25;
                if (!pass) b.FirstDefect ??= "PRINT_OFFSET";
                Publish(i, b, pass, offset);
                break;
            }
            case 1:
            {
                double volume = Math.Round(_rnd.NextDouble() < 0.04 ? 70 + _rnd.NextDouble() * 8 : 100 + Gauss() * 6, 1);
                bool pass = volume is >= 80 and <= 120;
                if (!pass) b.FirstDefect ??= "INSUFFICIENT_SOLDER";
                Publish(i, b, pass, volume);
                break;
            }
            case 2:
            {
                int pickErrors = _rnd.NextDouble() < 0.04 ? 2 + _rnd.Next(2) : _rnd.Next(2);
                bool pass = pickErrors < 2;
                if (!pass) b.FirstDefect ??= "MISSING_COMPONENT";
                Publish(i, b, pass, pickErrors);
                break;
            }
            case 3:
            {
                double peak = Math.Round(_rnd.NextDouble() < 0.03 ? 252 + _rnd.NextDouble() * 3 : 245 + Gauss() * 1.5, 1);
                bool pass = peak is >= 235 and <= 250;
                if (!pass)
                {
                    b.FirstDefect ??= "OVERHEAT";
                    _m[i].AlarmActive = true;
                    _m[i].AlarmMessage = $"Reflow peak temperature high: {peak:F1} degC";
                    events.Add((i, High, $"Reflow: peak temperature high {peak:F1} degC ({b.Serial})"));
                    Log?.Invoke($"[ALARM] Reflow peak temperature high: {peak:F1} degC ({b.Serial})");
                }
                Publish(i, b, pass, peak);
                break;
            }
            case 4:
            {
                string? defect = b.FirstDefect;
                if (defect is null && _rnd.NextDouble() < 0.03)
                {
                    defect = _rnd.Next(2) == 0 ? "SOLDER_BRIDGE" : "TOMBSTONE";
                    b.FirstDefect = defect;
                }
                Publish(i, b, defect is null, defect ?? "NONE");
                break;
            }
            case 5:
            {
                // A missing part or a solder defect shows up as open / short nets; a clean board fails rarely.
                int failedNets = b.FirstDefect is "MISSING_COMPONENT" or "SOLDER_BRIDGE" or "TOMBSTONE" or "INSUFFICIENT_SOLDER"
                    ? 1 + _rnd.Next(3)
                    : (_rnd.NextDouble() < 0.02 ? 1 + _rnd.Next(2) : 0);
                bool pass = failedNets == 0;
                if (!pass) b.FirstDefect ??= "OPEN_SHORT";
                Publish(i, b, pass, failedNets);
                break;
            }
            case 6:
            {
                bool pass = _rnd.NextDouble() >= 0.02;
                if (!pass) b.FirstDefect ??= "FIRMWARE_VERIFY";
                Publish(i, b, pass, pass ? "0x4E8E" : "MISMATCH");
                break;
            }
            case 7:
            {
                double current = Math.Round(_rnd.NextDouble() < 0.02 ? 150 + _rnd.NextDouble() * 15 : 120 + Gauss() * 4, 1);
                if (current is < 100 or > 140) b.FirstDefect ??= "FCT_OVERCURRENT";
                // Final result of the board: any defect on the way fails it here.
                bool pass = b.FirstDefect is null;
                if (pass) _ok++; else _ng++;
                Publish(i, b, pass, current);
                break;
            }
        }
    }

    // Data first, trigger (Seq) last: a client that reacts to Seq reads consistent data.
    private void Publish(int i, Board b, bool pass, object value)
    {
        Machine m = _m[i];
        m.Serial = b.Serial;
        m.Result = pass ? "PASS" : "FAIL";
        m.Value = value;
        m.ValueTime = DateTime.UtcNow;
        m.Seq++;
    }

    private double Gauss()
    {
        double u1 = 1.0 - _rnd.NextDouble(), u2 = _rnd.NextDouble();
        return Math.Sqrt(-2.0 * Math.Log(u1)) * Math.Cos(2.0 * Math.PI * u2);
    }
}
