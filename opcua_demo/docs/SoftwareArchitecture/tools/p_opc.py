"""OPC UA chapter: the protocol itself, explained with pseudo-code (no C#).
Prose is Vietnamese; text inside the drawings is English."""
from frame import write, section_index
from svg import box, arrow, label, heading, figure
from p_sd import sequence_svg


# ---------------------------------------------------------------- drawings

def stack_svg():
    rows = [
        ("7", "Application", ("Services", "Browse · Read · Write · Call · Subscribe"), ("DataSetMessages", "published values and events")),
        ("6", "Presentation", ("Encoding", "UA Binary · JSON · XML"), ("Encoding", "UADP · JSON")),
        ("5", "Session", ("SecureChannel + Session", "framing: UA TCP · HTTPS · WebSocket"), ("Message security", "group keys · MQTT / AMQP broker")),
        ("4", "Transport", ("TCP", "port 4840"), ("UDP multicast  or  TCP", "UDP for UADP · TCP to the broker")),
        ("3", "Network", ("IP", ""), ("IP  or  none", "UADP can sit straight on Ethernet")),
        ("1-2", "Link", ("Ethernet · Wi-Fi", ""), ("Ethernet", "TSN for hard real time")),
    ]
    x0, x1, x2, w0, w = 20, 160, 520, 124, 340
    top, h, gap = 44, 50, 8
    g = heading(x0 + w0 / 2, 26, "OSI (approx.)", "middle", "var(--ink-3)", 12)
    g += heading(x1 + w / 2, 26, "Client / Server  (this demo)", "middle")
    g += heading(x2 + w / 2, 26, "PubSub", "middle", "var(--ink-2)")
    for i, (num, name, cs, ps) in enumerate(rows):
        y = top + i * (h + gap)
        g += box(x0, y, w0, h, num, name, center=True, fill="var(--bg)")
        g += box(x1, y, w, h, cs[0], cs[1], strong=True, center=True)
        g += box(x2, y, w, h, ps[0], ps[1], dashed=True, center=True)
    H = top + len(rows) * (h + gap) + 6
    return figure(880, H, "OPC UA layers: services, encoding, security and transport mappings for client/server and for PubSub, next to the OSI layers",
                  g, "<b>OPC UA nằm ở tầng ứng dụng</b>, phần dưới là các cách ánh xạ (mapping). Cột trái viền sáng là đường demo đi: "
                  "Services → UA Binary → SecureChannel → opc.tcp → TCP. Ánh xạ sang OSI chỉ là gần đúng.")


def node_svg():
    g = ""
    g += box(20, 150, 150, 54, "Printer", "Object")
    g += box(340, 40, 200, 54, "TaktTime", "Variable · Double · Read/Write")
    g += box(340, 150, 200, 54, "LoadRecipe", "Method")
    g += box(340, 260, 200, 54, "Status", "Variable · String · Read")
    g += box(680, 40, 200, 54, "BaseDataVariableType", "VariableType")
    g += box(680, 130, 200, 40, "InputArguments", "")
    g += box(680, 190, 200, 40, "OutputArguments", "")
    # Line1 -> three children through one trunk at x=210
    g += '<path d="M170 177 L210 177" stroke="currentColor" stroke-width="1.4" fill="none"/>\n'
    g += '<path d="M210 67 L210 287" stroke="currentColor" stroke-width="1.4" fill="none"/>\n'
    for y in (67, 177, 287):
        g += arrow(f"M210 {y} L338 {y}")
        g += label(274, y - 7, "HasComponent")
    # TaktTime -> its type
    g += arrow("M540 67 L678 67")
    g += label(609, 60, "HasTypeDefinition")
    # LoadRecipe -> its two argument properties
    g += '<path d="M540 177 L600 177" stroke="currentColor" stroke-width="1.4" fill="none"/>\n'
    g += '<path d="M600 150 L600 210" stroke="currentColor" stroke-width="1.4" fill="none"/>\n'
    g += arrow("M600 150 L678 150")
    g += arrow("M600 210 L678 210")
    g += label(639, 143, "HasProperty")
    g += label(639, 203, "HasProperty")
    return figure(900, 330, "Node anatomy: object Printer has components TaktTime, LoadRecipe and Status; TaktTime has a type definition; LoadRecipe has input and output argument properties",
                  g, "<b>Node nối với node bằng reference có tên.</b> Mũi tên đi từ nguồn tới đích; chữ trên mũi tên là loại reference.")


def event_chain_svg():
    names = [("Reflow station", "peak > 250 degC"), ("Server object", "i=2253 · EventNotifier"),
             ("EventFilter", "Time · Severity · Message"), ("Publish", "same queue as data"),
             ("MES log", "[EVENT HIGH] ...")]
    g, x, w, step = "", 20, 150, 186
    for i, (t, s) in enumerate(names):
        g += box(x + i * step, 30, w, 56, t, s, strong=(i == 2), center=True)
        if i:
            g += arrow(f"M{x + i * step - 36} 58 L{x + i * step - 2} 58")
    return figure(20 + 4 * step + w + 20, 116, "Event path: the station raises an event on the Server object, the EventFilter picks fields, Publish carries it, the MES writes it to its log",
                  g, "<b>Một event đi qua line.</b> EventFilter chọn trường nào được gửi; event đi chung đường Publish với thay đổi dữ liệu.")


def session_svg():
    parts = [("c", "EAP link", "OPC UA client"), ("s", "Reflow server", "opc.tcp :4844")]
    steps = [
        ("frame", "discovery: throw-away channel, no security", 6),
        ("call", "c", "s", "TCP connect, HEL (buffer sizes)"),
        ("reply", "s", "c", "ACK (agreed sizes)"),
        ("call", "c", "s", "OPN  OpenSecureChannel  mode=None"),
        ("call", "c", "s", "GetEndpoints"),
        ("reply", "s", "c", "endpoints + server certificate"),
        ("call", "c", "s", "CLO"),
        ("frame", "session: new channel, SignAndEncrypt · Basic256Sha256", 8),
        ("call", "c", "s", "HEL"),
        ("reply", "s", "c", "ACK"),
        ("call", "c", "s", "OPN  client certificate + client nonce"),
        ("reply", "s", "c", "OPN  server nonce  (both derive keys)"),
        ("call", "c", "s", "CreateSession(client nonce)"),
        ("reply", "s", "c", "session id, server nonce, server signature"),
        ("call", "c", "s", "ActivateSession(signature, UserName token)"),
        ("reply", "s", "c", "Good"),
        ("call", "c", "s", "MSG  Read · Write · Call · Publish ..."),
        ("call", "c", "s", "CloseSession, CLO"),
    ]
    return sequence_svg("svg-session", parts, steps,
                        "<b>Hai kênh.</b> Kênh đầu chỉ để hỏi danh sách endpoint; kênh thứ hai mới mã hóa và mang session.",
                        "Sequence: discovery over an unsecured channel, then a secure channel, CreateSession, ActivateSession, service calls and close",
                        col=330)


def publish_svg():
    parts = [("c", "Client", "subscriber"), ("s", "Server", "subscription")]
    steps = [
        ("call", "c", "s", "CreateSubscription(publishing 200 ms)"),
        ("reply", "s", "c", "subscription id + revised values"),
        ("call", "c", "s", "CreateMonitoredItems(8 x Seq, sampling 100 ms)"),
        ("call", "c", "s", "Publish  (nothing to ack)"),
        ("call", "c", "s", "Publish  (spare request)"),
        ("self", "s", "sample every 100 ms: no change"),
        ("reply", "s", "c", "keep-alive (no data)"),
        ("call", "c", "s", "Publish  (refill)"),
        ("self", "s", "AOI.Seq 41 -> 42"),
        ("reply", "s", "c", "NotificationMessage #1: AOI.Seq = 42"),
        ("call", "c", "s", "Publish  (ack #1)"),
        ("self", "s", "drop #1 from the resend queue"),
        ("frame", "alt: client sees #3 after #1, #2 was lost", 2),
        ("call", "c", "s", "Republish(#2)"),
        ("reply", "s", "c", "NotificationMessage #2"),
    ]
    return sequence_svg("svg-publish", parts, steps,
                        "<b>Server không tự mở kết nối về client.</b> Client gửi sẵn vài Publish; server giữ lại và chỉ trả lời khi có dữ liệu hoặc tới hạn keep-alive.",
                        "Sequence: create subscription and monitored items, queue Publish requests, keep-alive, a notification, acknowledgement, and Republish of a lost message",
                        col=330)


# ---------------------------------------------------------------- pages

def tong_quan():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Một ngôn ngữ chung để máy nói với phần mềm, không phụ thuộc hãng và hệ điều hành.</em></p>
<p><b>OPC UA</b> (Open Platform Communications Unified Architecture, chuẩn IEC 62541) là giao thức <b>tầng ứng dụng</b>.
Nó gồm ba phần tách rời nhau:</p>
<ol>
<li><b>Mô hình thông tin</b> (address space): dữ liệu của máy được bày thành một cây node có tên, có kiểu, có quan hệ.</li>
<li><b>Dịch vụ</b> (services): những câu client được phép hỏi server: Browse, Read, Write, Call, Subscribe...
Dịch vụ được định nghĩa trừu tượng, chưa nói gì tới byte trên dây.</li>
<li><b>Ánh xạ</b> (mappings): cách mã hóa dịch vụ thành byte (Binary, JSON, XML), cách bảo mật, và chạy trên đường truyền nào (TCP, HTTPS, WebSocket, MQTT, UDP).</li>
</ol>
<p>Vì tách như vậy, cùng một cây node và cùng các dịch vụ có thể chạy trên nhiều tầng vận chuyển khác nhau.
Modbus thì ngược lại: địa chỉ thanh ghi, mã hàm và khung truyền gắn chặt với nhau.</p>

<h2 id="tang">§1 · Nằm ở tầng nào</h2>
''' + stack_svg() + '''
<div class="table-wrap"><table>
<thead><tr><th>Ánh xạ</th><th>URL</th><th>Chạy trên</th><th>Dùng khi</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>UA TCP Binary</b></td><td class="mono">opc.tcp://host:4840</td><td>TCP</td><td>Phổ biến nhất: PLC, máy, SCADA, MES. Demo dùng cái này.</td></tr>
<tr><td class="nowrap">HTTPS</td><td class="mono">opc.https://host</td><td>HTTP, TLS, TCP</td><td>Qua firewall công ty, gọi từ hệ thống IT.</td></tr>
<tr><td class="nowrap">WebSocket</td><td class="mono">opc.wss://host</td><td>WebSocket, TLS, TCP</td><td>Client chạy trong trình duyệt.</td></tr>
<tr><td class="nowrap">PubSub MQTT / AMQP</td><td>topic trên broker</td><td>TCP tới broker</td><td>Đẩy dữ liệu lên cloud, nhiều bên cùng nghe.</td></tr>
<tr><td class="nowrap">PubSub UADP</td><td>địa chỉ multicast</td><td>UDP, hoặc thẳng Ethernet</td><td>Máy nói với máy, chu kỳ ngắn; đi cùng TSN khi cần thời gian thực cứng.</td></tr>
</tbody></table></div>

<h2 id="hai-kieu">§2 · Hai kiểu giao tiếp</h2>
<div class="table-wrap"><table>
<thead><tr><th></th><th>Client / Server</th><th>PubSub (Part 14)</th></tr></thead>
<tbody>
<tr><td>Hình dạng</td><td>Một client mở session với một server, hỏi và nhận trả lời</td><td>Publisher phát, ai đăng ký thì nhận; không có session</td></tr>
<tr><td>Nhận thay đổi</td><td>Subscription trong session</td><td>DataSetMessage phát theo chu kỳ</td></tr>
<tr><td>Ghi, gọi lệnh</td><td>Có: Write, Call</td><td>Không: chỉ phát dữ liệu</td></tr>
<tr><td>Bảo mật</td><td>Chứng chỉ từng cặp client-server</td><td>Khóa chung của nhóm, phát từ Security Key Server</td></tr>
<tr><td>Hợp với</td><td>EAP, MES, SCADA, HMI đọc và ra lệnh cho máy</td><td>Gửi số liệu ra nhiều nơi, máy với máy</td></tr>
</tbody></table></div>
<p>EAP cần ra lệnh cho máy (start, stop, nạp recipe) và cần biết lệnh có được nhận không, nên dùng client / server. Demo chỉ dùng kiểu này.</p>

<h2 id="classic">§3 · OPC Classic và OPC UA</h2>
<div class="table-wrap"><table>
<thead><tr><th></th><th>OPC Classic (DA, HDA, A&amp;E)</th><th>OPC UA</th></tr></thead>
<tbody>
<tr><td>Ra đời</td><td>1996</td><td>2008</td></tr>
<tr><td>Chạy trên</td><td>COM / DCOM của Windows</td><td>Mọi hệ điều hành, cả vi điều khiển và PLC</td></tr>
<tr><td>Phạm vi</td><td>Ba chuẩn riêng: giá trị hiện tại (DA), lịch sử (HDA), alarm và event (A&amp;E)</td><td>Một chuẩn gom cả ba, thêm method và mô hình thông tin</td></tr>
<tr><td>Dữ liệu</td><td>Danh sách tag phẳng</td><td>Cây node có kiểu và quan hệ</td></tr>
<tr><td>Bảo mật</td><td>Theo cấu hình DCOM, khó qua firewall</td><td>Chứng chỉ, mã hóa, user; một cổng TCP</td></tr>
</tbody></table></div>
<p>Nhà máy cũ vẫn còn OPC DA server; cách thường gặp là đặt một <b>wrapper / gateway</b> đổi DA sang UA.</p>

<h2 id="so-sanh">§4 · So với các giao thức khác ở xưởng</h2>
<div class="table-wrap"><table>
<thead><tr><th></th><th>Modbus RTU / TCP</th><th>Giao thức PLC (MC, Cnet...)</th><th>SECS/GEM (HSMS)</th><th>OPC UA</th></tr></thead>
<tbody>
<tr><td>Địa chỉ</td><td>Số thanh ghi (40001...)</td><td>Thiết bị PLC (D100, %MW...)</td><td>Mã tin SxFy, CEID, SVID</td><td>Tên node có nghĩa</td></tr>
<tr><td>Kiểu dữ liệu</td><td>16 bit, tự ghép</td><td>Theo PLC</td><td>Có kiểu (SECS-II item)</td><td>Có kiểu, kể cả kiểu tự định nghĩa</td></tr>
<tr><td>Nhận thay đổi</td><td>Polling</td><td>Polling</td><td>Máy gửi event (S6F11)</td><td>Subscription, event</td></tr>
<tr><td>Lệnh</td><td>Ghi coil / thanh ghi</td><td>Ghi bit</td><td>Remote command (S2F41)</td><td>Method có tham số, có kết quả</td></tr>
<tr><td>Tự mô tả</td><td>Không: cần bảng địa chỉ</td><td>Không</td><td>Một phần: hỏi danh sách SVID</td><td>Có: Browse ra cả cây</td></tr>
<tr><td>Bảo mật</td><td>Không</td><td>Không</td><td>Không (dựa vào mạng riêng)</td><td>Chứng chỉ, mã hóa, user</td></tr>
<tr><td>Hay gặp ở</td><td>Thiết bị nhỏ, cảm biến, biến tần</td><td>PLC một hãng</td><td>Bán dẫn, PCB, SMT đời cũ</td><td>Máy mới, PLC mới, SCADA, DCS</td></tr>
</tbody></table></div>

<h2 id="dac-ta">§5 · Bộ đặc tả</h2>
<p>Chuẩn chia thành nhiều phần (Part). Không cần đọc hết; các phần dưới đây là đủ để hiểu demo.</p>
<div class="table-wrap"><table>
<thead><tr><th>Part</th><th>Nói về</th><th>Trang này</th></tr></thead>
<tbody>
<tr><td class="mono">2</td><td>Mô hình bảo mật</td><td><a href="06_bao_mat.html">Security</a></td></tr>
<tr><td class="mono">3</td><td>Address space: node, attribute, reference</td><td><a href="02_address_space.html">Address Space &amp; Nodes</a></td></tr>
<tr><td class="mono">4</td><td>Các dịch vụ</td><td><a href="04_dich_vu.html">Services</a>, <a href="05_subscription.html">Subscriptions</a></td></tr>
<tr><td class="mono">5</td><td>Mô hình thông tin chuẩn: Server object, kiểu cơ bản</td><td><a href="02_address_space.html">Address Space &amp; Nodes</a></td></tr>
<tr><td class="mono">6</td><td>Ánh xạ: mã hóa, UA TCP, HTTPS, WebSocket</td><td><a href="03_ket_noi.html">Channel &amp; Session</a></td></tr>
<tr><td class="mono">9</td><td>Alarms &amp; Conditions</td><td><a href="07_su_kien.html">Events &amp; Alarms</a></td></tr>
<tr><td class="mono">14</td><td>PubSub</td><td>§2 ở trên</td></tr>
</tbody></table></div>
<p>Ngoài ra có <b>companion specification</b>: các nhóm ngành định nghĩa sẵn kiểu node cho máy của họ
(ví dụ Devices / DI, Machinery, ISA-95). Hai máy cùng theo một companion spec thì có cây node giống nhau, EAP nối máy mới gần như không phải sửa.</p>

<h2 id="mot-hay-nhieu">§6 · Một máy một server, hay gateway</h2>
<p>Trên line, mỗi máy (thường của một hãng khác) có PC hoặc PLC riêng; máy nào hỗ trợ OPC UA thì tự mở server của nó. Client nối theo hai cách:</p>
<div class="table-wrap"><table>
<thead><tr><th></th><th>Nối thẳng từng máy</th><th>Qua gateway (aggregating server)</th></tr></thead>
<tbody>
<tr><td>Client mở</td><td>Một session mỗi máy</td><td>Một session tới gateway; gateway mở một session mỗi máy</td></tr>
<tr><td>Cây node</td><td>Mỗi server một cây</td><td>Một cây gom tất cả, mỗi máy một nhánh</td></tr>
<tr><td>Máy mất liên lạc</td><td>Client thấy link đó đứt</td><td>Gateway báo bằng StatusCode (<code>BadNoCommunication</code>) và một tag Online</td></tr>
<tr><td>Ví dụ</td><td>EAP nối từng máy</td><td>Kepware, PLC của line, bộ gom của SCADA</td></tr>
</tbody></table></div>
<p>Demo có cả hai: 8 server máy ở <code>:4841</code> - <code>:4848</code> và gateway ở <code>:4840</code>; xem <a href="../kien_truc/03_address_space.html">Servers &amp; Gateway</a>.</p>
'''
    write("opc_ua/01_tong_quan.html", body=body)


def address_space():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Mọi thứ là node. Node có thuộc tính, và nối với node khác bằng reference.</em></p>
<p>Server không mở ra một bảng tag phẳng mà mở một <b>đồ thị</b> các node. Client đi theo reference để khám phá (Browse),
rồi đọc hay ghi thuộc tính (attribute) của từng node.</p>
''' + node_svg() + '''
<h2 id="node-class">§1 · Tám loại node (NodeClass)</h2>
<div class="table-wrap"><table>
<thead><tr><th>NodeClass</th><th>Là gì</th><th>Ví dụ trong demo</th></tr></thead>
<tbody>
<tr><td class="mono">Object</td><td>Một thứ có thật hoặc một thư mục: chứa biến, method, object con</td><td>Reflow (máy), Reflow.Alarm (folder), Line1 (gateway)</td></tr>
<tr><td class="mono">Variable</td><td>Mang một giá trị đọc / ghi được</td><td>Printer.TaktTime, AOI.Seq</td></tr>
<tr><td class="mono">Method</td><td>Một hàm gọi được trên object</td><td>Reflow.Start, Reflow.LoadRecipe</td></tr>
<tr><td class="mono">ObjectType</td><td>Khuôn của object</td><td>FolderType, BaseObjectType</td></tr>
<tr><td class="mono">VariableType</td><td>Khuôn của variable</td><td>BaseDataVariableType, PropertyType</td></tr>
<tr><td class="mono">DataType</td><td>Kiểu dữ liệu</td><td>Double, String, Int32, Boolean</td></tr>
<tr><td class="mono">ReferenceType</td><td>Loại quan hệ</td><td>HasComponent, HasProperty</td></tr>
<tr><td class="mono">View</td><td>Một góc nhìn thu gọn của cây</td><td>Demo không dùng</td></tr>
</tbody></table></div>

<h2 id="nodeid">§2 · NodeId và namespace</h2>
<p>Mỗi node có một <b>NodeId</b> duy nhất = <b>namespace index</b> + <b>định danh</b>. Định danh có bốn dạng:</p>
<div class="table-wrap"><table>
<thead><tr><th>Dạng</th><th>Viết</th><th>Ví dụ</th></tr></thead>
<tbody>
<tr><td>Số</td><td class="mono">i=</td><td class="mono">i=2253</td></tr>
<tr><td>Chuỗi</td><td class="mono">s=</td><td class="mono">ns=2;s=Printer.TaktTime</td></tr>
<tr><td>GUID</td><td class="mono">g=</td><td class="mono">ns=3;g=09087e75-8e5e-499b-954f-f2a9603db28a</td></tr>
<tr><td>Chuỗi byte</td><td class="mono">b=</td><td class="mono">ns=4;b=M/RbKBsRVkePCePcx24oRA==</td></tr>
</tbody></table></div>
<ul>
<li><b>Namespace 0</b> là của chuẩn OPC UA: <code>i=85</code> là thư mục Objects, <code>i=2253</code> là Server object,
<code>i=2255</code> là NamespaceArray. Mọi server đều có các node này với cùng NodeId.</li>
<li>Node của các server máy nằm trong namespace <code>urn:tng:smtline</code>, của gateway trong <code>urn:tng:smtline:gateway</code>. Server liệt kê các URI trong <b>NamespaceArray</b>; index là vị trí của URI trong mảng đó.</li>
<li><b>Index có thể đổi</b> giữa hai lần chạy hoặc hai server, URI thì không. Vì vậy client luôn tra index từ URI, không viết cứng <code>ns=2</code>:</li>
</ul>
<pre><code>uris = Read(i=2255)                       // NamespaceArray
ns   = uris.indexOf("urn:tng:smtline")    // thường là 2
takt = NodeId(ns, "Printer.TaktTime")</code></pre>

<h2 id="attribute">§3 · Attribute</h2>
<p>Node không có "giá trị" chung chung mà có một bộ <b>attribute</b> cố định theo NodeClass. Read và Write luôn nói rõ đọc attribute nào.</p>
<div class="table-wrap"><table>
<thead><tr><th>Attribute</th><th>Có ở</th><th>Nghĩa</th></tr></thead>
<tbody>
<tr><td class="mono">NodeId, NodeClass</td><td>mọi node</td><td>Định danh, loại node</td></tr>
<tr><td class="mono">BrowseName</td><td>mọi node</td><td>Tên dùng khi đi đường dẫn, có namespace: <code>2:TaktTime</code></td></tr>
<tr><td class="mono">DisplayName, Description</td><td>mọi node</td><td>Tên và mô tả hiện cho người, có thể đa ngôn ngữ</td></tr>
<tr><td class="mono">Value</td><td>Variable</td><td>Giá trị, kèm StatusCode và timestamp</td></tr>
<tr><td class="mono">DataType, ValueRank</td><td>Variable</td><td>Kiểu dữ liệu; vô hướng hay mảng</td></tr>
<tr><td class="mono">AccessLevel</td><td>Variable</td><td>Node cho đọc, ghi, đọc lịch sử...</td></tr>
<tr><td class="mono">UserAccessLevel</td><td>Variable</td><td>Như trên nhưng tính cho user đang đăng nhập</td></tr>
<tr><td class="mono">MinimumSamplingInterval</td><td>Variable</td><td>Server lấy mẫu nhanh nhất được bao nhiêu</td></tr>
<tr><td class="mono">Executable, UserExecutable</td><td>Method</td><td>Gọi được không; user này gọi được không</td></tr>
<tr><td class="mono">EventNotifier</td><td>Object</td><td>Object này có phát event không (Server object: có)</td></tr>
</tbody></table></div>

<h2 id="reference">§4 · Reference</h2>
<div class="table-wrap"><table>
<thead><tr><th>Reference</th><th>Nghĩa</th><th>Ví dụ</th></tr></thead>
<tbody>
<tr><td class="mono">Organizes</td><td>Thư mục chứa node (quan hệ lỏng)</td><td>Objects → Reflow</td></tr>
<tr><td class="mono">HasComponent</td><td>Là một phần của</td><td>Printer → TaktTime, Printer → Start</td></tr>
<tr><td class="mono">HasProperty</td><td>Thông tin mô tả thêm, không phải dữ liệu chính</td><td>LoadRecipe → InputArguments</td></tr>
<tr><td class="mono">HasTypeDefinition</td><td>Node này theo khuôn nào</td><td>TaktTime → BaseDataVariableType</td></tr>
<tr><td class="mono">HasSubtype</td><td>Kiểu con của kiểu</td><td>FolderType ← BaseObjectType</td></tr>
<tr><td class="mono">HasNotifier, HasEventSource</td><td>Đường đi của event</td><td>Server → các nguồn event</td></tr>
</tbody></table></div>
<p>Organizes, HasComponent và HasProperty là reference <b>phân cấp</b> (hierarchical): Browse theo chúng ra được cái cây mà ta thấy trong client.</p>

<h2 id="cay-demo">§5 · Cây node của demo</h2>
<p>Mỗi máy có server riêng. Một server máy, ví dụ <code>opc.tcp://localhost:4844/Reflow</code>:</p>
<pre><code>Objects (i=85)
├─ Server (i=2253)                    chuẩn: trạng thái server, NamespaceArray, nguồn event
└─ Reflow                             Object: chính cái máy
   ├─ Status        String  R        STOPPED / RUNNING / ALARM
   ├─ Recipe        String  R        MODEL_A / MODEL_B / MODEL_C
   ├─ SerialNumber  String  R        bo vừa làm xong
   ├─ Result        String  R        PASS / FAIL
   ├─ PeakTemp      Double  R        số đo của máy (mỗi máy một tag khác)
   ├─ Seq           Int32   R        tăng 1 sau khi máy ghi xong một bo
   ├─ Alarm         Folder ─ Active, Message
   ├─ Start()  Stop()  ResetAlarm()
   └─ LoadRecipe(Name: String) → (Loaded: Boolean, Previous: String)

Printer có thêm TaktTime (R/W); FCT có thêm Counter / OK, NG.</code></pre>
<p>Gateway <code>opc.tcp://localhost:4840/SmtLine</code> gom 8 cây đó dưới một gốc:</p>
<pre><code>Objects
└─ Line1
   ├─ MachinesOnline   Int32
   ├─ Printer          Online (Boolean) + mọi biến và method của máy Printer
   ├─ SPI ... FCT      giống vậy</code></pre>
<p>Chi tiết từng máy, cổng và gateway: <a href="../kien_truc/03_address_space.html">Servers &amp; Gateway</a> trong phần Kiến trúc.</p>
'''
    write("opc_ua/02_address_space.html", body=body)


def ket_noi():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Bốn lớp lồng nhau: kết nối TCP, kênh an toàn, phiên, rồi subscription.</em></p>
<div class="table-wrap"><table>
<thead><tr><th>Lớp</th><th>Mở bằng</th><th>Sống bao lâu</th><th>Mang gì</th></tr></thead>
<tbody>
<tr><td><b>TCP connection</b></td><td>HEL / ACK</td><td>Tới khi đứt mạng</td><td>Byte</td></tr>
<tr><td><b>SecureChannel</b></td><td>OpenSecureChannel (OPN)</td><td>Khóa đổi định kỳ (token lifetime)</td><td>Tin nhắn đã ký / mã hóa</td></tr>
<tr><td><b>Session</b></td><td>CreateSession + ActivateSession</td><td>Theo session timeout; <b>sống qua</b> lúc đứt kênh</td><td>Danh tính user, các lời gọi dịch vụ</td></tr>
<tr><td><b>Subscription</b></td><td>CreateSubscription</td><td>Theo lifetime count</td><td>Thông báo thay đổi, event</td></tr>
</tbody></table></div>
<p>Tách lớp như vậy để khi mạng chập chờn, client chỉ cần mở lại TCP và kênh, rồi gắn <b>lại</b> session cũ;
subscription và dữ liệu đang chờ không mất.</p>

<h2 id="endpoint">§1 · Endpoint</h2>
<p>Một server có thể mở nhiều <b>endpoint</b>. Mỗi endpoint là một tổ hợp: URL + chế độ bảo mật + thuật toán + các kiểu đăng nhập được nhận + chứng chỉ của server.
Demo có 9 server (8 máy và gateway); server nào cũng mở hai endpoint trên cùng một URL, ví dụ máy Reflow:</p>
<div class="table-wrap"><table>
<thead><tr><th>URL</th><th>Security mode</th><th>Policy</th><th>User token</th></tr></thead>
<tbody>
<tr><td class="mono">opc.tcp://localhost:4844/Reflow</td><td class="mono">None</td><td class="mono">None</td><td>Anonymous, UserName</td></tr>
<tr><td class="mono">opc.tcp://localhost:4844/Reflow</td><td class="mono">SignAndEncrypt</td><td class="mono">Basic256Sha256</td><td>Anonymous, UserName</td></tr>
</tbody></table></div>

<h2 id="trinh-tu">§2 · Trình tự kết nối</h2>
''' + session_svg() + '''
<pre><code>// 1. hỏi server có những endpoint nào (trên một kênh không mã hóa, chỉ để hỏi)
endpoints = GetEndpoints("opc.tcp://localhost:4844/Reflow")
ep = chọn(endpoints, mode = SignAndEncrypt, policy = Basic256Sha256)

// 2. có tin chứng chỉ server không?
if ep.serverCertificate not in trustList: từ chối  (hoặc hỏi người dùng)

// 3. mở kênh an toàn: trao nonce, hai bên tự tính ra khóa đối xứng
channel = OpenSecureChannel(ep, clientCertificate, clientNonce)

// 4. tạo phiên; server ký để chứng minh nó giữ private key của chứng chỉ
s = CreateSession(channel, clientNonce, timeout = 60 s)
verify(s.serverSignature, ep.serverCertificate, clientCertificate + clientNonce)

// 5. kích hoạt phiên với danh tính người dùng
//    mật khẩu được mã hóa bằng khóa công khai của server, kèm serverNonce để không phát lại được
token = UserName("operator", encrypt(password + s.serverNonce, ep.serverCertificate))
ActivateSession(s, clientSignature, token)

// 6. tra namespace rồi làm việc
ns = Read(NamespaceArray).indexOf("urn:tng:smtline")</code></pre>

<h2 id="khung">§3 · Một khung tin trên dây</h2>
<p>Với opc.tcp, mọi thứ đi qua các khung có đầu 8 byte. Tin lớn được cắt thành nhiều <i>chunk</i>.</p>
<div class="table-wrap"><table>
<thead><tr><th>Phần</th><th>Kích thước</th><th>Nội dung</th></tr></thead>
<tbody>
<tr><td>MessageType</td><td>3 byte</td><td><code>HEL</code> <code>ACK</code> <code>ERR</code> <code>OPN</code> <code>MSG</code> <code>CLO</code></td></tr>
<tr><td>ChunkType</td><td>1 byte</td><td><code>F</code> chunk cuối, <code>C</code> còn nữa, <code>A</code> hủy</td></tr>
<tr><td>MessageSize</td><td>4 byte</td><td>Độ dài cả khung</td></tr>
<tr><td>SecureChannelId</td><td>4 byte</td><td>Kênh nào (trừ HEL / ACK / ERR)</td></tr>
<tr><td>Security header</td><td>thay đổi</td><td>OPN: policy, chứng chỉ; MSG: token id của khóa đang dùng</td></tr>
<tr><td>Sequence header</td><td>8 byte</td><td>Số thứ tự (chống phát lại), RequestId (ghép câu hỏi với câu trả lời)</td></tr>
<tr><td>Body</td><td>thay đổi</td><td>Request / Response đã mã hóa UA Binary; đã ký và mã hóa nếu mode yêu cầu</td></tr>
</tbody></table></div>
<p>HEL / ACK thỏa thuận kích thước bộ đệm, kích thước tin tối đa và số chunk tối đa. Đây là lý do tin quá lớn bị server trả <code>BadEncodingLimitsExceeded</code>.</p>

<h2 id="mat-ket-noi">§4 · Khi mất kết nối</h2>
<pre><code>loop:
    nếu không nhận được gì sau keep-alive timeout:      // keep-alive của subscription, hoặc Read ServerStatus định kỳ
        đóng TCP
        thử lại mỗi vài giây:
            mở TCP + OpenSecureChannel mới
            ActivateSession(session cũ)                 // gắn session cũ vào kênh mới
            nếu được: Republish các NotificationMessage bị lỡ  → không mất dữ liệu
            nếu session đã hết hạn: CreateSession mới,
                TransferSubscriptions hoặc tạo lại subscription, đọc lại toàn bộ trạng thái</code></pre>
<p>EAP thật phải làm đủ vòng này; EAP mất kết nối mà không ai biết là lỗi hay gặp nhất ở line.
Demo làm bản gọn của vòng này trong <code>UaLink</code>: keep-alive mỗi 1 s; mất thì thử lại mỗi 3 s bằng <b>session mới</b> và subscribe lại
(không kích hoạt lại session cũ, không Republish). Vì vậy kết quả làm trong lúc mất kết nối chỉ còn đọc được bo mới nhất, EAP ghi log "missed N result(s)".
Thử bằng cách bỏ chọn ô Online của một máy ở tab CONNECTIONS; xem <a href="../kien_truc/09_gioi_han.html">Limits &amp; Open Work</a>.</p>
'''
    write("opc_ua/03_ket_noi.html", body=body)


def dich_vu():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Mỗi dịch vụ là một cặp request / response. Một request mang được nhiều mục.</em></p>
<pre><code>Request  = RequestHeader  { authenticationToken (session nào), requestHandle, timeoutHint }
           + danh sách mục cần làm
Response = ResponseHeader { serviceResult (cả lời gọi có ổn không) }
           + mỗi mục một kết quả, mỗi kết quả một StatusCode riêng</code></pre>
<p>Hai tầng kết quả: <code>serviceResult</code> Bad nghĩa là cả lời gọi hỏng (session hết hạn...);
serviceResult Good nhưng một mục Bad nghĩa là chỉ mục đó hỏng. Client phải kiểm tra cả hai.</p>

<h2 id="nhom">§1 · Các nhóm dịch vụ</h2>
<div class="table-wrap"><table>
<thead><tr><th>Nhóm (service set)</th><th>Dịch vụ</th><th>Demo dùng</th></tr></thead>
<tbody>
<tr><td>Discovery</td><td>FindServers, GetEndpoints</td><td>GetEndpoints</td></tr>
<tr><td>SecureChannel</td><td>OpenSecureChannel, CloseSecureChannel</td><td>có</td></tr>
<tr><td>Session</td><td>CreateSession, ActivateSession, CloseSession, Cancel</td><td>có</td></tr>
<tr><td>View</td><td>Browse, BrowseNext, TranslateBrowsePathsToNodeIds, RegisterNodes</td><td>Browse</td></tr>
<tr><td>Attribute</td><td>Read, Write, HistoryRead, HistoryUpdate</td><td>Read, Write</td></tr>
<tr><td>Method</td><td>Call</td><td>có</td></tr>
<tr><td>Subscription</td><td>CreateSubscription, Publish, Republish, DeleteSubscriptions...</td><td>có</td></tr>
<tr><td>MonitoredItem</td><td>CreateMonitoredItems, ModifyMonitoredItems, SetTriggering...</td><td>Create</td></tr>
<tr><td>NodeManagement</td><td>AddNodes, DeleteNodes, AddReferences</td><td>không</td></tr>
<tr><td>Query</td><td>QueryFirst, QueryNext</td><td>không (ít server hỗ trợ)</td></tr>
</tbody></table></div>

<h2 id="browse">§2 · Browse</h2>
<p><b>Để làm gì:</b> hỏi "node này nối tới những node nào". Không cần biết trước tên node.</p>
<pre><code>Browse(
    nodeId          = i=85                      // Objects
    direction       = Forward
    referenceType   = HierarchicalReferences, gồm cả kiểu con
    nodeClassMask   = Object | Variable | Method)
→ [ { nodeId: ns=2;s=Reflow, browseName: 2:Reflow, displayName: "Reflow", nodeClass: Object, typeDefinition: BaseObjectType },
    { nodeId: i=2253,       browseName: 0:Server, ... } ]
  + continuationPoint nếu còn nữa  → BrowseNext(continuationPoint)</code></pre>
<p>Biết đường dẫn mà không biết NodeId thì dùng <b>TranslateBrowsePathsToNodeIds</b>:
<code>Objects / 2:AOI / 2:Seq → ns=2;s=AOI.Seq</code> (trên gateway: <code>Objects / 3:Line1 / 3:AOI / 3:Seq</code>). Đây là cách đúng khi NodeId của máy là số và có thể đổi theo phiên bản firmware.</p>

<h2 id="read">§3 · Read</h2>
<p><b>Để làm gì:</b> đọc attribute của nhiều node trong <b>một</b> lời gọi.</p>
<pre><code>Read(maxAge = 0, timestamps = Source,
     [ (AOI.SerialNumber, Value),
       (AOI.Result,       Value),
       (AOI.DefectCode,   Value) ])
→ [ { value: "PCB2611230009", status: Good, sourceTimestamp: 14:13:31.880 },
    { value: "FAIL",          status: Good, sourceTimestamp: 14:13:31.880 },
    { value: "BRIDGE",        status: Good, sourceTimestamp: 14:13:31.880 } ]</code></pre>
<ul>
<li>Mỗi kết quả là một <b>DataValue</b>: giá trị, StatusCode, <b>SourceTimestamp</b> (lúc thiết bị có giá trị) và ServerTimestamp (lúc server gửi đi).</li>
<li><code>maxAge = 0</code> nghĩa là lấy giá trị mới nhất, không dùng bản cache cũ.</li>
<li>Đọc ba giá trị trong một request thì ba giá trị cùng một thời điểm. Đọc ba lần riêng thì giữa hai lần có thể đã sang bo khác.</li>
</ul>

<h2 id="write">§4 · Write</h2>
<pre><code>Write([ (Printer.TaktTime, Value, DataValue(Double 3.0)) ])
→ [ Good ]</code></pre>
<p>Server kiểm tra theo thứ tự: node có không → user có quyền không → node cho ghi không → đúng kiểu không → giá trị hợp lệ không.</p>
<div class="table-wrap"><table>
<thead><tr><th>Ghi</th><th>Kết quả</th><th>Vì sao</th></tr></thead>
<tbody>
<tr><td>TaktTime = 3.0, đăng nhập operator</td><td class="mono">Good</td><td>trong khoảng 1.0 - 5.0 s</td></tr>
<tr><td>TaktTime = 3.0, anonymous</td><td class="mono">BadUserAccessDenied</td><td>chỉ operator được ghi</td></tr>
<tr><td>TaktTime = 0.2</td><td class="mono">BadOutOfRange</td><td>server từ chối giá trị ngoài khoảng</td></tr>
<tr><td>TaktTime = "abc"</td><td class="mono">BadTypeMismatch</td><td>node là Double</td></tr>
<tr><td>Status = "RUNNING"</td><td class="mono">BadNotWritable</td><td>AccessLevel chỉ có Read</td></tr>
</tbody></table></div>

<h2 id="call">§5 · Call</h2>
<p><b>Để làm gì:</b> ra lệnh cho máy và nhận kết quả. Gọi theo cặp (object, method). Tham số có tên, có kiểu; server mô tả chúng trong hai property
<code>InputArguments</code> và <code>OutputArguments</code>, nên client đọc được trước khi gọi.</p>
<pre><code>// đọc chữ ký của method
Read(Printer.LoadRecipe / InputArguments)   → [ Argument { name: "Name",     dataType: String } ]
Read(Printer.LoadRecipe / OutputArguments)  → [ Argument { name: "Loaded",   dataType: Boolean },
                                                 Argument { name: "Previous", dataType: String } ]
// gọi
Call(objectId = Printer, methodId = Printer.LoadRecipe, inputArguments = [ "MODEL_B" ])
→ { status: Good, outputArguments: [ true, "MODEL_A" ] }</code></pre>
<div class="table-wrap"><table>
<thead><tr><th>Method</th><th>Vào</th><th>Ra</th><th>Server làm</th><th>Từ chối khi</th></tr></thead>
<tbody>
<tr><td class="mono">Start()</td><td>-</td><td>-</td><td>máy chạy, Status = RUNNING</td><td>máy đang alarm: <code>BadInvalidState</code></td></tr>
<tr><td class="mono">Stop()</td><td>-</td><td>-</td><td>máy dừng, giữ bo đang có</td><td>-</td></tr>
<tr><td class="mono">ResetAlarm()</td><td>-</td><td>-</td><td>xóa alarm</td><td>-</td></tr>
<tr><td class="mono">LoadRecipe</td><td>Name: String</td><td>Loaded: Boolean, Previous: String</td><td>đổi recipe của máy; ở Printer đổi cả TaktTime</td><td>tên không có: <code>Loaded = false</code></td></tr>
</tbody></table></div>
<p>Method nằm trên từng máy; "Start Line" của EAP là 8 lời gọi <code>Start()</code>, mỗi máy một. Trên gateway, method của <code>Line1.Reflow</code> được chuyển tiếp tới máy Reflow; máy mất liên lạc thì gateway trả <code>BadNotConnected</code>.
Mọi method đều cần đăng nhập operator; anonymous nhận <code>BadUserAccessDenied</code>.
So với cách ghi một bit lệnh xuống PLC: method trả lời ngay là lệnh có được nhận không và vì sao không, không phải đọc lại bit trạng thái để đoán.</p>

<h2 id="status">§6 · StatusCode</h2>
<p>StatusCode là số 32 bit. <b>Hai bit cao nhất</b> cho biết mức: <code>00</code> Good, <code>01</code> Uncertain, <code>10</code> Bad.
Vì vậy mã Bad luôn bắt đầu bằng <code>0x8</code>, mã Uncertain bằng <code>0x4</code>.</p>
<div class="table-wrap"><table>
<thead><tr><th>Mã</th><th>Giá trị</th><th>Gặp khi</th></tr></thead>
<tbody>
<tr><td class="mono">Good</td><td class="mono">0x00000000</td><td>Thành công</td></tr>
<tr><td class="mono">UncertainLastUsableValue</td><td class="mono">0x40900000</td><td>Server mất liên lạc với thiết bị, trả giá trị cuối cùng còn dùng được</td></tr>
<tr><td class="mono">BadTimeout</td><td class="mono">0x800A0000</td><td>Quá thời gian chờ</td></tr>
<tr><td class="mono">BadCertificateUntrusted</td><td class="mono">0x801A0000</td><td>Bên kia chưa tin chứng chỉ của mình</td></tr>
<tr><td class="mono">BadUserAccessDenied</td><td class="mono">0x801F0000</td><td>User không có quyền</td></tr>
<tr><td class="mono">BadIdentityTokenRejected</td><td class="mono">0x80210000</td><td>Sai tên hoặc mật khẩu</td></tr>
<tr><td class="mono">BadSessionIdInvalid</td><td class="mono">0x80250000</td><td>Session đã hết hạn hoặc đã đóng</td></tr>
<tr><td class="mono">BadNoCommunication</td><td class="mono">0x80310000</td><td>Server không nói chuyện được với thiết bị phía sau</td></tr>
<tr><td class="mono">BadNodeIdUnknown</td><td class="mono">0x80340000</td><td>Sai NodeId hoặc sai namespace index</td></tr>
<tr><td class="mono">BadNotWritable</td><td class="mono">0x803B0000</td><td>Node chỉ đọc</td></tr>
<tr><td class="mono">BadOutOfRange</td><td class="mono">0x803C0000</td><td>Giá trị ngoài khoảng cho phép</td></tr>
<tr><td class="mono">BadTypeMismatch</td><td class="mono">0x80740000</td><td>Sai kiểu dữ liệu</td></tr>
<tr><td class="mono">BadArgumentsMissing</td><td class="mono">0x80760000</td><td>Gọi method thiếu tham số</td></tr>
<tr><td class="mono">BadInvalidState</td><td class="mono">0x80AF0000</td><td>Đối tượng đang ở trạng thái không cho làm việc này</td></tr>
</tbody></table></div>
<div class="callout note"><p class="label">Đọc log</p>
<p>Gặp mã lạ trong log của EAP, nhìn chữ số đầu: <code>8</code> là lỗi thật, <code>4</code> là dữ liệu đáng ngờ (thường do mất liên lạc với thiết bị), <code>0</code> là ổn.</p></div>
'''
    write("opc_ua/04_dich_vu.html", body=body)


def subscription():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Không hỏi liên tục: đăng ký một lần, server báo khi có thay đổi.</em></p>
<p>Polling 8 trạm × 4 biến mỗi 100 ms là 320 lần đọc mỗi giây, hầu hết trả về giá trị cũ. Với subscription, client nói một lần
"theo dõi các node này", rồi chỉ nhận dữ liệu khi có thay đổi.</p>

<h2 id="hai-tang">§1 · Subscription và MonitoredItem</h2>
<p>Hai tầng: một <b>Subscription</b> là cái hộp gửi thư, chứa nhiều <b>MonitoredItem</b>, mỗi item theo dõi một (node, attribute).</p>
<div class="table-wrap"><table>
<thead><tr><th>Thông số</th><th>Thuộc</th><th>Nghĩa</th><th>Demo</th></tr></thead>
<tbody>
<tr><td class="mono">PublishingInterval</td><td>Subscription</td><td>Bao lâu server gom thay đổi gửi một lần</td><td>200 ms</td></tr>
<tr><td class="mono">MaxKeepAliveCount</td><td>Subscription</td><td>Sau bao nhiêu chu kỳ không có gì thì gửi keep-alive</td><td>mặc định</td></tr>
<tr><td class="mono">LifetimeCount</td><td>Subscription</td><td>Sau bao nhiêu chu kỳ không thấy Publish thì server xóa subscription</td><td>mặc định</td></tr>
<tr><td class="mono">SamplingInterval</td><td>Item</td><td>Bao lâu server lấy mẫu giá trị một lần</td><td>100 ms</td></tr>
<tr><td class="mono">QueueSize</td><td>Item</td><td>Giữ bao nhiêu giá trị nếu đổi nhanh hơn chu kỳ gửi</td><td>10</td></tr>
<tr><td class="mono">DiscardOldest</td><td>Item</td><td>Hàng đợi đầy thì bỏ cái cũ nhất hay mới nhất</td><td>bỏ cũ nhất</td></tr>
<tr><td class="mono">Filter</td><td>Item</td><td>Khi nào coi là "thay đổi" (§4); với event: chọn trường nào</td><td>mặc định</td></tr>
<tr><td class="mono">MonitoringMode</td><td>Item</td><td>Disabled / Sampling (lấy mẫu, chưa gửi) / Reporting</td><td>Reporting</td></tr>
</tbody></table></div>
<p>Server có thể không làm được đúng con số client xin; nó trả về giá trị <b>revised</b> (đã điều chỉnh), và client phải dùng giá trị đó.</p>

<h2 id="publish">§2 · "Server đẩy" thật ra là gì</h2>
''' + publish_svg() + '''
<p>Server không bao giờ tự mở kết nối về client. Client gửi trước vài request <b>Publish</b>; server giữ chúng lại.
Có dữ liệu thì server trả lời một Publish đang giữ; không có gì lâu quá thì trả lời bằng keep-alive. Mỗi lần nhận, client gửi một Publish mới để bù.
Nhờ vậy subscription chạy được qua firewall và NAT, vì chỉ có một kết nối do client mở.</p>
<pre><code>gửi sẵn 2-3 Publish
loop:
    msg = chờ trả lời Publish
    nếu msg.sequenceNumber nhảy cóc: Republish(số bị thiếu)     // server còn giữ để gửi lại
    xử lý msg.notifications
    gửi Publish(ack = msg.sequenceNumber)                        // báo nhận để server xóa bản giữ lại</code></pre>

<h2 id="dong-thoi-gian">§3 · Sampling và publishing</h2>
<pre><code>thời gian   0    100   200   300   400   500   600 ms
lấy mẫu     •     •     •     •     •     •     •          SamplingInterval = 100 ms
giá trị     41    41    42    42    43    43    43
hàng đợi          -     [42]  [42]  [43]  [43]             QueueSize = 10
gửi                     ▲ #1: 42    ▲ #2: 43    ▲ keep-alive (nếu lâu không đổi)
                                                           PublishingInterval = 200 ms</code></pre>
<p>Giá trị đổi hai lần giữa hai lần gửi thì cả hai nằm trong hàng đợi và cùng đi trong một lần gửi.
Với <code>QueueSize = 1</code>, client chỉ thấy giá trị cuối và mất giá trị giữa. Đó là lý do demo đặt QueueSize 10 cho <code>Seq</code>: không được bỏ sót bo nào.</p>

<h2 id="filter">§4 · DataChangeFilter: khi nào là "thay đổi"</h2>
<div class="table-wrap"><table>
<thead><tr><th>Trường</th><th>Giá trị</th><th>Nghĩa</th></tr></thead>
<tbody>
<tr><td class="mono">trigger</td><td>Status</td><td>Chỉ báo khi StatusCode đổi (ví dụ Good → Bad)</td></tr>
<tr><td></td><td>StatusValue</td><td>Báo khi status hoặc giá trị đổi (mặc định)</td></tr>
<tr><td></td><td>StatusValueTimestamp</td><td>Báo cả khi chỉ timestamp đổi (ghi lại cùng giá trị)</td></tr>
<tr><td class="mono">deadband</td><td>None</td><td>Mọi thay đổi</td></tr>
<tr><td></td><td>Absolute</td><td>Chỉ báo khi lệch hơn một khoảng, ví dụ 0.5 °C</td></tr>
<tr><td></td><td>Percent</td><td>Chỉ báo khi lệch hơn x % của dải đo (EURange)</td></tr>
</tbody></table></div>
<pre><code>MonitoredItem(Reflow.PeakTemp, Value,
              sampling = 500 ms,
              filter = DataChangeFilter(trigger = StatusValue, deadband = Absolute 0.5))
// nhiệt độ dao động 245.1, 245.3, 245.2 ... không gửi; nhảy lên 246.0 mới gửi</code></pre>

<h2 id="trigger-read">§5 · Mẫu trigger-rồi-đọc trong demo</h2>
<p>Demo không subscribe từng giá trị kết quả của máy. Mỗi máy chỉ có <b>một</b> item cho kết quả là <code>Seq</code>:</p>
<pre><code>// phía server, khi trạm làm xong một bo
khóa:
    SerialNumber = bo.serial
    Result       = bo.result
    &lt;số đo&gt;      = bo.value
    Seq          = Seq + 1          // ghi CUỐI CÙNG

// phía EAP
khi Seq của máy X đổi:
    nếu là giá trị đầu sau khi (nối lại): chỉ ghi làm mốc
    nếu nhảy hơn 1: log "missed N result(s)"       // bo làm lúc mất kết nối
    (serial, result, value) = Read(X.SerialNumber, X.Result, X.&lt;số đo&gt;)   // một request
    gửi tin nhắn cho MES

// gateway giữ đúng bắt tay này: thấy Seq của máy đổi thì đọc 3 giá trị từ máy,
// ghi vào cây của nó, rồi mới tăng Seq của mình</code></pre>
<p>Nếu subscribe riêng Serial, Result và số đo, ba thông báo có thể tới ở hai lần gửi khác nhau, và EAP ghép nhầm serial của bo này với kết quả của bo kia.
<code>Seq</code> là cờ "dữ liệu đã đủ, đọc đi". PLC hay máy thật cũng hay có cặp tín hiệu kiểu này (data ready / handshake).</p>
<div class="table-wrap"><table>
<thead><tr><th>Item của MES</th><th>Số lượng</th><th>Dùng để</th></tr></thead>
<tbody>
<tr><td class="mono">&lt;Máy&gt;.Seq</td><td>1 mỗi máy</td><td>Trigger đọc kết quả</td></tr>
<tr><td class="mono">&lt;Máy&gt;.Status, Recipe</td><td>2 mỗi máy</td><td>Trạng thái từng máy; EAP tự tính trạng thái line</td></tr>
<tr><td class="mono">&lt;Máy&gt;.Alarm.Active, Alarm.Message</td><td>2 mỗi máy</td><td>Hiện alarm, tự reset máy đó</td></tr>
<tr><td class="mono">Printer.TaktTime · FCT.Counter.OK, NG</td><td>3</td><td>Takt, bộ đếm</td></tr>
<tr><td class="mono">Line1.&lt;Máy&gt;.Online</td><td>1 mỗi máy (Gateway)</td><td>Gateway còn nối được máy không</td></tr>
<tr><td>Server object, EventNotifier</td><td>1 mỗi link</td><td>Nhận event (<a href="07_su_kien.html">Events &amp; Alarms</a>)</td></tr>
</tbody></table></div>
'''
    write("opc_ua/05_subscription.html", body=body)


def bao_mat():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Ba câu hỏi khác nhau: ứng dụng này là ai, tin nhắn có bị đọc hay sửa không, người dùng là ai và được làm gì.</em></p>
<div class="table-wrap"><table>
<thead><tr><th>Tầng</th><th>Trả lời câu</th><th>Bằng</th></tr></thead>
<tbody>
<tr><td><b>Ứng dụng</b></td><td>Client này, server này là ai?</td><td>Chứng chỉ ứng dụng X.509, trust list</td></tr>
<tr><td><b>Tin nhắn</b></td><td>Có ai đọc trộm, sửa, phát lại không?</td><td>SecureChannel: ký và mã hóa</td></tr>
<tr><td><b>Người dùng</b></td><td>Ai đang thao tác, được làm gì?</td><td>User token khi ActivateSession; quyền theo từng node</td></tr>
</tbody></table></div>

<h2 id="chung-chi">§1 · Chứng chỉ ứng dụng</h2>
<p>Mỗi ứng dụng OPC UA (cả client lẫn server) có một <b>chứng chỉ X.509</b> và private key. Trong chứng chỉ có <b>ApplicationUri</b>,
phải khớp với URI ứng dụng tự khai khi kết nối.</p>
<pre><code>pki/
  own/       chứng chỉ + private key của chính mình
  trusted/   chứng chỉ của bên kia mà mình tin
  issuers/   chứng chỉ CA, khi dùng CA cấp chứng chỉ
  rejected/  chứng chỉ lạ đã bị từ chối; chép sang trusted/ để tin</code></pre>
<pre><code>khi bên kia gửi chứng chỉ:
    hết hạn, sai chữ ký, ApplicationUri không khớp      → BadSecurityChecksFailed
    không có trong trusted/ và không do CA tin cấp       → BadCertificateUntrusted, chép vào rejected/
    còn lại                                              → tiếp tục</code></pre>
<p>Lần đầu nối một client mới vào server thật, thường sẽ thấy <code>BadCertificateUntrusted</code>. Đó không phải lỗi:
quản trị viên phải chuyển chứng chỉ từ <code>rejected/</code> sang <code>trusted/</code> ở cả hai phía.
Nhà máy lớn dùng một CA chung, hoặc Global Discovery Server (Part 12) để phát chứng chỉ tự động.</p>

<h2 id="mode">§2 · Security mode</h2>
<div class="table-wrap"><table>
<thead><tr><th>Mode</th><th>Ký (không sửa được)</th><th>Mã hóa (không đọc được)</th><th>Dùng khi</th></tr></thead>
<tbody>
<tr><td class="mono">None</td><td>không</td><td>không</td><td>Thử nghiệm, mạng tách biệt hoàn toàn</td></tr>
<tr><td class="mono">Sign</td><td>có</td><td>không</td><td>Dữ liệu không bí mật nhưng không được giả mạo</td></tr>
<tr><td class="mono">SignAndEncrypt</td><td>có</td><td>có</td><td>Mặc định nên dùng</td></tr>
</tbody></table></div>

<h2 id="policy">§3 · Security policy</h2>
<p>Policy là bộ thuật toán. Khi mở kênh, hai bên dùng <b>RSA</b> (bất đối xứng, chậm) để trao nonce; từ hai nonce mỗi bên tự tính ra
<b>khóa đối xứng</b> (AES, HMAC-SHA256) dùng cho mọi tin nhắn sau đó, nhanh hơn nhiều. Khóa được đổi định kỳ khi kênh gia hạn token.</p>
<div class="table-wrap"><table>
<thead><tr><th>Policy</th><th>Trạng thái</th></tr></thead>
<tbody>
<tr><td class="mono">None</td><td>Không bảo mật</td></tr>
<tr><td class="mono">Basic128Rsa15</td><td>Đã bỏ (SHA-1, RSA PKCS#1 v1.5)</td></tr>
<tr><td class="mono">Basic256</td><td>Đã bỏ (SHA-1)</td></tr>
<tr><td class="mono">Basic256Sha256</td><td>Dùng được, phổ biến nhất; demo dùng cái này</td></tr>
<tr><td class="mono">Aes128_Sha256_RsaOaep</td><td>Mới hơn, khuyến nghị</td></tr>
<tr><td class="mono">Aes256_Sha256_RsaPss</td><td>Mới hơn, khuyến nghị</td></tr>
</tbody></table></div>

<h2 id="user">§4 · User token</h2>
<div class="table-wrap"><table>
<thead><tr><th>Token</th><th>Mang gì</th><th>Ghi chú</th></tr></thead>
<tbody>
<tr><td class="mono">Anonymous</td><td>Không gì</td><td>Server tự quyết anonymous được làm gì</td></tr>
<tr><td class="mono">UserName</td><td>Tên + mật khẩu</td><td>Mật khẩu mã hóa bằng khóa công khai của server kèm server nonce, kể cả khi kênh là None</td></tr>
<tr><td class="mono">X509</td><td>Chứng chỉ của người dùng</td><td>Client ký bằng private key của user</td></tr>
<tr><td class="mono">IssuedToken</td><td>Token từ hệ thống khác</td><td>Kerberos, JWT từ hệ thống đăng nhập của công ty</td></tr>
</tbody></table></div>
<p>Sau khi biết user là ai, server quyết định quyền: <code>UserAccessLevel</code> của biến, <code>UserExecutable</code> của method,
và các kiểm tra riêng trong logic của server. Part 18 chuẩn hóa việc này thành <b>role</b> (Operator, Engineer, SecurityAdmin...).</p>

<h2 id="demo">§5 · Bảo mật trong demo</h2>
<pre><code>khi ActivateSession(token):
    Anonymous                                   → user = anonymous
    UserName("operator", đúng mật khẩu demo)    → user = operator
    còn lại                                     → BadUserAccessDenied, session không được kích hoạt

khi Write(TaktTime) hoặc Call(bất kỳ method):
    nếu user != operator → BadUserAccessDenied</code></pre>
<div class="table-wrap"><table>
<thead><tr><th>Ai</th><th>Browse, Read, Subscribe, Event</th><th>Write TaktTime</th><th>Call method</th></tr></thead>
<tbody>
<tr><td>Anonymous</td><td>được</td><td class="mono">BadUserAccessDenied</td><td class="mono">BadUserAccessDenied</td></tr>
<tr><td>operator</td><td>được</td><td>được (có kiểm tra khoảng)</td><td>được</td></tr>
<tr><td>Sai mật khẩu</td><td colspan="3">không vào được</td></tr>
</tbody></table></div>
<p>EAP, gateway và tab con OPC UA BROWSER mặc định nối endpoint <b>SignAndEncrypt · Basic256Sha256</b> với user <b>operator</b>.
Ở chế độ Gateway, gateway đăng nhập vào 8 máy bằng user của nó; EAP chỉ đăng nhập vào gateway, và gateway kiểm tra quyền trước khi chuyển tiếp lệnh.
Tab con OPC UA BROWSER cho bỏ chọn Sign &amp; Encrypt và để trống User để thử endpoint None và anonymous.</p>
<div class="callout warn"><p class="label">Chỉ là demo</p>
<p>Hai bên <b>tự tin mọi chứng chỉ</b> (auto-accept) và mật khẩu viết cứng trong mã. Hệ thống thật: quản lý trust list bằng tay hoặc qua CA / GDS,
lấy user từ hệ thống đăng nhập của công ty, tắt endpoint None, chỉ mở các cổng OPC UA cần thiết (4840 - 4848) giữa mạng máy và mạng MES, và ghi audit ai đã ghi hay gọi gì.</p></div>
'''
    write("opc_ua/06_bao_mat.html", body=body)


def su_kien():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Data change trả lời "giá trị bây giờ là gì". Event trả lời "vừa có chuyện gì xảy ra".</em></p>
<div class="table-wrap"><table>
<thead><tr><th></th><th>Data change</th><th>Event</th></tr></thead>
<tbody>
<tr><td>Gắn với</td><td>Một Variable</td><td>Một Object có EventNotifier (thường là Server object)</td></tr>
<tr><td>Có giá trị hiện tại</td><td>Có, đọc lại bằng Read được</td><td>Không: lỡ là mất, trừ khi server lưu lịch sử</td></tr>
<tr><td>Mang gì</td><td>Giá trị + status + timestamp</td><td>Nhiều trường: thời điểm, nguồn, mức độ, thông điệp...</td></tr>
<tr><td>Ví dụ</td><td>TaktTime = 2.0</td><td>"Line started by operator"</td></tr>
</tbody></table></div>
''' + event_chain_svg() + '''
<h2 id="truong">§1 · Các trường của một event</h2>
<div class="table-wrap"><table>
<thead><tr><th>Trường (BaseEventType)</th><th>Nghĩa</th></tr></thead>
<tbody>
<tr><td class="mono">EventId</td><td>Mã duy nhất của lần xảy ra này</td></tr>
<tr><td class="mono">EventType</td><td>Loại event (NodeId của một ObjectType)</td></tr>
<tr><td class="mono">SourceNode, SourceName</td><td>Node nào phát</td></tr>
<tr><td class="mono">Time</td><td>Lúc chuyện xảy ra</td></tr>
<tr><td class="mono">ReceiveTime</td><td>Lúc server nhận được</td></tr>
<tr><td class="mono">Message</td><td>Câu mô tả cho người đọc</td></tr>
<tr><td class="mono">Severity</td><td>Mức độ, 1 - 1000</td></tr>
</tbody></table></div>

<h2 id="dang-ky">§2 · Đăng ký nhận event</h2>
<p>Event đi bằng đúng cơ chế subscription. Khác ở chỗ item theo dõi attribute <b>EventNotifier</b> của một object, và filter là <b>EventFilter</b>:</p>
<pre><code>MonitoredItem(
    nodeId      = i=2253                         // Server object: nhận mọi event của server
    attributeId = EventNotifier
    queueSize   = 100                            // event không được gộp, cần hàng đợi lớn
    filter      = EventFilter(
        select = [ BaseEventType / Time,
                   BaseEventType / Severity,
                   BaseEventType / Message,
                   BaseEventType / SourceName ],
        where  = Severity >= 400 ))              // tùy chọn: chỉ lấy event từ mức Medium

→ mỗi event tới là một mảng giá trị, đúng thứ tự select:
  [ 14:13:31.880, 900, "Reflow: peak temperature high 252.1 degC (PCB2611230009)", "Reflow" ]</code></pre>
<p>Client tự chọn trường cần, nên một server có thể phát event có rất nhiều trường mà không làm nặng client.</p>

<h2 id="demo">§3 · Event trong demo</h2>
<div class="table-wrap"><table>
<thead><tr><th>Khi</th><th>Message</th><th>Severity</th></tr></thead>
<tbody>
<tr><td>Nhiệt reflow vượt ngưỡng</td><td>Reflow: peak temperature high ...</td><td>900 (High)</td></tr>
<tr><td>Start / Stop / ResetAlarm trên một máy</td><td>AOI: started by operator ...</td><td>500 (Medium)</td></tr>
<tr><td>LoadRecipe</td><td>Printer: recipe MODEL_A -&gt; MODEL_B by operator</td><td>500 (Medium)</td></tr>
<tr><td>Ghi TaktTime</td><td>Printer: TaktTime set to 3.0 s by operator</td><td>100 (Low)</td></tr>
<tr><td>Nạp bo làm các máy đang dừng chạy</td><td>SPI: started at the line head (PCB loaded)</td><td>100 (Low)</td></tr>
<tr><td>Gateway mất / nối lại một máy</td><td>Gateway: AOI unreachable · Gateway: AOI back online</td><td>700 · 300</td></tr>
</tbody></table></div>
<p>Mỗi máy phát event của nó qua Server object của server máy; gateway chuyển tiếp chúng (và thêm event của riêng nó). EAP đổi severity thành nhãn: từ 700 là HIGH, từ 400 là MEDIUM, còn lại LOW.
Event có tên người thao tác, nên log này cũng là nhật ký "ai đã làm gì với line".</p>

<h2 id="alarm">§4 · Alarms &amp; Conditions (Part 9)</h2>
<p>Event thường chỉ là một thông báo. <b>Alarm</b> thật cần có trạng thái: đang xảy ra hay đã hết, đã có người xác nhận chưa.
Part 9 định nghĩa các kiểu <b>Condition</b> giữ trạng thái đó:</p>
<div class="table-wrap"><table>
<thead><tr><th>Trạng thái</th><th>Nghĩa</th></tr></thead>
<tbody>
<tr><td class="mono">EnabledState</td><td>Alarm có đang bật để theo dõi không</td></tr>
<tr><td class="mono">ActiveState</td><td>Điều kiện lỗi còn đang xảy ra không</td></tr>
<tr><td class="mono">AckedState</td><td>Đã có người bấm Acknowledge (thấy rồi) chưa</td></tr>
<tr><td class="mono">ConfirmedState</td><td>Đã xác nhận xử lý xong chưa (tùy chọn)</td></tr>
</tbody></table></div>
<pre><code>Active, chưa Ack     → nhiệt vượt ngưỡng, chưa ai thấy           (HMI nhấp nháy)
Active, đã Ack       → operator đã thấy, đang xử lý                (Call Acknowledge(eventId, comment))
Inactive, chưa Ack   → hết lỗi nhưng chưa ai thấy                 vẫn phải hiện
Inactive, đã Ack     → xong, alarm biến khỏi danh sách

sau khi nối lại: Call ConditionRefresh(subscriptionId)  → server gửi lại mọi alarm còn sống</code></pre>
<p>Demo <b>không</b> dùng Condition: alarm là hai biến <code>Alarm.Active</code>, <code>Alarm.Message</code> cộng với một event, và reset bằng method <code>ResetAlarm()</code>.
Đủ để thấy luồng, nhưng không có Acknowledge, và client nối sau sẽ không nhận lại event đã qua. Xem <a href="../kien_truc/09_gioi_han.html">Limits &amp; Open Work</a>.</p>
'''
    write("opc_ua/07_su_kien.html", body=body)


def thuc_hanh():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Một client OPC UA đa năng, để tự tay thử mọi dịch vụ đã đọc.</em></p>
<p>Tab con <b>CONNECTIONS › OPC UA BROWSER</b> trong <code>SmtLine.App</code> không biết gì về line SMT: nó Browse cây node rồi cho Read, Write, Call, Monitor bất kỳ node nào.
Cách làm giống các công cụ như UaExpert, nên dùng quen tab này thì cũng dùng được các công cụ đó với máy thật.</p>
<figure class="diagram"><img src="../assets/img/browser_tab.png" alt="OPC UA BROWSER tab" style="max-width:100%"><figcaption>Trái: cây node. Giữa: attribute và các nút Read / Monitor / Write / Call. Phải: item đang theo dõi, event, log.</figcaption></figure>

<h2 id="vung">§1 · Các vùng</h2>
<div class="table-wrap"><table>
<thead><tr><th>Vùng</th><th>Làm gì</th><th>Dịch vụ OPC UA</th></tr></thead>
<tbody>
<tr><td>Thanh kết nối</td><td>Endpoint, ô Sign &amp; Encrypt, User, Password, Connect</td><td>GetEndpoints, OpenSecureChannel, CreateSession, ActivateSession</td></tr>
<tr><td>ADDRESS SPACE · BROWSE</td><td>Mở một node thì mới hỏi con của nó</td><td>Browse</td></tr>
<tr><td>NODE</td><td>Bảng attribute của node đang chọn; ô Value + Write; ô Arguments + Call (các tham số cách nhau bởi dấu phẩy)</td><td>Read, Write, Call</td></tr>
<tr><td>MONITORED ITEMS</td><td>Các node đang theo dõi, giá trị, status, giờ</td><td>CreateSubscription, CreateMonitoredItems, Publish</td></tr>
<tr><td>EVENTS · SERVER OBJECT</td><td>Event của server, có nhãn mức độ</td><td>MonitoredItem trên EventNotifier</td></tr>
<tr><td>CLIENT LOG</td><td>Từng lời gọi và StatusCode trả về</td><td>-</td></tr>
</tbody></table></div>

<h2 id="bai-tap">§2 · Bài tập</h2>
<p>Bật <b>Start Server</b> ở tab CONNECTIONS › LINKS trước. Các bài trên gateway (7 - 10) cần chọn <b>Gateway</b> ở khối EAP để gateway chạy. Ô Endpoint có sẵn danh sách gateway và 8 máy. Mỗi bài ghi lại StatusCode nhận được và đối chiếu với trang tương ứng.</p>
<div class="table-wrap"><table>
<thead><tr><th>#</th><th>Làm</th><th>Phải thấy</th><th>Ôn lại</th></tr></thead>
<tbody>
<tr><td>1</td><td>Chọn endpoint <code>:4841/Printer</code>. Bỏ chọn Sign &amp; Encrypt, để trống User, Connect. Mở Objects → Printer, chọn TaktTime, Read.</td><td>SECURITY None, USER anonymous; Value, DataType Double, AccessLevel có Write</td><td><a href="02_address_space.html">Address Space</a></td></tr>
<tr><td>2</td><td>Vẫn anonymous, Write TaktTime = 3.0; Call Printer.Start.</td><td><code>BadUserAccessDenied</code> cả hai</td><td><a href="06_bao_mat.html">Security</a></td></tr>
<tr><td>3</td><td>Disconnect. Chọn Sign &amp; Encrypt, User operator và mật khẩu demo, Connect.</td><td>SECURITY SignAndEncrypt · Basic256Sha256, USER operator</td><td><a href="03_ket_noi.html">Channel &amp; Session</a></td></tr>
<tr><td>4</td><td>Write TaktTime = 0.2, rồi 3.0.</td><td>Lần đầu <code>BadOutOfRange</code>; lần sau Good và một event LOW "Printer: TaktTime set to 3.0 s"</td><td><a href="04_dich_vu.html#write">Services: Write</a></td></tr>
<tr><td>5</td><td>Write Printer.Status = RUNNING.</td><td><code>BadNotWritable</code></td><td><a href="04_dich_vu.html#status">StatusCode</a></td></tr>
<tr><td>6</td><td>Chọn LoadRecipe, xem dòng gợi ý tham số; Call với <code>MODEL_B</code>; rồi với <code>MODEL_X</code>.</td><td>Gợi ý <code>Name : String</code>; ra <code>true, MODEL_A</code>, TaktTime của Printer thành 3.0; tên sai ra <code>false</code></td><td><a href="04_dich_vu.html#call">Services: Call</a></td></tr>
<tr><td>7</td><td>Chọn endpoint gateway <code>:4840/SmtLine</code>, Connect. Monitor Line1.AOI.Seq và Line1.Reflow.PeakTemp; ở tab SMT LINE bấm Load PCB vài lần.</td><td>Hai item nhảy giá trị; Seq tăng đều 1</td><td><a href="05_subscription.html">Subscriptions</a></td></tr>
<tr><td>8</td><td>Vẫn trên gateway, monitor Line1.AOI.Online và Line1.AOI.Status. Ở tab CONNECTIONS › LINKS bỏ chọn ô Online của AOI, đợi vài giây, rồi chọn lại.</td><td>Online thành False, Status mang <code>BadNoCommunication</code>, event HIGH "Gateway: AOI unreachable"; chọn lại thì về Good và "back online"</td><td><a href="04_dich_vu.html#status">StatusCode</a>, <a href="07_su_kien.html">Events</a></td></tr>
<tr><td>9</td><td>Call Line1.Reflow.Stop trên gateway; nhìn tab SMT LINE.</td><td>Chỉ Reflow dừng; bo dồn ở các máy trước; event MEDIUM "Reflow: stopped by operator"</td><td><a href="04_dich_vu.html#call">Services: Call</a></td></tr>
<tr><td>10</td><td>Mở Objects → Server → ServerStatus, Read CurrentTime và State; mở NamespaceArray (trên gateway và trên một máy).</td><td>State Running; máy có <code>urn:tng:smtline</code>, gateway có <code>urn:tng:smtline:gateway</code></td><td><a href="02_address_space.html#nodeid">NodeId và namespace</a></td></tr></tbody></table></div>
<div class="callout note"><p class="label">Thử với công cụ khác</p>
<p>Gateway mở ở <code>opc.tcp://localhost:4840/SmtLine</code>, các máy ở <code>:4841</code> - <code>:4848</code>, nên UaExpert hay bất kỳ client OPC UA nào cũng nối được.
Lần đầu sẽ phải chấp nhận chứng chỉ của server: đúng như §1 của trang <a href="06_bao_mat.html">Security</a>.</p></div>
'''
    write("opc_ua/08_thuc_hanh.html", body=body)


def build():
    tong_quan(); address_space(); ket_noi(); dich_vu(); subscription(); bao_mat(); su_kien(); thuc_hanh()
    section_index("opc_ua/opc_ua.html",
                  "<p>OPC UA nhìn như một giao thức: không bàn mã nguồn, chỉ có khái niệm, trình tự và mã giả. "
                  "Đọc theo thứ tự: giao thức nằm ở đâu, dữ liệu được bày thế nào, kết nối ra sao, hỏi được gì, nhận thay đổi thế nào, "
                  "bảo mật, event. Trang cuối là bài tập trên tab con OPC UA BROWSER của demo.</p>", "opc ua")
