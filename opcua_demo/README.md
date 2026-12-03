# SMT Line OPC UA + MES Simulator (.NET 10, WPF)

An integration test bench: an EAP / MES built the way a factory runs it, so machine software (testers, writers, AOI)
can be tested for connection, data and commands before it is connected to the customer's real EAP / MES.

An SMT line (Printer → SPI → Mounter → Reflow → AOI → ICT → Programming → FCT) where **every machine has its own
OPC UA server** (ports 4841 - 4848), as on a real shop floor, plus a **gateway** (port 4840, Gateway mode only) that links the
eight machines into one address space. The EAP reaches the machines **Direct** (one session per machine) or through the
**Gateway** (one session); it collects per-board results, sends CFX-style messages through a queue, and the MES stores
traceability in SQL and applies an interlock rule. One WPF window with four tabs that follow the plant chain
machine → EAP → MES: **SMT LINE**, **EAP**, **MES**, after a **CONNECTIONS** tab that holds every connection in one place
(sub-tabs **LINKS** and **OPC UA BROWSER**, a generic client like UaExpert).

## Run

Open `OpcUaDemo.sln` in Visual Studio, set **SmtLine.App** as the startup project, press F5. Or:

```powershell
cd D:\tng\jobs\automation_engineering\opcua_demo
dotnet build OpcUaDemo.sln
dotnet run --project SmtLine.App
```

1. CONNECTIONS › LINKS: **Start Server** starts the eight machine servers (and the gateway when the EAP option is Gateway).
2. Same page, EAP block: choose **Direct** or **Gateway**, then **Connect** (the MES tab fills by itself once boards run).
   The option also decides whether the line has a gateway: Gateway starts it, Direct stops it.
3. Feed boards at the head of the line (the operator's job; simulator only, not an OPC UA tag).
   Loading a board, or switching to AUTO, starts the stopped machines; EAP / MES can still Start / Stop each machine over OPC UA.
   - **MANUAL**: press **Load PCB** for each board. Boards wait in a loader buffer (5 boards, the button locks when it is full).
   - **AUTO**: the program loads for the operator, one board every TaktTime, waiting while the buffer is full.
   - Inside the line both feeds are the same: each machine runs its own cycle and passes the board on when the next one is free.
4. CONNECTIONS › OPC UA BROWSER: pick the gateway or a machine in the Endpoint box, **Connect** (Sign & Encrypt, user `operator`), browse.

`SmtLine.App.exe --autostart` does all of these steps by itself (Direct, AUTO feed).

**Pull a machine off the network:** untick that machine's **Online** box on CONNECTIONS › LINKS. The machine keeps
running; in Direct mode its link drops and reconnects every 3 s, in Gateway mode the gateway marks its values
`BadNoCommunication`, sets `Online = false` and raises an "unreachable" event. Results made while it was offline are
missed (the EAP logs how many); only the latest can still be read.

Outputs (next to the exe, `SmtLine.App\bin\Debug\net10.0-windows\`):
- `mes.db` — SQLite traceability database (tables `Board`, `StationResult`), recreated on each Connect
- `cfx_messages.jsonl` — one CFX-style JSON message per station result
- `pki\server`, `pki\client` — application certificates created on first run

## Projects

| Project | Type | What it is |
|---|---|---|
| `SmtLine.Server` | class library | `LineSimulator` (the physical line, no OPC UA), `StationNodeManager` (one machine's address space), `DemoServer` (StandardServer with login), `SmtLineHost` (simulator + 8 servers) |
| `SmtLine.Gateway` | class library | `GatewayNodeManager`: client of the 8 machines, server for the EAP; `GatewayHost` |
| `OpcUa.Client` | class library | `UaLink` (one self-reconnecting connection, used by the EAP and the gateway), `OpcUaClient` (generic browse / read / write / call / monitor) |
| `Mes.Client` | class library | `MesClient` (Direct or Gateway links, EAP worker, MES worker), `MesDatabase` (SQLite) |
| `SmtLine.App` | WPF | CONNECTIONS (LINKS, OPC UA BROWSER), SMT LINE, EAP and MES tabs, styled after the Hansol ACDC Power Writer |

## Documentation

Architecture site (Vietnamese text, English diagrams), same template as the ACDC Writer docs:
open `docs\SoftwareArchitecture\index.html` in a browser. It has a chapter on the OPC UA protocol itself
(layers, nodes, session, services, subscriptions, security, events), written with pseudo-code.
Edit content in `docs\SoftwareArchitecture\tools\p_*.py`, then run `python docs\SoftwareArchitecture\tools\build.py`.

## Servers, endpoints and users

| Server | URL | Namespace |
|---|---|---|
| Printer … FCT | `opc.tcp://localhost:4841/Printer` … `opc.tcp://localhost:4848/FCT` | `urn:tng:smtline` |
| Gateway (Gateway mode) | `opc.tcp://localhost:4840/SmtLine` | `urn:tng:smtline:gateway` |

Every server offers two endpoints: `None` and `SignAndEncrypt · Basic256Sha256`, with Anonymous and UserName tokens.

| User | Browse / Read / Subscribe / Events | Write TaktTime, Call methods |
|---|---|---|
| anonymous | yes | `BadUserAccessDenied` |
| `operator` (demo password `operator123`) | yes | yes |

## Address space of one machine (for example Reflow)

| Node | Type | Access |
|---|---|---|
| Reflow.Status | String (STOPPED / RUNNING / ALARM) | Read |
| Reflow.Recipe | String (MODEL_A / MODEL_B / MODEL_C) | Read |
| Reflow.SerialNumber / Result / PeakTemp / Seq | String / String / Double / Int32 | Read |
| Reflow.Alarm.Active / Message | Boolean / String | Read |
| Reflow.Start() / Stop() / ResetAlarm() | Method | Call (operator) |
| Reflow.LoadRecipe(Name: String) → (Loaded: Boolean, Previous: String) | Method | Call (operator) |
| Printer.TaktTime (Printer only) | Double, AUTO feed: seconds between boards (1.0–5.0) | Read / Write (operator) |
| FCT.Counter.OK / NG (FCT only) | Int32 | Read |

Measurements: Printer.AlignOffset, SPI.SolderVolume (%), Mounter.PickErrors, Reflow.PeakTemp (degC),
AOI.DefectCode, ICT.FailedNets, Programming.Checksum, FCT.Current (mA).
`Seq` is the trigger: the machine writes its data first, then increments `Seq`.

The gateway mirrors each machine under `Line1.<Machine>` (for example `Line1.Reflow.PeakTemp`), adds
`Line1.<Machine>.Online` and `Line1.MachinesOnline`, keeps the Seq handshake (reads the data from the machine before
raising its own Seq), forwards methods and writes to the machine, and passes the machines' events on.
There is no line-level status tag: the EAP works out the line status from the eight machines.

## Notes

- Certificates are auto-accepted and the operator password is hard-coded: demo only. Production servers disable the `None`
  endpoint, keep a managed trust list and take users from the company login system.
- Reconnect uses a new session (no session reactivation or Republish), so results made while a link is down are lost.
- Real IPC-CFX sends these JSON messages over AMQP (a message broker such as RabbitMQ); the demo uses an in-process `BlockingCollection`.
- Packages: `OPCFoundation.NetStandard.Opc.Ua` 1.5.374.126, `Microsoft.Data.Sqlite` 11.0.0.
