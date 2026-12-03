from frame import write, section_index

from svg import box, heading, arrow, label, figure


# ---------------------------------------------------------------- 01
def boi_canh():
    g = ""
    g += '<rect x="20" y="40" width="880" height="360" fill="var(--surface)" stroke="var(--accent)" stroke-width="2"/>\n'
    g += heading(460, 64, "SmtLine.App.exe · one WPF process", "middle")
    # line side
    g += '<rect x="40" y="80" width="370" height="300" fill="none" stroke="var(--rule-strong)" stroke-dasharray="4 3"/>\n'
    g += heading(225, 102, "SMT LINE tab · SmtLine.Server", "middle", size=12.5)
    g += box(60, 116, 330, 44, "LineSimulator", "8 machines · board flow · 250 ms tick")
    names = ["Printer", "SPI", "Mounter", "Reflow", "AOI", "ICT", "Programming", "FCT"]
    for i, n in enumerate(names):
        col, row = divmod(i, 4)
        g += box(60 + col * 170, 176 + row * 48, 160, 40, f"{n}  :{4841 + i}", "", center=True)
    # gateway (optional)
    g += box(428, 196, 134, 64, "Gateway", ":4840 · Gateway mode", dashed=True, center=True)
    g += arrow("M410 228 L426 228", accent=True)
    g += '<path d="M562 228 L584 228 L584 158 L598 158" stroke="var(--accent)" stroke-width="1.4" stroke-dasharray="5 4" fill="none" marker-end="url(#ar-a)"/>\n'
    g += label(495, 280, "1 session", accent=True)
    # EAP / MES side
    g += '<rect x="580" y="80" width="300" height="300" fill="none" stroke="var(--rule-strong)" stroke-dasharray="4 3"/>\n'
    g += heading(730, 102, "EAP + MES tabs · Mes.Client", "middle", size=12.5)
    g += box(600, 116, 260, 50, "EAP · MesClient", "8 links (Direct) or 1 (Gateway)")
    g += box(600, 196, 260, 50, "EAP worker", "trigger → read 3 values → CFX message")
    g += box(600, 274, 260, 56, "MES worker", "SQLite · CFX log · interlock rule")
    g += arrow("M730 166 L730 196") + arrow("M730 246 L730 274")
    # Direct: eight sessions straight to the machine servers
    g += arrow("M410 136 L598 136", accent=True, both=True)
    g += label(505, 128, "Direct · 8 sessions · :4841-4848", accent=True)
    # outputs
    g += box(600, 420, 120, 48, "mes.db", "SQLite · 2 tables")
    g += box(740, 420, 160, 48, "cfx_messages.jsonl", "1 JSON line per result")
    g += arrow("M660 330 L660 420") + arrow("M820 330 L820 420")
    g += box(60, 420, 330, 48, "pki/server · pki/client", "self-signed certificates, first run")
    g += arrow("M225 380 L225 420")
    fig = figure(920, 490, "Context: one WPF process runs eight machine OPC UA servers, a gateway in Gateway mode, and the EAP / MES; the EAP reaches the machines directly with eight sessions or through the gateway with one",
                 g, "<b>Một tiến trình, nhiều vai.</b> 8 server máy, gateway và EAP chạy chung một app cho dễ theo dõi, nhưng vẫn nói với nhau bằng "
                    "OPC UA thật qua TCP (loopback). Tách sang máy khác chỉ cần đổi <code>localhost</code> thành IP.")
    body = '''
<p>Demo một <strong>line SMT</strong> (Printer → SPI → Mounter → Reflow → AOI → ICT → Programming → FCT) mở dữ liệu ra ngoài bằng <strong>OPC UA</strong>, và một
<strong>EAP / MES</strong> đọc dữ liệu đó để truy xuất theo từng bo, tính yield và chặn line khi chất lượng xấu đi.
<b>Mục đích:</b> một bàn thử tích hợp. Phía EAP / MES được dựng như ở nhà máy, để phần mềm máy của ta (tester, writer, AOI) được thử kết nối, gửi dữ liệu, nhận lệnh trước khi gắn vào EAP / MES thật của khách hàng. Mọi phần đều chạy thật (thư viện OPC Foundation, SQLite), chỉ có máy móc là giả lập.</p>
<h2 id="kiem-thu">Đây là kiểu kiểm thử gì</h2>
<div class="table-wrap"><table>
<thead><tr><th>Kiểu</th><th>Kiểm gì</th><th>Ở đây</th></tr></thead>
<tbody>
<tr><td><b>Unit test</b></td><td>Một hàm, một lớp, tách khỏi mọi thứ khác, chạy trong vài mili giây</td><td>Không phải</td></tr>
<tr><td><b>Integration test</b></td><td>Hai hệ thống thật nói chuyện với nhau qua giao thức thật</td><td><b>Đúng</b>: phần mềm máy ↔ EAP / MES qua OPC UA</td></tr>
<tr><td><b>Black-box</b></td><td>Chỉ nhìn đầu vào / đầu ra qua giao diện, không nhìn mã bên trong</td><td><b>Đúng</b>: EAP chỉ thấy cây node, lệnh và kết quả</td></tr>
<tr><td><b>Simulator / test double</b></td><td>Một bên được giả lập để thử bên kia khi chưa có hệ thống thật</td><td><b>Đúng</b>: line giả lập để thử EAP / MES, và EAP / MES dựng sẵn để thử phần mềm máy</td></tr>
</tbody></table></div>
<p>Gọi gọn: <b>bàn thử tích hợp dùng mô phỏng</b> (simulator-based integration test). Ngành tự động hóa còn gọi là <b>virtual commissioning</b> khi thử trên mô hình trước khi chạy máy thật.</p>
''' + fig + '''
<h2 id="vai-tro">Ai làm gì</h2>
<div class="table-wrap"><table>
<thead><tr><th>Phần</th><th>Vai trong nhà máy thật</th><th>Trong demo</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>SmtLine.Server</b></td><td>8 máy của line, mỗi máy có PC / PLC riêng mở dữ liệu qua <b>OPC UA server của nó</b></td><td>Bộ mô phỏng line + 8 server (:4841 - :4848); mỗi máy có trạng thái, chu kỳ, alarm riêng; lỗi ngẫu nhiên theo tỷ lệ</td></tr>
<tr><td class="nowrap"><b>SmtLine.Gateway</b></td><td>Gateway / bộ gom (Kepware, PLC của line, aggregating server), có thể có hoặc không</td><td>Server :4840, là client của 8 máy, gom thành một cây <code>Line1/&lt;máy&gt;/…</code></td></tr>
<tr><td class="nowrap"><b>Mes.Client</b></td><td>EAP (Equipment Automation Program) đứng giữa máy và MES</td><td>Nối máy theo hai cách: <b>Direct</b> (8 session) hoặc <b>Gateway</b> (1 session); nhận trigger, đọc dữ liệu, đổi sang tin nhắn CFX, ghi database</td></tr>
<tr><td class="nowrap"><b>OpcUa.Client</b></td><td>Công cụ kiểu UaExpert; thư viện client dùng chung</td><td><code>OpcUaClient</code> cho tab duyệt; <code>UaLink</code>: một kết nối tự nối lại, dùng cho EAP và gateway</td></tr>
<tr><td class="nowrap"><b>SQLite</b></td><td>Database của MES (thường SQL Server / Oracle)</td><td><code>mes.db</code>: bảng <code>Board</code> và <code>StationResult</code></td></tr>
<tr><td class="nowrap"><b>SmtLine.App</b></td><td>Màn hình của kỹ sư</td><td>WPF, bốn tab: CONNECTIONS (kèm OPC UA BROWSER), SMT LINE, EAP, MES</td></tr>
</tbody></table></div>

<h2 id="chay">Chạy</h2>
<ol>
<li>Mở <code>OpcUaDemo.sln</code> bằng Visual Studio, đặt <b>SmtLine.App</b> làm startup project, F5. Hoặc chạy <code>SmtLine.App\\bin\\Debug\\net10.0-windows\\SmtLine.App.exe</code>.</li>
<li>Tab <b>CONNECTIONS › LINKS</b>: bấm <b>Start Server</b>: lên 8 server máy (và gateway, nếu EAP đang chọn Gateway).</li>
<li>Cùng chỗ đó, khối EAP: chọn <b>Direct</b> hoặc <b>Gateway</b>, bấm <b>Connect</b>. Tab <b>MES</b> tự có dữ liệu khi có bo chạy.</li>
<li>Đưa bo vào ở tab SMT LINE: bấm <b>Load PCB</b> từng tấm (MANUAL), hoặc gạt sang <b>AUTO</b> để chương trình tự nạp mỗi takt. Line đang dừng thì tự chạy khi nạp bo; EAP vẫn Start / Stop được qua OPC UA.</li>
<li>Tab con <b>CONNECTIONS › OPC UA BROWSER</b>: chọn gateway hoặc một máy trong ô Endpoint, bấm <b>Connect</b> (mặc định Sign &amp; Encrypt, user <code>operator</code>) để tự duyệt cây node.</li>
<li>Chạy với tham số <code>--autostart</code> thì app tự làm hết các bước trên.</li>
</ol>
<div class="callout quote"><p><strong>Theo dõi:</strong> để tab SMT LINE thấy bo chạy qua 8 trạm và bảng address space đổi giá trị; chuyển sang tab EAP rồi MES
thấy cùng dữ liệu đó tới MES qua OPC UA, thành tin nhắn CFX và báo cáo SQL.</p></div>
'''
    write("kien_truc/01_boi_canh.html", "Bối cảnh hệ thống", body, "context")


# ---------------------------------------------------------------- 02
def phan_tang():
    body = '''
<p>Năm project trong <code>OpcUaDemo.sln</code>. Bốn thư viện không biết gì về giao diện: chúng báo ra ngoài bằng <b>event</b>, và app WPF
chuyển event về luồng giao diện. Nhờ vậy, server, gateway và client dùng lại được trong app console hay service.</p>
<div class="table-wrap"><table>
<thead><tr><th>Project</th><th>Loại</th><th>Phụ thuộc</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>SmtLine.Server</b></td><td>Class library · net10.0</td><td><code>OPCFoundation.NetStandard.Opc.Ua.Server</code> 1.5.374.126</td></tr>
<tr><td class="nowrap"><b>OpcUa.Client</b></td><td>Class library · net10.0</td><td><code>OPCFoundation.NetStandard.Opc.Ua.Client</code> 1.5.374.126</td></tr>
<tr><td class="nowrap"><b>SmtLine.Gateway</b></td><td>Class library · net10.0</td><td>SmtLine.Server (server), OpcUa.Client (client)</td></tr>
<tr><td class="nowrap"><b>Mes.Client</b></td><td>Class library · net10.0</td><td>OpcUa.Client · <code>Microsoft.Data.Sqlite</code> 11.0.0</td></tr>
<tr><td class="nowrap"><b>SmtLine.App</b></td><td>WPF · net10.0-windows</td><td>bốn project trên</td></tr>
</tbody></table></div>
<p><b>Mes.Client không tham chiếu SmtLine.Server:</b> EAP có danh sách máy của riêng nó (tên, cổng, tag số đo), giống một EAP thật được cấu hình theo line,
và chỉ thấy máy qua OPC UA.</p>

<h2 id="ban-do-file">Bản đồ file</h2>
<div class="table-wrap"><table>
<thead><tr><th>File</th><th>Dòng</th><th>Làm gì</th></tr></thead>
<tbody>
<tr><td class="mono">SmtLine.Server/LineLayout.cs</td><td>48</td><td>8 máy (tên, cổng, tag số đo, chu kỳ), URL gateway, namespace, recipe, user demo</td></tr>
<tr><td class="mono">SmtLine.Server/LineSimulator.cs</td><td>414</td><td>Cái line vật lý, không có OPC UA: buffer, 8 vị trí, trạng thái từng máy, chu kỳ, lỗi, alarm Reflow, nạp tay / tự nạp</td></tr>
<tr><td class="mono">SmtLine.Server/StationNodeManager.cs</td><td>309</td><td>Address space của <b>một</b> máy; chép dữ liệu từ bộ mô phỏng (dữ liệu trước, Seq sau), method, quyền, event</td></tr>
<tr><td class="mono">SmtLine.Server/DemoServer.cs</td><td>143</td><td><code>StandardServer</code> dùng chung cho máy và gateway: cấu hình hai endpoint, chứng chỉ, đăng nhập</td></tr>
<tr><td class="mono">SmtLine.Server/SmtLineHost.cs</td><td>63</td><td>Chạy bộ mô phỏng và 8 server; bật / tắt server từng máy (như rút cáp mạng)</td></tr>
<tr><td class="mono">SmtLine.Gateway/GatewayNodeManager.cs</td><td>340</td><td>Gateway: 8 <code>UaLink</code> tới các máy, cây <code>Line1/&lt;máy&gt;</code>, giữ bắt tay Seq, gắn <code>BadNoCommunication</code> khi mất máy, chuyển tiếp lệnh và event</td></tr>
<tr><td class="mono">SmtLine.Gateway/GatewayHost.cs</td><td>34</td><td>Bật / tắt server gateway :4840</td></tr>
<tr><td class="mono">OpcUa.Client/UaLink.cs</td><td>261</td><td>Một kết nối OPC UA tự lo: connect, subscribe, keep-alive, mất thì nối lại mỗi 3 s và subscribe lại; Read / Write / Call</td></tr>
<tr><td class="mono">OpcUa.Client/OpcUaClient.cs</td><td>383</td><td>Client đa năng cho tab con OPC UA BROWSER</td></tr>
<tr><td class="mono">Mes.Client/MesClient.cs</td><td>344</td><td>EAP / MES: Direct (8 link) hoặc Gateway (1 link), hai hàng đợi, EAP worker, MES worker, luật MES, lệnh tới từng máy</td></tr>
<tr><td class="mono">Mes.Client/MesDatabase.cs</td><td>174</td><td>Schema SQLite, ghi trong transaction, các câu SQL báo cáo</td></tr>
<tr><td class="mono">SmtLine.App/MainWindow.xaml(.cs)</td><td>122 + 35</td><td>Khung: bốn tab, đèn Line / EAP / MES / Browser, thanh dưới; <code>--autostart</code></td></tr>
<tr><td class="mono">SmtLine.App/Views/ServerView.xaml</td><td>138</td><td>Tab SMT LINE: 8 server + gateway, đầu line (feed, Load PCB, buffer), 8 thẻ máy, address space, log</td></tr>
<tr><td class="mono">SmtLine.App/Views/EapView.xaml</td><td>193</td><td>Tab EAP: Direct / Gateway, lệnh và recipe, line và 8 máy, kết quả thu được, event, EAP log</td></tr>
<tr><td class="mono">SmtLine.App/Views/MesView.xaml</td><td>155</td><td>Tab MES: luật MES, yield, hộp thư CFX, MES log, báo cáo SQL</td></tr>
<tr><td class="mono">SmtLine.App/Views/ConnectionsView.xaml</td><td>286</td><td>Tab CONNECTIONS: chuỗi máy → gateway → EAP → MES, tab con LINKS (server máy, gateway, EAP) và OPC UA BROWSER</td></tr>
<tr><td class="mono">SmtLine.App/Views/BrowserView.xaml</td><td>188</td><td>Tab con OPC UA BROWSER: kết nối, cây node, attribute, Read / Write / Call / Monitor, event, log</td></tr>
<tr><td class="mono">SmtLine.App/ViewModels/*.cs</td><td>964</td><td><code>ServerViewModel</code>, <code>ClientViewModel</code>, <code>BrowserViewModel</code>, <code>MainViewModel</code>, MVVM nhỏ</td></tr>
<tr><td class="mono">SmtLine.App/App.xaml</td><td>329</td><td>Bảng màu và style lấy theo Hansol ACDC Power Writer, thẻ máy, công tắc</td></tr>
</tbody></table></div>
<p>Tổng khoảng 4.700 dòng C# + XAML.</p>

<h2 id="quy-tac">Quy tắc giữ các tầng sạch</h2>
<ul>
<li>Bộ mô phỏng không biết OPC UA; server của từng máy chỉ chép dữ liệu của máy đó ra address space.</li>
<li>Thư viện <b>không</b> gọi <code>Dispatcher</code>. Event của chúng đến từ luồng nền; ViewModel tự <code>BeginInvoke</code> về luồng giao diện.</li>
<li>Mọi giao diện nằm trong XAML; code-behind chỉ có <code>InitializeComponent</code>, gắn ViewModel và xử lý đóng cửa sổ.</li>
<li>Lời gọi OPC UA chặn tới khi server trả lời, nên ViewModel đẩy chúng sang <code>Task.Run</code>, không gọi trên luồng giao diện.</li>
</ul>
'''
    write("kien_truc/02_phan_tang.html", body=body)


# ---------------------------------------------------------------- 03
def address_space():
    g = ""
    names = ["Printer", "SPI", "Mounter", "Reflow", "AOI", "ICT", "Programming", "FCT"]
    g += heading(150, 30, "Direct", "middle")
    g += heading(610, 30, "Gateway", "middle")
    for i, n in enumerate(names):
        y = 46 + i * 40
        # Direct: each machine server, one session each
        g += box(20, y, 150, 32, f"{n} :{4841 + i}", "", center=True)
        g += arrow(f"M170 {y + 16} L248 {y + 16}", accent=True)
        # Gateway: the same servers, linked by the gateway
        g += box(380, y, 150, 32, f"{n} :{4841 + i}", "", center=True)
        g += arrow(f"M530 {y + 16} L578 {y + 16}")
    g += box(250, 46, 90, 312, "EAP", "8 sessions", strong=True, center=True)
    g += box(580, 46, 120, 312, "Gateway", ":4840 · 8 links", dashed=True, center=True)
    g += arrow("M700 202 L748 202", accent=True)
    g += label(724, 194, "1", accent=True)
    g += box(750, 46, 90, 312, "EAP", "1 session", strong=True, center=True)
    fig = figure(860, 378, "Two ways for the EAP to reach eight machine servers: directly with eight sessions, or through a gateway with one session",
                 g, "<b>Cùng 8 server máy, hai cách nối.</b> Trái: EAP mở 8 session. Phải: gateway mở 8 session tới các máy, EAP chỉ mở 1 session tới gateway.")
    body = '''
<p>Mỗi máy của line có <b>OPC UA server riêng</b>, như ngoài nhà máy, nơi mỗi máy có PC hoặc PLC của nó. EAP nối các máy theo một trong hai cách,
chọn ở khối EAP của tab <b>CONNECTIONS</b>. Lựa chọn đó cũng quyết định line có gateway hay không: chọn Gateway thì gateway chạy, chọn Direct thì không có gateway.</p>
''' + fig + '''
<div class="table-wrap"><table>
<thead><tr><th></th><th>Direct</th><th>Gateway</th></tr></thead>
<tbody>
<tr><td>EAP mở</td><td>8 session, <code>opc.tcp://localhost:4841/Printer</code> … <code>:4848/FCT</code></td><td>1 session, <code>opc.tcp://localhost:4840/SmtLine</code></td></tr>
<tr><td>Node id</td><td class="mono">Reflow.PeakTemp</td><td class="mono">Line1.Reflow.PeakTemp</td></tr>
<tr><td>Máy rớt mạng</td><td>Link của máy đó mất; EAP thấy ngay, tự nối lại mỗi 3 s</td><td>Gateway thấy; gateway đặt <code>Online = false</code> và gắn <code>BadNoCommunication</code> lên giá trị của máy đó, phát event "unreachable"</td></tr>
<tr><td>Chứng chỉ, user</td><td>EAP phải được tin ở cả 8 máy</td><td>Chỉ gateway cần được tin ở các máy; EAP chỉ cần tin gateway</td></tr>
<tr><td>Thêm máy</td><td>Sửa cấu hình EAP</td><td>Sửa cấu hình gateway; EAP thấy thêm một nhánh trong cây</td></tr>
<tr><td>Điểm yếu</td><td>EAP lo nhiều kết nối</td><td>Thêm một tầng; gateway hỏng là mất cả line</td></tr>
</tbody></table></div>

<h2 id="may">Server của một máy</h2>
<pre><code>opc.tcp://localhost:4844/Reflow          namespace urn:tng:smtline
Objects
└─ Reflow                    Object
   ├─ Status        String   STOPPED / RUNNING / ALARM
   ├─ Recipe        String   MODEL_A / MODEL_B / MODEL_C
   ├─ SerialNumber  String   bo vừa làm xong
   ├─ Result        String   PASS / FAIL
   ├─ PeakTemp      Double   số đo của máy này
   ├─ Seq           Int32    +1 sau mỗi bo: trigger
   ├─ Alarm         Folder ─ Active (Boolean), Message (String)
   ├─ Start()  Stop()  ResetAlarm()
   └─ LoadRecipe(Name: String) → (Loaded: Boolean, Previous: String)

Printer có thêm   TaktTime  Double  R/W  khoảng cách nạp bo khi AUTO (1.0 - 5.0 s)
FCT có thêm       Counter / OK, NG   Int32   kết quả cuối của bo</code></pre>
<div class="table-wrap"><table>
<thead><tr><th>Máy</th><th>Cổng</th><th>Tag số đo</th><th>Kiểu</th><th>Chu kỳ</th></tr></thead>
<tbody>
<tr><td>Printer</td><td class="mono">4841</td><td class="mono">AlignOffset</td><td>Double, µm</td><td>1.5 s</td></tr>
<tr><td>SPI</td><td class="mono">4842</td><td class="mono">SolderVolume</td><td>Double, %</td><td>1.0 s</td></tr>
<tr><td>Mounter</td><td class="mono">4843</td><td class="mono">PickErrors</td><td>Int32</td><td>2.5 s</td></tr>
<tr><td>Reflow</td><td class="mono">4844</td><td class="mono">PeakTemp</td><td>Double, degC</td><td>3.0 s</td></tr>
<tr><td>AOI</td><td class="mono">4845</td><td class="mono">DefectCode</td><td>String</td><td>1.0 s</td></tr>
<tr><td>ICT</td><td class="mono">4846</td><td class="mono">FailedNets</td><td>Int32</td><td>1.5 s</td></tr>
<tr><td>Programming</td><td class="mono">4847</td><td class="mono">Checksum</td><td>String</td><td>2.0 s</td></tr>
<tr><td>FCT</td><td class="mono">4848</td><td class="mono">Current</td><td>Double, mA</td><td>2.0 s</td></tr>
</tbody></table></div>
<p>Anonymous được browse, đọc, subscribe; ghi <code>TaktTime</code> và gọi method cần user <code>operator</code>. Line <b>không</b> có tag trạng thái chung:
mỗi máy tự báo <code>Status</code> của nó, EAP tự tính trạng thái line.</p>

<h2 id="gateway">Server của gateway</h2>
<pre><code>opc.tcp://localhost:4840/SmtLine         namespace urn:tng:smtline:gateway
Objects
└─ Line1
   ├─ MachinesOnline   Int32     gateway đang nối được bao nhiêu máy
   ├─ Printer
   │  ├─ Online        Boolean   link của gateway tới máy này
   │  ├─ Status, Recipe, TaktTime, SerialNumber, Result, AlignOffset, Seq, Alarm / …
   │  └─ Start(), Stop(), ResetAlarm(), LoadRecipe(Name)    chuyển tiếp tới máy
   ├─ SPI … FCT                  giống vậy (FCT có Counter / OK, NG)</code></pre>
<p>Gateway là <b>client</b> của 8 máy và <b>server</b> cho EAP. Nó giữ đúng bắt tay "data ready": khi <code>Seq</code> của máy đổi,
gateway đọc Serial, Result, số đo từ máy, ghi vào cây của nó, rồi mới tăng <code>Seq</code> của mình. Nhờ vậy EAP dùng đúng một cách đọc cho cả hai chế độ.</p>

<h2 id="namespace">Chỉ số namespace</h2>
<p>Máy và gateway dùng hai URI khác nhau. Client luôn tra chỉ số từ URI sau mỗi lần nối (<code>NamespaceUris.GetIndex</code>), không viết cứng số 2.</p>

<h2 id="vi-sao-seq">Vì sao có Seq</h2>
<p>Nếu client theo dõi riêng SerialNumber, Result và số đo, ba thông báo có thể tới lệch nhau, và hai bo liên tiếp cùng PASS sẽ không tạo thay đổi nào ở Result.
<code>Seq</code> luôn đổi mỗi bo, và server <b>ghi dữ liệu trước, tăng Seq sau</b> trong cùng một lần khóa. Client chỉ theo dõi Seq, thấy đổi thì đọc ba giá trị trong một lần Read.
Đây chính là cách bắt tay "data ready" thường dùng với PLC.</p>
<p>Node, reference, NodeId và quyền theo user được giảng kỹ ở chương OPC UA: <a href="../opc_ua/02_address_space.html">Address Space &amp; Nodes</a>, <a href="../opc_ua/06_bao_mat.html">Security</a>.</p>
'''
    write("kien_truc/03_address_space.html", body=body)


# ---------------------------------------------------------------- 04
def mot_bo():
    g = ""
    names = [("Printer", "align offset um", "FAIL if > 25", "3%: 30-45 → PRINT_OFFSET"),
             ("SPI", "solder volume %", "FAIL if < 80 or > 120", "4%: 70-78 → INSUFFICIENT_SOLDER"),
             ("Mounter", "pick errors", "FAIL if ≥ 2", "4%: 2-3 → MISSING_COMPONENT"),
             ("Reflow", "peak temp degC", "FAIL if > 250 · ALARM", "3%: 252-255 → OVERHEAT"),
             ("AOI", "defect code", "first defect or 3% random", "SOLDER_BRIDGE · TOMBSTONE"),
             ("ICT", "failed nets", "FAIL if > 0", "solder / part defect or 2%"),
             ("Programming", "checksum", "FAIL if MISMATCH", "2% → FIRMWARE_VERIFY"),
             ("FCT", "current mA", "FAIL if any defect", "or 2%: 150-165 → OVERCURRENT")]
    for i, (n, s, rule, err) in enumerate(names):
        row, col = divmod(i, 4)
        x, y = 20 + col * 220, 60 + row * 190
        g += box(x, y, 200, 52, n, s, center=True)
        g += box(x, y + 74, 200, 60, rule, err, dashed=True)
        g += arrow(f"M{x + 100} {y + 52} L{x + 100} {y + 74}")
        if col < 3:
            g += arrow(f"M{x + 200} {y + 26} L{x + 220} {y + 26}")
    g += arrow("M880 86 L893 86 L893 222 L8 222 L8 276 L20 276")
    g += heading(460, 36, "each station runs its own cycle and passes the board on when the next station is free", "middle", size=12.5)
    g += box(240, 410, 420, 56, "Publish(station): SerialNumber → Result → value → Seq + 1", "all inside one lock; ClearChangeMasks sends them together", strong=True, center=True)
    fig = figure(900, 480, "Board flow: eight stations from printer to FCT; each station has its own pass rule; the first defect is carried to FCT, where the final result is decided; data is published before the Seq trigger",
                 g, "<b>Lỗi đầu tiên đi theo bo tới FCT.</b> Bo hỏng vẫn đi tiếp (trong demo) để FCT chốt kết quả cuối và MES truy ngược được trạm gây lỗi.")
    body = '''
<p><code>LineSimulator</code> có một timer 250 ms (<code>Tick()</code>) và mảng <code>_slots[8]</code>, mỗi máy giữ tối đa một bo.
Mỗi máy có trạng thái riêng (STOPPED / RUNNING / ALARM) và chỉ làm khi RUNNING. Làm xong, bo nằm lại <b>0.75 s</b> (chuyển băng tải) rồi sang máy sau
nếu máy đó trống và đang chạy. Bo vào line qua một <b>buffer</b> trước Printer (tối đa 5 bo), theo một trong hai cách,
chọn bằng công tắc <b>BOARD FEED</b> ở tab SMT LINE. Đó là việc của <b>người vận hành ở đầu line</b>, chỉ có trong bộ mô phỏng,
nên <b>không</b> có biến nào trong address space: line thật không có tag "MANUAL / AUTO"; EAP chỉ thấy trạng thái từng máy và kết quả từng trạm.</p>
<div class="table-wrap"><table>
<thead><tr><th></th><th>MANUAL (mặc định)</th><th>AUTO</th></tr></thead>
<tbody>
<tr><td>Ai nạp bo</td><td>Người vận hành bấm <b>Load PCB</b> từng tấm. Buffer đầy thì nút bị khóa, phải đợi có chỗ</td><td>Chương trình tự nạp giúp: một bo mỗi <code>TaktTime</code>; buffer đầy thì chờ. Nút Load PCB mờ đi</td></tr>
<tr><td>Bo đi trong line</td><td colspan="2">Như nhau: bo tới trạm nào thì trạm đó tự chạy chu kỳ của nó; xong thì chuyền sang trạm sau <b>nếu trạm sau trống</b>, không thì chờ (DONE)</td></tr>
<tr><td>Thời gian</td><td colspan="2">Chu kỳ riêng từng trạm: Printer 1.5 s, SPI 1.0, Mounter 2.5, Reflow 3.0, AOI 1.0, ICT 1.5, Programming 2.0, FCT 2.0. AUTO nạp theo <code>TaktTime</code> (1.0 - 5.0 s, đổi qua OPC UA hoặc recipe)</td></tr>
<tr><td>Start / Stop</td><td colspan="2">Nạp bo (hoặc gạt sang AUTO) thì các máy đang dừng tự chạy, như người vận hành bấm chạy ở đầu line. EAP / MES gọi <code>Start()</code> / <code>Stop()</code> trên từng máy qua OPC UA; máy dừng thì giữ bo lại, máy sau thiếu bo, máy trước dồn bo. Máy đang alarm thì không tự chạy</td></tr>
<tr><td>Dùng để</td><td>Quan sát từng bo đi qua từng trạm, chậm và rõ</td><td>Chạy nhiều bo liên tục để có số liệu yield, Pareto</td></tr>
<tr><td>Đổi cách nạp</td><td colspan="2">Gạt lúc nào cũng được khi server đang chạy; server chưa chạy thì công tắc mờ xám</td></tr>
</tbody></table></div>
<p>Trạm chậm nhất (Reflow 3.0 s) quyết định nhịp: bo dồn lại phía trước nó, giống nút cổ chai ở line thật. Với takt 2.0 s ở AUTO, buffer sẽ đầy dần.
Thẻ của mỗi máy chỉ hiện <b>bo đang nằm trong máy</b>: serial, PROCESSING hoặc PASS / FAIL, số đo, thanh tiến độ; bo đi rồi thì thẻ về EMPTY và mờ xám.
Giá trị cuối vẫn nằm trong biến OPC UA của máy, như máy thật.</p>
''' + fig + '''
<h2 id="quy-tac">Quy tắc từng trạm</h2>
<div class="table-wrap"><table>
<thead><tr><th>Trạm</th><th>Giá trị bình thường</th><th>Đạt khi</th><th>Lỗi giả lập</th><th>Mã lỗi</th></tr></thead>
<tbody>
<tr><td>Printer</td><td>|0 ± 8| µm</td><td>≤ 25</td><td>3%: 30 - 45</td><td class="mono">PRINT_OFFSET</td></tr>
<tr><td>SPI</td><td>100 ± 6 % (phân phối chuẩn)</td><td>80 - 120</td><td>4%: 70 - 78</td><td class="mono">INSUFFICIENT_SOLDER</td></tr>
<tr><td>Mounter</td><td>0 hoặc 1</td><td>&lt; 2</td><td>4%: 2 hoặc 3</td><td class="mono">MISSING_COMPONENT</td></tr>
<tr><td>Reflow</td><td>245 ± 1.5 degC</td><td>235 - 250</td><td>3%: 252 - 255, kèm ALARM</td><td class="mono">OVERHEAT</td></tr>
<tr><td>AOI</td><td>NONE</td><td>không có lỗi</td><td>lỗi đầu tiên của bo, hoặc 3% ngẫu nhiên</td><td class="mono">SOLDER_BRIDGE · TOMBSTONE</td></tr>
<tr><td>ICT</td><td>0 net lỗi</td><td>0</td><td>1 - 3 net khi bo đã có lỗi hàn / thiếu linh kiện; 2% ngẫu nhiên</td><td class="mono">OPEN_SHORT</td></tr>
<tr><td>Programming</td><td>checksum 0x4E8E</td><td>khớp</td><td>2%: MISMATCH</td><td class="mono">FIRMWARE_VERIFY</td></tr>
<tr><td>FCT</td><td>120 ± 4 mA</td><td>100 - 140 và bo chưa có lỗi</td><td>2%: 150 - 165 mA</td><td class="mono">FCT_OVERCURRENT</td></tr>
</tbody></table></div>

<h2 id="alarm">Alarm reflow</h2>
<p>Lò quá nhiệt thì <b>chỉ máy Reflow</b> chuyển <code>Status = ALARM</code>, bật <code>Alarm.Active</code>, ghi <code>Alarm.Message</code> và phát event HIGH.
Các máy khác vẫn chạy: máy sau hết bo, máy trước dồn bo lại, buffer đầy dần, giống line thật. <code>Reflow.Start()</code> bị từ chối cho tới khi có
<code>Reflow.ResetAlarm()</code>. Phía MES có luật tự reset máy đó sau 3 s (bật / tắt được ở tab MES).</p>

<h2 id="serial">Số serial</h2>
<p><code>PCB</code> + ngày <code>yyMMdd</code> + số thứ tự 4 chữ số, đếm lại từ 1 mỗi lần line khởi động. Ví dụ <code>PCB2611230009</code>.</p>
'''
    write("kien_truc/04_mot_bo.html", "Một bo đi qua line", body, "simulation, takt")


# ---------------------------------------------------------------- 05
def pipeline():
    g = ""
    g += box(20, 70, 200, 70, "UaLink publish thread", "8 links or 1 · keep short", center=True)
    g += box(330, 70, 220, 70, "EAP worker", "Task.Run · EapWorkerLoop", center=True, strong=True)
    g += box(660, 70, 220, 70, "MES worker", "Task.Run · MesWorkerLoop", center=True, strong=True)
    g += arrow("M220 105 L330 105", accent=True)
    g += label(275, 96, "TriggerQueue", accent=True)
    g += label(275, 124, "station name")
    g += arrow("M550 105 L660 105", accent=True)
    g += label(605, 96, "MessageQueue", accent=True)
    g += label(605, 124, "CfxMessage")
    g += box(330, 190, 220, 50, "UaLink.Read × 3 values", "Serial · Result · measurement")
    g += arrow("M440 140 L440 190", both=True)
    g += box(660, 190, 220, 50, "SQLite · CFX log", "transaction · JSON line")
    g += box(660, 260, 220, 50, "Interlock rule", "3 AOI NG in a row → Stop · 5 s")
    g += arrow("M770 140 L770 190") + arrow("M880 105 L900 105 L900 285 L880 285")
    g += box(20, 190, 200, 50, "<machine>.Alarm.Active", "→ 3 s → Reset + Start that machine")
    g += arrow("M120 140 L120 190")
    g += box(20, 260, 200, 50, "TagChanged event", "→ ViewModel → Dispatcher")
    g += arrow("M60 140 L60 160 L10 160 L10 285 L20 285")
    fig = figure(920, 330, "Threads and queues: the publish thread only enqueues a trigger; the EAP worker reads the data and builds a CFX message; the MES worker stores it and applies the interlock",
                 g, "<b>Hai hàng đợi, ba luồng.</b> Luồng publish của SDK không bao giờ chờ mạng hay database; việc nặng đi qua "
                    "<code>BlockingCollection</code> sang luồng khác (producer-consumer).")
    body = '''
<p>EAP giữ các <code>UaLink</code>: 8 link khi <b>Direct</b> (mỗi máy một session), 1 link khi <b>Gateway</b>. Mỗi link tự nối lại khi mất server.
Mỗi thông báo từ subscription đến trên luồng publish của thư viện OPC UA. Nếu luồng này đứng chờ (đọc thêm dữ liệu, ghi database),
các thông báo sau sẽ dồn lại và trễ. Vì thế <code>MesClient</code> chia việc thành một <b>pipeline</b>:</p>
''' + fig + '''
<div class="table-wrap"><table>
<thead><tr><th>Luồng</th><th>Nhận</th><th>Làm</th><th>Đưa đi</th></tr></thead>
<tbody>
<tr><td class="nowrap">Publish (SDK)</td><td>Thông báo của MonitoredItem</td><td>Seq tăng thì thêm tên máy vào hàng đợi; tag khác thì báo <code>TagChanged</code>; alarm của máy nào thì hẹn reset máy đó</td><td><code>TriggerQueue</code></td></tr>
<tr><td class="nowrap">EAP worker</td><td>Tên trạm</td><td>Một lần <code>Read</code> lấy 3 giá trị qua link của máy đó, dựng <code>CfxMessage</code>; giá trị Bad (máy mất liên lạc) thì bỏ qua</td><td><code>MessageQueue</code></td></tr>
<tr><td class="nowrap">MES worker</td><td><code>CfxMessage</code></td><td>Ghi 1 dòng JSON, ghi SQLite trong transaction, báo <code>MessageProcessed</code>, xét interlock</td><td>database, file, màn hình</td></tr>
<tr><td class="nowrap">Giao diện</td><td>Event từ ba luồng trên</td><td><code>Dispatcher.BeginInvoke</code>; danh sách giữ tối đa 400 dòng</td><td>-</td></tr>
</tbody></table></div>

<h2 id="subscription">Thông số subscription</h2>
<ul>
<li><code>PublishingInterval</code> 200 ms: server gom thay đổi và gửi mỗi 200 ms.</li>
<li><code>SamplingInterval</code> 100 ms, <code>QueueSize</code> 10: server lấy mẫu mỗi 100 ms, giữ tối đa 10 giá trị nếu đổi nhanh hơn chu kỳ gửi.</li>
<li>Mỗi máy 5 item: <code>Seq</code>, Status, Recipe, Alarm.Active, Alarm.Message; Printer thêm TaktTime, FCT thêm Counter.OK, Counter.NG;
khi Gateway thêm <code>Online</code> của từng máy. Cộng 1 item event trên Server object mỗi link. Vì sao chỉ theo dõi Seq: <a href="../opc_ua/05_subscription.html#trigger-read">Subscriptions</a>.</li>
<li>Ngay sau khi tạo (và sau mỗi lần nối lại), item <code>Seq</code> gửi giá trị hiện tại. EAP chỉ lấy nó làm mốc, không đọc lại bo cũ.
Nếu Seq nhảy hơn 1 so với mốc, nghĩa là có bo đã làm trong lúc mất kết nối: EAP ghi log "missed N result(s)", vì chỉ còn đọc được bo mới nhất.</li>
</ul>

<h2 id="luat-mes">Luật của MES</h2>
<div class="table-wrap"><table>
<thead><tr><th>Luật</th><th>Điều kiện</th><th>Hành động (qua OPC UA)</th><th>Tắt / bật</th></tr></thead>
<tbody>
<tr><td>Auto reset alarm</td><td><code>Alarm.Active</code> của một máy thành true</td><td>Sau 3 s: <code>ResetAlarm()</code> rồi <code>Start()</code> trên máy đó</td><td>Ô <i>Auto reset alarm</i></td></tr>
<tr><td>Interlock</td><td>3 bo AOI FAIL liên tiếp</td><td><code>Stop()</code> trên cả 8 máy, sau 5 s <code>Start()</code></td><td>Ô <i>Interlock</i></td></tr>
</tbody></table></div>

<h2 id="dung">Dừng gọn</h2>
<p><code>Disconnect()</code> đóng các link (subscription và session), gọi <code>CompleteAdding</code> cho <code>TriggerQueue</code>, chờ EAP worker xả hết (tối đa 3 s),
rồi mới đóng <code>MessageQueue</code> và chờ MES worker. Mọi trigger đã nhận đều thành bản ghi trong database.</p>
'''
    write("kien_truc/05_pipeline.html", "Pipeline EAP / MES và đồng thời", body, "threads, queues")


# ---------------------------------------------------------------- 06
def cfx():
    body = '''
<p class="sub"><b>IPC-CFX</b> (Connected Factory Exchange, IPC-2591) là chuẩn của ngành lắp ráp điện tử (SMT) để máy gửi sự kiện cho MES.
Mỗi sự kiện là một tin nhắn JSON có tên dạng <code>CFX.Production.Processing.UnitsProcessed</code>, đi qua một message broker bằng AMQP.
Demo mượn hình dạng tin nhắn đó; đường đi là hàng đợi trong tiến trình. Mã nguồn: <code>CfxMessage</code> trong <code>Mes.Client/MesClient.cs</code>.</p>

<div class="meta">
  <span>Định dạng <b>JSON, một dòng một tin</b></span>
  <span>Tên tin <b>CFX.Production.Processing.UnitsProcessed</b></span>
  <span>File <b>cfx_messages.jsonl</b></span>
</div>

<h2 id="1-truong">§1 · Các trường</h2>
<div class="table-wrap"><table>
<thead><tr><th>Trường</th><th>Ví dụ</th><th>Lấy từ</th></tr></thead>
<tbody>
<tr><td class="mono">MessageName</td><td class="mono">CFX.Production.Processing.UnitsProcessed</td><td>cố định</td></tr>
<tr><td class="mono">Source</td><td class="mono">Line1.Reflow</td><td>trạm có Seq vừa đổi</td></tr>
<tr><td class="mono">Serial</td><td class="mono">PCB2611230009</td><td><code>Line1.&lt;Trạm&gt;.SerialNumber</code></td></tr>
<tr><td class="mono">Result</td><td class="mono">FAIL</td><td><code>Line1.&lt;Trạm&gt;.Result</code></td></tr>
<tr><td class="mono">Measurement</td><td class="mono">PeakTemp</td><td>tên tag số đo của trạm</td></tr>
<tr><td class="mono">Value</td><td class="mono">252.1</td><td>giá trị tag số đo</td></tr>
<tr><td class="mono">TimeStamp</td><td class="mono">2026-11-23T14:13:31.88Z</td><td><code>SourceTimestamp</code> của SerialNumber (UTC)</td></tr>
</tbody></table></div>

<h2 id="2-vi-du">§2 · Ví dụ một bo qua 8 trạm</h2>
<pre><code>{"MessageName":"CFX.Production.Processing.UnitsProcessed","Source":"Line1.Printer","Serial":"PCB2611230009","Result":"PASS","Measurement":"AlignOffset","Value":"4.3","TimeStamp":"..."}
{"MessageName":"CFX.Production.Processing.UnitsProcessed","Source":"Line1.SPI","Serial":"PCB2611230009","Result":"PASS","Measurement":"SolderVolume","Value":"98.9","TimeStamp":"..."}
{"MessageName":"CFX.Production.Processing.UnitsProcessed","Source":"Line1.Mounter","Serial":"PCB2611230009","Result":"PASS","Measurement":"PickErrors","Value":"0","TimeStamp":"..."}
{"MessageName":"CFX.Production.Processing.UnitsProcessed","Source":"Line1.Reflow","Serial":"PCB2611230009","Result":"FAIL","Measurement":"PeakTemp","Value":"252.1","TimeStamp":"..."}
{"MessageName":"CFX.Production.Processing.UnitsProcessed","Source":"Line1.AOI","Serial":"PCB2611230009","Result":"FAIL","Measurement":"DefectCode","Value":"OVERHEAT","TimeStamp":"..."}
{"MessageName":"CFX.Production.Processing.UnitsProcessed","Source":"Line1.ICT","Serial":"PCB2611230009","Result":"PASS","Measurement":"FailedNets","Value":"0","TimeStamp":"..."}
{"MessageName":"CFX.Production.Processing.UnitsProcessed","Source":"Line1.Programming","Serial":"PCB2611230009","Result":"PASS","Measurement":"Checksum","Value":"0x4E8E","TimeStamp":"..."}
{"MessageName":"CFX.Production.Processing.UnitsProcessed","Source":"Line1.FCT","Serial":"PCB2611230009","Result":"FAIL","Measurement":"Current","Value":"121.7","TimeStamp":"..."}</code></pre>

<h2 id="3-cfx-that">§3 · CFX thật khác gì</h2>
<div class="table-wrap"><table>
<thead><tr><th></th><th>Demo</th><th>IPC-CFX thật</th></tr></thead>
<tbody>
<tr><td>Đường đi</td><td><code>BlockingCollection</code> trong một tiến trình</td><td>AMQP 1.0 tới broker (RabbitMQ...), nhiều hệ thống cùng nghe</td></tr>
<tr><td>Phong bì</td><td>Không</td><td><code>CFXEnvelope</code>: MessageName, Source (handle của máy), Target, TimeStamp, UniqueID, MessageBody</td></tr>
<tr><td>Nội dung UnitsProcessed</td><td>Một số đo</td><td>Danh sách unit, kết quả tổng, và các phép đo chi tiết</td></tr>
<tr><td>Sự kiện khác</td><td>-</td><td>WorkStarted, WorkCompleted, FaultOccurred, StationStateChanged, MaterialsInstalled...</td></tr>
<tr><td>Thư viện .NET</td><td>-</td><td>CFX SDK của IPC (NuGet <code>CFX</code>)</td></tr>
</tbody></table></div>
<p>Vì sao tách EAP ra tin nhắn: MES không cần biết máy nói OPC UA, SECS/GEM hay Modbus. EAP đổi mọi thứ về một dạng tin nhắn chung,
MES chỉ đọc tin nhắn. Thay máy hay thay giao thức thì chỉ sửa EAP.</p>
'''
    write("kien_truc/06_cfx.html", body=body)


# ---------------------------------------------------------------- 07
def database():
    body = '''
<p><code>mes.db</code> nằm cạnh exe, được tạo mới mỗi lần Connect. Câu SQL dùng ở đây chạy giống hệt trên SQL Server (trừ <code>ON CONFLICT</code> và <code>LIMIT</code>, xem bảng dưới).</p>
<h2 id="schema">Schema</h2>
<pre><code>CREATE TABLE Board (
    Serial      TEXT PRIMARY KEY,
    FinalResult TEXT,          -- PASS / FAIL, set by FCT
    DefectCode  TEXT
);
CREATE TABLE StationResult (
    Id          INTEGER PRIMARY KEY AUTOINCREMENT,
    Serial      TEXT NOT NULL,
    Station     TEXT NOT NULL, -- Printer ... FCT (8 stations)
    Result      TEXT NOT NULL,
    Measurement TEXT,
    Value       TEXT,
    Time        TEXT NOT NULL  -- ISO 8601, source timestamp
);
CREATE INDEX IX_StationResult_Serial ON StationResult(Serial);</code></pre>
<p><b>Board</b> là một dòng cho mỗi bo (kết quả cuối). <b>StationResult</b> là lịch sử: mỗi bo có tối đa 8 dòng, một dòng mỗi trạm.</p>

<h2 id="ghi">Ghi một kết quả</h2>
<pre><code>BEGIN;
INSERT INTO Board (Serial) VALUES (@s) ON CONFLICT(Serial) DO NOTHING;
INSERT INTO StationResult (Serial, Station, Result, Measurement, Value, Time) VALUES (...);
-- first failing station names the defect:
UPDATE Board SET DefectCode = @d WHERE Serial = @s AND DefectCode IS NULL;
-- only for FCT (last station):
UPDATE Board SET FinalResult = @r WHERE Serial = @s;
COMMIT;</code></pre>
<p>Mọi tham số đều qua <code>@tham_số</code>, không ghép chuỗi. Màn hình đọc báo cáo trong lúc MES worker đang ghi, nên mọi lệnh của
<code>MesDatabase</code> đi qua một <code>lock</code>.</p>

<h2 id="bao-cao">Báo cáo</h2>
<div class="table-wrap"><table>
<thead><tr><th>Mục</th><th>SQL</th></tr></thead>
<tbody>
<tr><td>Yield</td><td class="mono">SELECT COUNT(*), SUM(CASE WHEN FinalResult='PASS' THEN 1 ELSE 0 END) FROM Board WHERE FinalResult IS NOT NULL</td></tr>
<tr><td>NG theo trạm</td><td class="mono">SELECT Station, COUNT(*), SUM(CASE WHEN Result='FAIL' THEN 1 ELSE 0 END) FROM StationResult GROUP BY Station</td></tr>
<tr><td>Pareto lỗi</td><td class="mono">SELECT DefectCode, COUNT(*) FROM Board WHERE FinalResult='FAIL' GROUP BY DefectCode ORDER BY COUNT(*) DESC</td></tr>
<tr><td>Truy xuất</td><td class="mono">SELECT Station, Result, Measurement, Value FROM StationResult WHERE Serial=@s ORDER BY Id</td></tr>
</tbody></table></div>
<p>Tab MES tự làm mới báo cáo mỗi 2 s. Truy xuất lấy bo NG mới nhất.</p>

<h2 id="sql-server">Chuyển sang SQL Server</h2>
<div class="table-wrap"><table>
<thead><tr><th>SQLite</th><th>SQL Server</th></tr></thead>
<tbody>
<tr><td class="mono">Microsoft.Data.Sqlite</td><td class="mono">Microsoft.Data.SqlClient</td></tr>
<tr><td class="mono">INTEGER PRIMARY KEY AUTOINCREMENT</td><td class="mono">INT IDENTITY(1,1) PRIMARY KEY</td></tr>
<tr><td class="mono">ON CONFLICT(Serial) DO NOTHING</td><td class="mono">IF NOT EXISTS (...) INSERT ... hoặc MERGE</td></tr>
<tr><td class="mono">LIMIT 1</td><td class="mono">TOP 1</td></tr>
<tr><td class="mono">TEXT</td><td class="mono">NVARCHAR(n) · DATETIME2 cho Time</td></tr>
</tbody></table></div>
'''
    write("kien_truc/07_database.html", "Database và báo cáo", body, "sql, traceability")


# ---------------------------------------------------------------- 07
def giao_dien():
    body = '''
<p>Tab đầu, <b>CONNECTIONS</b>, gom mọi kết nối về một chỗ; ba tab sau đi theo đúng chuỗi trong nhà máy: <b>máy → EAP → MES</b>.
Khung theo Hansol ACDC Power Writer: tab chữ in hoa có gạch chân xanh, khối nội dung dạng card, thanh dưới cùng có bản quyền và đồng hồ.
Góc phải thanh tab có ba đèn: <b>Line</b> (line và các server máy đang chạy), <b>EAP / MES</b> (EAP đã nối) và <b>Browser</b> (tab duyệt đang nối).
Mọi trang được tạo một lần và giữ nguyên, nên chuyển tab không làm dừng line, EAP hay MES.</p>
<div class="table-wrap"><table>
<thead><tr><th>Tab</th><th>Vai trong nhà máy</th><th>Thấy line qua</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>CONNECTIONS</b></td><td>Tab con LINKS: bật / tắt 8 server máy và gateway, nối EAP; tab con OPC UA BROWSER: công cụ của kỹ sư, kiểu UaExpert</td><td>Bộ nhớ + OPC UA</td></tr>
<tr><td class="nowrap"><b>SMT LINE</b></td><td>8 máy và người vận hành ở đầu line</td><td>Bộ nhớ (từ bên trong)</td></tr>
<tr><td class="nowrap"><b>EAP</b></td><td>Chương trình nối máy với MES: lệnh từ xa, thu kết quả và event</td><td>OPC UA</td></tr>
<tr><td class="nowrap"><b>MES</b></td><td>Nhận tin CFX, lưu SQL, báo cáo, luật interlock</td><td>Chỉ qua tin nhắn của EAP</td></tr>
</tbody></table></div>

<h2 id="connections">Tab CONNECTIONS</h2>
<figure class="diagram"><img src="../assets/img/connections_tab.png" alt="CONNECTIONS tab, LINKS sub-tab, Direct" style="max-width:100%"><figcaption>Tab con LINKS, EAP chọn Direct: mọi thứ cần bật, tắt, nối ở một chỗ; sơ đồ dưới vẽ 8 máy nối thẳng vào EAP.</figcaption></figure>
<div class="table-wrap"><table>
<thead><tr><th>Vùng</th><th>Nội dung</th><th>Nguồn</th></tr></thead>
<tbody>
<tr><td>Chuỗi trên cùng</td><td>Machine servers (x/8) → Gateway (máy đã nối x/8) → EAP (máy với tới x/8, Direct / Gateway) → MES (yield), mỗi khối một đèn</td><td>ViewModel</td></tr>
<tr><td>Machine servers</td><td>Start Server / Stop Server, tổng session; 8 dòng: đèn, tên, URL, số session, trạng thái máy, ô <b>Online</b> (bỏ chọn = rút cáp mạng, máy vẫn chạy)</td><td><code>SmtLineHost</code></td></tr>
<tr><td>Gateway</td><td>Chỉ chạy khi EAP chọn <b>Gateway</b> (đổi sang Direct là gateway tắt); URL, số máy gateway nối được, đèn link của gateway tới từng máy</td><td><code>GatewayHost</code></td></tr>
<tr><td>EAP</td><td>Chọn <b>Direct / Gateway</b> (cũng là bật / tắt gateway), Connect / Disconnect, trạng thái line do EAP tính, SECURITY, USER; 8 máy EAP với tới (OFFLINE khi mất liên lạc)</td><td><code>MesClient</code></td></tr>
<tr><td>Topology</td><td>Sơ đồ sống của đường EAP đang chọn: <b>Direct</b> = 8 máy → EAP → MES; <b>Gateway</b> = 8 máy → Gateway → EAP (1 session) → MES.
Đường xanh liền = đang nối, xám đứt nét = chưa nối hoặc đã rớt; khung máy xanh khi server của máy đang lên. Đổi lựa chọn Direct / Gateway thì sơ đồ đổi theo ngay, kể cả trước khi Connect, và gateway được bật / tắt theo</td><td>ViewModel</td></tr>
<tr><td>Hai log</td><td>Log server (máy, gateway) và log EAP (link, lời gọi)</td><td>-</td></tr>
<tr><td>Tab con OPC UA BROWSER</td><td>Thanh kết nối riêng (endpoint, Sign &amp; Encrypt, user, password) rồi cây node, Read / Write / Call / Monitor, event</td><td><code>OpcUaClient</code></td></tr>
</tbody></table></div>
<figure class="diagram"><img src="../assets/img/connections_gateway.png" alt="CONNECTIONS tab, Gateway, AOI offline" style="max-width:100%"><figcaption>EAP chọn Gateway, server của AOI vừa bị tắt: sơ đồ có thêm khối Gateway, đường AOI chuyển xám, line PARTIAL, AOI OFFLINE ở khối EAP.</figcaption></figure>
<p>Stop Server chạy ở luồng nền và dừng 9 server song song, nên cửa sổ không bị đứng. Server của demo đặt <code>ShutdownDelay = 0</code>: mặc định thư viện báo cho client rồi chờ 5 s trước khi tắt.</p>

<h2 id="line">Tab SMT LINE</h2>
<figure class="diagram"><img src="../assets/img/line_tab.png" alt="SMT LINE tab" style="max-width:100%"><figcaption>Line nhìn từ xưởng: đọc thẳng bộ nhớ mỗi 300 ms, <b>không</b> qua OPC UA. Máy trống thì thẻ mờ xám.</figcaption></figure>
<div class="table-wrap"><table>
<thead><tr><th>Vùng</th><th>Nội dung</th><th>Nguồn</th></tr></thead>
<tbody>
<tr><td>Toolbar</td><td>Chỉ trạng thái: số server máy đang lên (x/8), namespace, tổng session, gateway; bật / tắt ở tab CONNECTIONS</td><td><code>SmtLineHost</code>, <code>GatewayHost</code></td></tr>
<tr><td>Đầu line (người vận hành)</td><td>Công tắc BOARD FEED MANUAL / AUTO, nút <b>Load PCB</b>, số bo trong buffer (x / 5); chỉ có trong bộ mô phỏng</td><td><code>SmtLineHost.SetManual / LoadBoard</code></td></tr>
<tr><td>Line1</td><td>Trạng thái, takt, OK, NG, băng alarm; 8 thẻ máy một hàng: bo đang nằm trong máy (Current serial, PROCESSING / PASS / FAIL, số đo, tiến độ);
dưới cùng là đèn và cổng server, trạng thái máy</td><td><code>LineSimulator.Slots()</code></td></tr>
<tr><td>Address spaces</td><td>Mọi biến của 8 server máy: server, NodeId, kiểu, quyền, giá trị, timestamp</td><td><code>GetTags()</code></td></tr>
<tr><td>Server log</td><td>Khởi động, Write, Call, Alarm (mới nhất ở trên)</td><td>event <code>SmtLineHost.Log</code></td></tr>
</tbody></table></div>

<h2 id="eap">Tab EAP</h2>
<figure class="diagram"><img src="../assets/img/eap_tab.png" alt="EAP tab" style="max-width:100%"><figcaption>EAP chế độ Direct: 8 link, line RUNNING khi cả 8 máy chạy.</figcaption></figure>
<div class="table-wrap"><table>
<thead><tr><th>Vùng</th><th>Nội dung</th><th>Dịch vụ OPC UA</th></tr></thead>
<tbody>
<tr><td>Toolbar</td><td>Start Line, Stop Line, Reset Alarm (gửi tới từng máy) · TaktTime + Write (Printer) · Recipe + Load (mọi máy); kết nối ở tab CONNECTIONS</td><td>Call, Write</td></tr>
<tr><td>Line1</td><td><b>EAP tự tính</b> từ 8 máy: ALARM nếu có máy alarm, RUNNING nếu cả 8 chạy, PARTIAL nếu chỉ một số chạy, STOPPED, OFFLINE; takt, OK, NG, LINK (Direct / Gateway), số máy online, recipe (MIXED nếu khác nhau), SECURITY, USER</td><td>Subscription</td></tr>
<tr><td>8 máy</td><td>Mỗi máy: đèn kết nối (xanh / đỏ), trạng thái, recipe</td><td>Link / tag <code>Online</code></td></tr>
<tr><td>Collected results</td><td>Mỗi lần <code>Seq</code> của một trạm đổi: EAP đọc 3 giá trị, dựng tin CFX, gửi cho MES</td><td>Subscription + Read</td></tr>
<tr><td>Events from the line</td><td>Event của server với nhãn HIGH / MEDIUM / LOW</td><td>Event</td></tr>
<tr><td>EAP log</td><td>Kết nối từng link, mất / nối lại, mọi lời gọi và StatusCode, "missed N result(s)"</td><td>-</td></tr>
</tbody></table></div>
<figure class="diagram"><img src="../assets/img/eap_gateway_offline.png" alt="EAP tab, gateway mode, one machine offline" style="max-width:100%"><figcaption>Chế độ Gateway, server của AOI vừa bị tắt: gateway báo "AOI unreachable", đèn AOI đỏ, line PARTIAL, online 7/8.</figcaption></figure>

<h2 id="mes">Tab MES</h2>
<figure class="diagram"><img src="../assets/img/mes_tab.png" alt="MES tab" style="max-width:100%"><figcaption>MES không nói chuyện với máy: chỉ nhận tin nhắn của EAP, lưu SQL và ra luật.</figcaption></figure>
<div class="table-wrap"><table>
<thead><tr><th>Vùng</th><th>Nội dung</th><th>Nguồn</th></tr></thead>
<tbody>
<tr><td>Toolbar</td><td>Hai luật MES (auto reset alarm, interlock), Refresh report, Clear inbox</td><td>-</td></tr>
<tr><td>Tóm tắt</td><td>Yield, số bo PASS / FAIL</td><td>SQLite</td></tr>
<tr><td>MES inbox</td><td>Tin CFX đã lưu, mới nhất ở trên</td><td>tin nhắn từ EAP</td></tr>
<tr><td>MES log</td><td>Bo đóng kết quả ở FCT, interlock, lỗi ghi database</td><td>-</td></tr>
<tr><td>MES report</td><td>NG theo trạm, Pareto lỗi, truy xuất bo NG mới nhất</td><td>SQLite</td></tr>
</tbody></table></div>
<div class="callout quote"><p><strong>So các tab:</strong> giá trị trên tab SMT LINE là giá trị gốc; tab EAP nhận cùng giá trị đó sau một vòng OPC UA, tab MES sau thêm một hàng đợi.
Lệch nhau vài trăm ms là bình thường (chu kỳ lấy mẫu 100 ms, gửi 200 ms). Luật của MES (interlock) đi ngược về line <b>qua EAP</b>, như trong nhà máy thật.</p></div>

<h2 id="browser">Tab con OPC UA BROWSER</h2>
<figure class="diagram"><img src="../assets/img/browser_tab.png" alt="OPC UA BROWSER tab" style="max-width:100%"><figcaption>Client đa năng: không biết gì về line, chỉ Browse rồi Read, Write, Call, Monitor.</figcaption></figure>
<p>Nằm trong tab CONNECTIONS. Nó nối server như một công cụ ngoài (kiểu UaExpert), có thanh kết nối riêng với ô chọn mã hóa và user. Các vùng và bài tập: <a href="../opc_ua/08_thuc_hanh.html">OPC UA Browser Tab</a>.</p>
'''
    write("kien_truc/08_giao_dien.html", body=body)


# ---------------------------------------------------------------- 08
def gioi_han():
    body = '''
<p>Đây là bàn thử mô phỏng, không phải hệ thống sản xuất. Những điểm dưới đây khác với hệ thống thật, hoặc chưa được kiểm chứng.</p>
<div class="table-wrap"><table>
<thead><tr><th>Điểm</th><th>Trong demo</th><th>Hệ thống thật</th></tr></thead>
<tbody>
<tr><td>Bảo mật</td><td>Hai endpoint None và SignAndEncrypt (Basic256Sha256); user <code>operator</code> với mật khẩu viết cứng; tự chấp nhận mọi chứng chỉ</td><td>Tắt endpoint None, trust list được duyệt (CA / GDS), user và role từ hệ thống đăng nhập công ty, audit</td></tr>
<tr><td>Alarm</td><td>Hai biến Alarm.Active / Message + một event thường</td><td>Alarms &amp; Conditions: Acknowledge, ConditionRefresh</td></tr>
<tr><td>Mất kết nối</td><td>Mỗi link tự nối lại sau 3 s với session mới; kết quả làm trong lúc mất chỉ còn đọc được bo mới nhất (có log "missed")</td><td>Kích hoạt lại session cũ, Republish thông báo bị lỡ; máy hoặc gateway có bộ đệm lưu-chuyển-tiếp (store and forward)</td></tr>
<tr><td>Gateway</td><td>Chạy cùng tiến trình, chép giá trị và chuyển tiếp lệnh</td><td>Thiết bị hoặc service riêng, có lịch sử, có dự phòng</td></tr>
<tr><td>Message broker</td><td>Hàng đợi trong tiến trình (<code>BlockingCollection</code>)</td><td>IPC-CFX gửi qua AMQP (RabbitMQ); IoT thường dùng MQTT</td></tr>
<tr><td>Database</td><td>SQLite, tạo mới mỗi lần Connect</td><td>SQL Server / Oracle, giữ lâu dài, có sao lưu</td></tr>
<tr><td>Máy</td><td>Giả lập, lỗi ngẫu nhiên theo tỷ lệ</td><td>SPI, mounter, lò, AOI thật; giao thức của từng hãng</td></tr>
<tr><td>Bo hỏng</td><td>Đi tiếp tới FCT để minh họa truy xuất</td><td>Thường bị lấy ra ngay tại trạm báo NG</td></tr>
<tr><td>Chuẩn máy - host</td><td>Chỉ OPC UA</td><td>Có thể thêm SECS/GEM (HSMS), IPC-HERMES-9852 giữa các máy</td></tr>
</tbody></table></div>

<h2 id="chua-kiem">Chưa kiểm chứng</h2>
<ul>
<li><b>Interlock</b> chỉ chạy khi có 3 bo AOI FAIL liên tiếp. Với tỷ lệ lỗi hiện tại việc này hiếm, các lần chạy thử chưa gặp.</li>
<li>Khi người dùng bấm Stop Line trong 3 s sau một alarm, luật auto reset vẫn gọi <code>Start()</code> và line chạy lại. Tắt ô <i>Auto reset alarm</i> nếu muốn dừng hẳn.</li>
<li>Chưa thử client ở máy khác (cần mở cổng 4840 - 4848 trên tường lửa và đổi <code>localhost</code> trong danh sách máy của <code>MesClient</code> và <code>LineLayout</code>).</li>
</ul>

<h2 id="mo-rong">Hướng mở rộng</h2>
<ul>
<li>Gửi <code>CfxMessage</code> qua RabbitMQ (AMQP) hoặc MQTT thay cho hàng đợi trong tiến trình.</li>
<li>Thêm OPC UA <b>Alarm &amp; Condition</b> thay cho biến <code>Alarm.Active</code> (event thường đã có).</li>
<li>Nối lại bằng cách kích hoạt lại session cũ và Republish, để không mất kết quả (xem <a href="../opc_ua/03_ket_noi.html#mat-ket-noi">Channel &amp; Session</a>).</li>
<li>Chuyển database sang SQL Server (xem <a href="07_database.html#sql-server">Database và báo cáo</a>).</li>
<li>Nối thử bằng UaExpert để đối chiếu với tab con OPC UA BROWSER.</li>
</ul>
'''
    write("kien_truc/09_gioi_han.html", "Giới hạn và việc còn mở", body, "limits, todo")


def build():
    boi_canh(); phan_tang(); address_space(); mot_bo(); pipeline(); cfx(); database(); giao_dien(); gioi_han()
    section_index("kien_truc/kien_truc.html", "<p>Chín trang về cách demo được dựng: bối cảnh, phân tầng, address space, mô phỏng bo, pipeline, tin nhắn CFX, database, giao diện và giới hạn.</p>", "architecture")
