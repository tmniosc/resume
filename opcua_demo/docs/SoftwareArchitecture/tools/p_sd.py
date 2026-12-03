"""UML pages, drawn as inline SVG (the site works offline: no Mermaid, no CDN).
Prose is Vietnamese; text inside the drawings is English."""
from xml.sax.saxutils import escape as esc
from frame import write, section_index

LINE_H = 16


def _defs(p):
    return f'''<defs>
  <marker id="{p}-dia" viewBox="0 0 16 10" refX="15" refY="5" markerWidth="14" markerHeight="9" orient="auto-start-reverse">
    <path d="M1 5 L8 1 L15 5 L8 9 z" fill="currentColor"/></marker>
  <marker id="{p}-tri" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="11" markerHeight="11" orient="auto-start-reverse">
    <path d="M1 1 L11 6 L1 11 z" fill="var(--bg)" stroke="currentColor"/></marker>
  <marker id="{p}-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M0 0 L10 5 L0 10 z" fill="currentColor"/></marker>
  <marker id="{p}-open" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
    <path d="M0 0 L10 5 L0 10" fill="none" stroke="currentColor"/></marker>
</defs>'''


def _fig(p, w, h, aria, inner, caption):
    return (f'<figure class="diagram">\n<svg id="{p}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(aria)}">\n'
            f'{_defs(p)}\n<g font-family="Google Sans, sans-serif" font-size="12">\n{inner}</g>\n</svg>\n'
            f'<figcaption>{caption}</figcaption>\n</figure>\n')


def _halo(x, y, text, anchor="middle", size=11.5, fill="var(--ink)"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="JetBrains Mono, monospace" font-size="{size}" '
            f'fill="{fill}" paint-order="stroke" stroke="var(--bg)" stroke-width="5" stroke-linejoin="round">{esc(text)}</text>\n')


# ---------------------------------------------------------------- class boxes

def class_box(x, y, w, name, members=(), stereo=None):
    h = 26 + (len(members) * LINE_H + 10 if members else 0) + (14 if stereo else 0)
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="var(--surface-2)" stroke="currentColor"/>\n'
    ty = y + 18
    if stereo:
        s += f'<text x="{x + w / 2}" y="{ty - 2}" text-anchor="middle" font-size="10" fill="var(--ink-3)">«{esc(stereo)}»</text>\n'
        ty += 13
    s += f'<text x="{x + w / 2}" y="{ty}" text-anchor="middle" font-weight="600" fill="currentColor">{esc(name)}</text>\n'
    if members:
        sep = ty + 8
        s += f'<line x1="{x}" y1="{sep}" x2="{x + w}" y2="{sep}" stroke="var(--rule-strong)"/>\n'
        for i, m in enumerate(members):
            s += (f'<text x="{x + 10}" y="{sep + 16 + i * LINE_H}" font-family="JetBrains Mono, monospace" font-size="10.5" '
                  f'fill="var(--ink-2)">{esc(m)}</text>\n')
    return s, h


def rel_line(p, d, kind, label_xy=None, label=None):
    """kind: own (diamond at start), inherit (triangle at end), use (dashed, open arrow at end)."""
    if kind == "own":
        s = f'<path d="{d}" stroke="currentColor" stroke-width="1.3" fill="none" marker-start="url(#{p}-dia)"/>\n'
    elif kind == "inherit":
        s = f'<path d="{d}" stroke="currentColor" stroke-width="1.3" fill="none" marker-end="url(#{p}-tri)"/>\n'
    else:
        s = f'<path d="{d}" stroke="currentColor" stroke-width="1.3" stroke-dasharray="5 4" fill="none" marker-end="url(#{p}-open)"/>\n'
    if label:
        s += _halo(label_xy[0], label_xy[1], label, anchor="start")
    return s


def class_overview_svg():
    p = "svg-classes"
    g = ""
    boxes = {}

    def add(key, x, y, w, name, members=(), stereo=None):
        nonlocal g
        s, h = class_box(x, y, w, name, members, stereo)
        g += s
        boxes[key] = (x, y, w, h)

    add("main", 340, 20, 260, "MainViewModel", ["+Server : ServerViewModel", "+Client : ClientViewModel", "+Browser : BrowserViewModel"])
    add("svm", 30, 140, 280, "ServerViewModel", ["+Stations, Tags, Log", "+UseGateway(on) · IsAuto", "+StartAsync() · Stop()", "-RefreshFromServer()  // 300 ms"])
    add("cvm", 630, 140, 280, "ClientViewModel", ["+Machines, Messages, Collected", "+ModeIndex  // Direct · Gateway", "+ConnectAsync() · DisconnectAsync()", "-RecomputeLine()"])
    add("host", 30, 300, 280, "SmtLineHost", ["+Sim : LineSimulator", "-_servers : DemoServer[8]", "+StartStationAsync(i) · StopStation(i)", "+GetTags()"])
    add("gw", 330, 300, 280, "GatewayHost", ["-_server : DemoServer", "+StartAsync() · Stop()", "+MachinesOnline"])
    add("client", 630, 300, 280, "MesClient", ["-_links : UaLink[]  // 8 or 1", "-TriggerQueue, MessageQueue", "+ConnectAsync(LinkMode)", "+StartLine() · StopLine()", "+CallMachine(name, method)", "+event TagChanged, LinkChanged"])
    add("sim", 30, 450, 280, "LineSimulator", ["-_slots : Board[8] · _buffer", "-_timer  // 250 ms", "+Start(i) · Stop(i) · ResetAlarm(i)", "+LoadBoard() · SetManual()", "+event StationChanged, MachineEvent"])
    add("demo", 330, 450, 280, "DemoServer", ["+NodeManager", "+StartAsync(name, url, ...)", "-OnImpersonateUser()"], stereo="StandardServer")
    add("db", 630, 470, 280, "MesDatabase", ["+Save(CfxMessage)", "+GetReport() : MesReport"])
    add("snm", 30, 600, 280, "StationNodeManager", ["one machine: Reflow.PeakTemp ...", "+CreateAddressSpace()", "-Refresh()  // on StationChanged", "+Snapshot()"], stereo="CustomNodeManager2")
    add("gnm", 330, 600, 280, "GatewayNodeManager", ["Line1.<machine>.* mirrors", "-OnSeq(): read, then raise Seq", "-ForwardCall() · ForwardWrite()", "+OnlineCount"], stereo="CustomNodeManager2")
    add("link", 630, 600, 280, "UaLink", ["+Watch(path) · WatchEvents()", "+Read · Write · Call", "-keep-alive lost -> retry 3 s", "+event ConnectionChanged"])

    def bottom(k): x, y, w, h = boxes[k]; return y + h
    # ownership (diamond at the owner)
    g += rel_line(p, f"M400 {bottom('main')} L400 122 L170 122 L170 140", "own")
    g += rel_line(p, f"M540 {bottom('main')} L540 122 L770 122 L770 140", "own")
    g += rel_line(p, f"M170 {bottom('svm')} L170 300", "own")
    g += rel_line(p, f"M280 {bottom('svm')} L280 270 L470 270 L470 300", "own")
    g += rel_line(p, f"M770 {bottom('cvm')} L770 300", "own")
    g += rel_line(p, f"M100 {bottom('host')} L100 450", "own")
    g += rel_line(p, f"M250 {bottom('host')} L250 428 L400 428 L400 450", "own", (300, 422), "x8")
    g += rel_line(p, f"M520 {bottom('gw')} L520 450", "own", (528, 426), "x1")
    g += rel_line(p, f"M770 {bottom('client')} L770 470", "own")
    g += rel_line(p, f"M910 380 L926 380 L926 640 L910 640", "own")
    g += rel_line(p, f"M380 {bottom('demo')} L380 582 L200 582 L200 600", "own")
    g += rel_line(p, f"M520 {bottom('demo')} L520 600", "own")
    # use
    g += rel_line(p, f"M100 600 L100 {bottom('sim') + 2}", "use")
    g += rel_line(p, "M610 650 L628 650", "use")
    # the network: the links reach the node managers only over OPC UA
    Y = max(bottom("snm"), bottom("gnm"), bottom("link")) + 26
    g += (f'<path d="M770 {bottom("link")} L770 {Y} L100 {Y} L100 {bottom("snm") + 2}" stroke="var(--accent)" stroke-width="1.6" '
          f'stroke-dasharray="6 4" fill="none" marker-end="url(#{p}-open)"/>\n')
    g += (f'<path d="M470 {Y} L470 {bottom("gnm") + 2}" stroke="var(--accent)" stroke-width="1.6" '
          f'stroke-dasharray="6 4" fill="none" marker-end="url(#{p}-open)"/>\n')
    g += _halo(470, Y + 20, "OPC UA · machines :4841 - :4848 · gateway :4840", fill="var(--accent)")
    return _fig(p, 940, Y + 34, "Class overview: the line side (simulator, eight machine servers, gateway in Gateway mode) and the EAP side (MesClient with its links) meet only over OPC UA",
                g, "<b>Hai phía chỉ gặp nhau qua mạng.</b> <code>UaLink</code> là OPC UA client: của EAP (8 link hoặc 1 link tới gateway) "
                   "và của gateway (8 link tới các máy). Đường nét đứt màu trắng là mạng.")


# ---------------------------------------------------------------- sequence diagrams

def sequence_svg(p, parts, steps, caption, aria, col=158, row=32):
    """parts: [(key, name, sub)]; steps: ('call'|'reply', a, b, text) | ('self', a, text) |
    ('frame', text, n_rows) opens a box around the next n_rows steps."""
    xs = {k: 20 + col / 2 + i * col for i, (k, _, _) in enumerate(parts)}
    W = int(40 + len(parts) * col)
    top = 16
    g = ""
    for k, name, sub in parts:
        x = xs[k]
        g += f'<rect x="{x - col / 2 + 8}" y="{top}" width="{col - 16}" height="42" fill="var(--surface-2)" stroke="currentColor"/>\n'
        g += f'<text x="{x}" y="{top + 18}" text-anchor="middle" font-weight="600" font-size="12.5" fill="currentColor">{esc(name)}</text>\n'
        g += f'<text x="{x}" y="{top + 34}" text-anchor="middle" font-size="10.5" fill="var(--ink-3)">{esc(sub)}</text>\n'
    y = top + 42 + 34
    frames = []
    body = ""
    for st in steps:
        kind = st[0]
        if kind == "frame":
            y += 10
            frames.append((st[1], y - 22, st[2]))
            y += 12
            continue
        if kind == "self":
            _, a, text = st
            x = xs[a]
            # the loop and its text go right, except on the last lane, where there is no room: they go left
            d = -1 if x > W - col else 1
            body += (f'<path d="M{x} {y - 6} L{x + 26 * d} {y - 6} L{x + 26 * d} {y + 8} L{x + 2 * d} {y + 8}" '
                     f'stroke="currentColor" stroke-width="1.2" fill="none" marker-end="url(#{p}-ar)"/>\n')
            body += _halo(x + 32 * d, y + 2, text, anchor="start" if d > 0 else "end")
            y += row + 4
            continue
        _, a, b, text = st
        x1, x2 = xs[a], xs[b]
        dash = ' stroke-dasharray="5 4"' if kind == "reply" else ""
        mk = f"url(#{p}-open)" if kind == "reply" else f"url(#{p}-ar)"
        body += f'<path d="M{x1} {y} L{x2 - (6 if x2 > x1 else -6)} {y}" stroke="currentColor" stroke-width="1.2"{dash} fill="none" marker-end="{mk}"/>\n'
        body += _halo((x1 + x2) / 2, y - 6, text)
        y += row
    for text, fy, n in frames:
        fh = n * row + 30
        g += f'<rect x="{30}" y="{fy}" width="{W - 60}" height="{fh}" fill="none" stroke="var(--rule-strong)" stroke-dasharray="4 3"/>\n'
        g += f'<rect x="30" y="{fy}" width="{len(text) * 6.9 + 16}" height="18" fill="var(--surface-2)" stroke="var(--rule-strong)"/>\n'
        g += f'<text x="38" y="{fy + 13}" font-family="JetBrains Mono, monospace" font-size="10.5" fill="var(--ink-2)">{esc(text)}</text>\n'
    end = y + 4
    for k, _, _ in parts:
        g += f'<line x1="{xs[k]}" y1="{top + 42}" x2="{xs[k]}" y2="{end}" stroke="var(--rule-strong)" stroke-dasharray="3 4"/>\n'
    g += body
    return _fig(p, W, end + 16, aria, g, caption)


def one_board_svg():
    parts = [("sim", "LineSimulator", "the machine"), ("nm", "StationNodeManager", "AOI server :4845"),
             ("sdk", "OPC UA stack", "server + client"), ("pub", "UaLink", "publish thread"),
             ("eap", "EAP worker", "thread"), ("mes", "MES worker", "thread"), ("db", "MesDatabase", "SQLite")]
    steps = [
        ("self", "sim", "AOI cycle done: Serial, Result, DefectCode, Seq+1"),
        ("call", "sim", "nm", "StationChanged(AOI)"),
        ("self", "nm", "Refresh(): data first, Seq last"),
        ("call", "nm", "sdk", "ClearChangeMasks"),
        ("reply", "sdk", "pub", "data change: AOI.Seq"),
        ("call", "pub", "eap", "TriggerQueue.Add(\"AOI\")"),
        ("call", "eap", "sdk", "Read(AOI.SerialNumber, Result, DefectCode)"),
        ("reply", "sdk", "eap", "3 DataValues"),
        ("call", "eap", "mes", "MessageQueue.Add(CfxMessage)"),
        ("self", "mes", "append JSON line"),
        ("call", "mes", "db", "Save()  (transaction)"),
        ("frame", "alt: 3 AOI FAIL in a row, interlock on", 2),
        ("call", "mes", "sdk", "Call Stop() on all 8 machines"),
        ("call", "mes", "sdk", "after 5 s: Call Start() on all 8"),
    ]
    return sequence_svg("svg-one-board", parts, steps,
                        "<b>Chỉ trigger đi qua luồng publish.</b> Đọc dữ liệu và ghi database nằm ở hai luồng worker. Ở chế độ Gateway, "
                        "<code>Read</code> và <code>Call</code> đi tới gateway, gateway chuyển tiếp tới máy.",
                        "Sequence: one AOI result goes from the simulated machine through its OPC UA server, the EAP link, the trigger queue, the EAP worker and the MES worker to the database")


def start_stop_svg():
    parts = [("u", "User", "button"), ("svm", "ServerViewModel", "SMT LINE tab"), ("host", "SmtLineHost", "8 servers"),
             ("cvm", "ClientViewModel", "EAP tab"), ("c", "MesClient", "EAP / MES")]
    steps = [
        ("call", "u", "svm", "Start Server"),
        ("call", "svm", "host", "StartAsync()  (Task.Run)"),
        ("self", "host", "LineSimulator + 8 DemoServer :4841-4848"),
        ("self", "svm", "GatewayHost.StartAsync()  :4840"),
        ("self", "svm", "start 300 ms refresh timer"),
        ("call", "u", "cvm", "Connect (Direct)"),
        ("call", "cvm", "c", "ConnectAsync(Direct)  (Task.Run)"),
        ("self", "c", "mes.db, CFX log, 2 queues, 2 workers"),
        ("call", "c", "host", "8 links: GetEndpoints, CreateSession, Activate"),
        ("call", "c", "host", "8 x CreateSubscription + items + events"),
        ("call", "u", "cvm", "Start Line"),
        ("call", "c", "host", "Call Start() on each machine"),
        ("call", "u", "cvm", "Disconnect"),
        ("self", "c", "dispose 8 links (subscriptions, sessions)"),
        ("self", "c", "drain TriggerQueue, then MessageQueue"),
    ]
    return sequence_svg("svg-start-stop", parts, steps,
                        "<b>Đóng cửa sổ</b> chạy <code>MainViewModel.Shutdown()</code>: ngắt EAP trước, rồi gateway, rồi 8 server máy.",
                        "Sequence: start the line and its servers, connect the EAP with eight links, start every machine, then disconnect in order",
                        col=196)


# ---------------------------------------------------------------- pages

def cach_doc():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p>Các sơ đồ dùng ký hiệu UML: <b>sơ đồ lớp</b> cho biết lớp nào giữ lớp nào, <b>sơ đồ tuần tự</b> cho biết ai gọi ai, theo thứ tự thời gian.
Tên trong hình là tên lớp và tên member thật trong mã nguồn. Chữ trong hình để tiếng Anh.</p>
<h2 id="so-do-lop">Sơ đồ lớp</h2>
<div class="table-wrap"><table>
<thead><tr><th>Ký hiệu</th><th>Nghĩa</th></tr></thead>
<tbody>
<tr><td>Đường có hình thoi đặc ở đầu A</td><td>A <b>sở hữu</b> B: A tạo ra B, B sống cùng A</td></tr>
<tr><td>Đường có tam giác rỗng ở đầu B</td><td>A <b>kế thừa</b> B</td></tr>
<tr><td>Đường nét đứt, mũi tên mở</td><td>A <b>dùng</b> B trong một lời gọi</td></tr>
<tr><td>Đường nét đứt màu trắng</td><td>Đi qua <b>mạng</b> (OPC UA)</td></tr>
<tr><td class="mono">+ / - / #</td><td>public / private / protected</td></tr>
<tr><td class="mono">«OPC Foundation»</td><td>Lớp của thư viện, không phải của demo</td></tr>
</tbody></table></div>
<h2 id="so-do-tuan-tu">Sơ đồ tuần tự</h2>
<div class="table-wrap"><table>
<thead><tr><th>Ký hiệu</th><th>Nghĩa</th></tr></thead>
<tbody>
<tr><td>Cột có hộp tên ở trên</td><td>Một đối tượng hoặc một luồng; dòng chấm đi xuống là thời gian</td></tr>
<tr><td>Mũi tên liền, đầu đặc</td><td>Gọi hoặc gửi</td></tr>
<tr><td>Mũi tên nét đứt, đầu mở</td><td>Trả về, hoặc thông báo do server đẩy</td></tr>
<tr><td>Mũi tên quay về chính nó</td><td>Việc làm bên trong đối tượng đó</td></tr>
<tr><td>Khung nét đứt có nhãn <code>alt</code></td><td>Các bước chỉ chạy khi điều kiện trong nhãn đúng</td></tr>
</tbody></table></div>
<p>Chỉ những member giải thích được một quan hệ mới được vẽ; API đầy đủ nằm trong mã nguồn.</p>
'''
    write("so_do_lop/00_cach_doc.html", body=body)


def toan_he_thong():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Phía line và phía EAP dưới một vỏ WPF; giữa hai phía chỉ có OPC UA.</em></p>
''' + class_overview_svg() + '''
<h2 id="hai-phia">Hai phía</h2>
<ul>
<li><b>Phía line:</b> <code>ServerViewModel</code> giữ <code>SmtLineHost</code> và <code>GatewayHost</code>.
<code>SmtLineHost</code> giữ <code>LineSimulator</code> (cái line vật lý, không có OPC UA) và 8 <code>DemoServer</code>, mỗi máy một server;
mỗi server có một <code>StationNodeManager</code> chỉ cho thấy máy của nó. <code>GatewayHost</code> giữ một <code>DemoServer</code> nữa
với <code>GatewayNodeManager</code>, vừa là server cho EAP vừa là client (8 <code>UaLink</code>) của các máy.
Tab SMT LINE đọc thẳng bộ nhớ qua <code>GetTags()</code> và <code>Slots()</code>, không qua OPC UA.</li>
<li><b>Phía EAP:</b> <code>ClientViewModel</code> giữ <code>MesClient</code>. Client giữ các <code>UaLink</code> (8 khi Direct, 1 khi Gateway),
<code>MesDatabase</code>, và tạo <code>CfxMessage</code>. Tab EAP và MES chỉ thấy line qua <code>MesClient</code>, tức là qua OPC UA.</li>
<li><code>MainViewModel</code> giữ cả hai ViewModel và lo việc dừng theo thứ tự khi đóng cửa sổ.</li>
</ul>
'''
    write("so_do_lop/01_toan_he_thong.html", body=body)


def mot_bo():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Một kết quả AOI, từ trạm giả lập tới màn hình MES.</em></p>
''' + one_board_svg() + '''
<h2 id="doc-hinh">Đọc hình</h2>
<ol>
<li>Máy AOI làm xong một bo. Server của AOI chép dữ liệu từ bộ mô phỏng: dữ liệu trước, <code>Seq</code> sau, trong cùng một lần khóa; <code>ClearChangeMasks</code> đẩy thay đổi ra.</li>
<li>Thư viện OPC UA gửi thông báo về link của EAP trong chu kỳ publish (200 ms). Callback chỉ bỏ tên máy vào <code>TriggerQueue</code>.</li>
<li>EAP worker đọc 3 giá trị trong một lần Read, dựng <code>CfxMessage</code>, bỏ vào <code>MessageQueue</code>.</li>
<li>MES worker ghi một dòng JSON, ghi SQLite trong transaction, rồi báo cho màn hình.</li>
<li>Khi đủ 3 bo AOI FAIL liên tiếp và ô Interlock đang bật, MES gọi <code>Stop()</code> trên cả 8 máy và 5 s sau gọi <code>Start()</code>.</li>
</ol>
'''
    write("so_do_lop/02_mot_bo.html", body=body)


def khoi_dong():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Thứ tự khởi động và dừng.</em></p>
''' + start_stop_svg() + '''
<h2 id="vi-sao">Vì sao theo thứ tự này</h2>
<ul>
<li>EAP cần server để nối, nên <b>Start Server</b> trước <b>Connect</b>. Nếu một máy chưa lên, link của máy đó tự thử lại mỗi 3 s, các máy khác vẫn chạy.</li>
<li>Database, file log, hàng đợi và worker được tạo <b>trước</b> subscription, để thông báo đầu tiên đã có chỗ đi.</li>
<li>Khi dừng, đóng các link trước để không còn trigger mới, rồi xả <code>TriggerQueue</code> và <code>MessageQueue</code>.
Mọi trigger đã nhận đều thành bản ghi trong database.</li>
</ul>
'''
    write("so_do_lop/03_khoi_dong.html", body=body)


def build():
    cach_doc(); toan_he_thong(); mot_bo(); khoi_dong()
    section_index("so_do_lop/so_do_lop.html",
                  "<p>Bốn trang: cách đọc ký hiệu, sơ đồ lớp của toàn hệ thống, và hai sơ đồ tuần tự. Mọi hình vẽ bằng SVG nằm sẵn trong trang, mở được khi không có mạng.</p>")
