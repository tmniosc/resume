"""Nền tảng: what EAP and MES are, before the architecture of the demo."""
from frame import write, section_index
from svg import box, heading, arrow, label, figure
from p_sd import sequence_svg


# ---------------------------------------------------------------- 00 SMT line
def smt_line():
    stages = [("Printer", "solder paste"), ("SPI", "paste 3D check"), ("Mounter", "pick & place"),
              ("Reflow", "oven"), ("AOI", "optical check"), ("ICT", "in-circuit test"),
              ("Programming", "firmware (ISP)"), ("FCT", "function test")]
    g = ""
    w, gap, x0 = 100, 12, 14
    xs = [x0 + i * (w + gap) for i in range(len(stages))]
    for i, (n, sub) in enumerate(stages):
        x = xs[i]
        demo = True
        g += box(x, 50, w, 56, n, sub, center=True, strong=demo)
        if i < len(stages) - 1:
            g += arrow(f"M{x + w} 78 L{x + w + gap} 78")
    # groups: assembly (0-3), inspection (4), test and programming (5-7)
    def group(i0, i1, text):
        a, b = xs[i0], xs[i1] + w
        return f'<path d="M{a} 128 L{b} 128" stroke="var(--rule-strong)"/>\n' + label((a + b) / 2, 146, text)
    g += group(0, 3, "SMT assembly") + group(4, 4, "inspection") + group(5, 7, "electrical test · firmware")
    W = xs[-1] + w + 14
    g += heading(W / 2, 30, "PCB in → PCBA out", "middle", size=13)
    g += label(W / 2, 176, "all eight stations are simulated in the demo", accent=True)
    fig = figure(W, 190, "SMT line: printer, SPI, mounter, reflow, AOI, ICT, programming, FCT; the demo simulates SPI, mounter, reflow and AOI",
                 g, "<b>Tám công đoạn, một chiều.</b> Bo trần đi vào ở Printer, ra khỏi FCT thành PCBA đã nạp firmware và đã kiểm tra. "
                    "Demo giả lập đủ cả tám trạm.")
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Line SMT gắn linh kiện dán lên bo trần, hàn chết, rồi kiểm tra từ ngoài vào trong.</em></p>
<p><b>SMT</b> (Surface Mount Technology) là cách lắp ráp linh kiện dán bề mặt lên bo mạch. Bo trần (PCB)
đi vào đầu line; cuối line ra <b>PCBA</b>, bo đã gắn linh kiện và đã test.</p>
''' + fig + '''
<h2 id="cong-doan">Từng công đoạn</h2>
<div class="table-wrap"><table>
<thead><tr><th>Công đoạn</th><th>Làm gì</th><th>Lỗi hay bắt được</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>Printer</b><br><span class="dim">Solder Paste Printer</span></td><td>Đặt <b>stencil</b> (tấm thép có lỗ đúng vị trí pad) lên bo; dao gạt quét <b>kem hàn</b> qua lỗ xuống pad</td><td>-</td></tr>
<tr><td class="nowrap"><b>SPI</b><br><span class="dim">Solder Paste Inspection</span></td><td>Camera 3D đo kem trên từng pad: thể tích, chiều cao, diện tích, độ lệch</td><td>Thiếu kem, thừa kem, lệch, dính cầu</td></tr>
<tr><td class="nowrap"><b>Mounter</b><br><span class="dim">Pick &amp; Place</span></td><td>Đầu hút gắp linh kiện từ cuộn (feeder), đặt lên kem đúng tọa độ</td><td>Gắp hỏng, thiếu linh kiện, đặt lệch</td></tr>
<tr><td class="nowrap"><b>Reflow</b><br><span class="dim">Reflow Oven</span></td><td>Lò nhiều vùng nhiệt; kem nóng chảy rồi đông lại, hàn chết linh kiện</td><td>Quá nhiệt, hàn nguội (theo profile nhiệt)</td></tr>
<tr><td class="nowrap"><b>AOI</b><br><span class="dim">Automated Optical Inspection</span></td><td>Camera (2D / 3D) kiểm tra sau hàn, so với dữ liệu chuẩn</td><td>Thiếu, lệch, ngược chiều linh kiện; cầu hàn; tombstone</td></tr>
<tr><td class="nowrap"><b>ICT</b><br><span class="dim">In-Circuit Test</span></td><td>Jig kim châm vào test point, đo từng linh kiện (R, C, diode), kiểm tra hở / ngắn mạch</td><td>Sai giá trị, hở mạch, ngắn mạch</td></tr>
<tr><td class="nowrap"><b>Programming</b><br><span class="dim">In-line Programming (ISP)</span></td><td>Nạp firmware hoặc cấu hình vào chip trên bo qua đầu nạp (ST-Link, PICkit, J-Link, writer riêng của hãng); ghi, đọc lại, kiểm checksum</td><td>Nạp lỗi, sai phiên bản, checksum sai, chip không phản hồi</td></tr>
<tr><td class="nowrap"><b>FCT</b><br><span class="dim">Function Test</span></td><td>Cấp nguồn, cho bo chạy như thật, đo tín hiệu</td><td>Bo không hoạt động đúng chức năng</td></tr>
</tbody></table></div>
<p>Bước nạp firmware có thể là một trạm riêng như trên, hoặc gộp vào ICT hay FCT tùy sản phẩm. Ngoài ra có thể có: X-ray cho linh kiện chân ẩn (BGA),
rửa bo, phủ keo bảo vệ (conformal coating). Các máy liền nhau báo cho nhau "bo sắp tới" bằng tín hiệu SMEMA hoặc chuẩn IPC-HERMES-9852.</p>

<h2 id="trong-demo">Trong demo</h2>
<p>Demo giả lập đủ tám trạm: <b>Printer → SPI → Mounter → Reflow → AOI → ICT → Programming → FCT</b>, mỗi trạm có số đo và quy tắc đạt riêng; kết quả cuối của bo chốt ở FCT (xem <a href="../kien_truc/04_mot_bo.html">Board Flow</a>).</p>
'''
    write("nen_tang/00_smt_line.html", body=body)


# ---------------------------------------------------------------- 01 ISA-95
def isa95():
    g = ""
    rows = [
        ("Level 4", "ERP · business planning", "SAP, Oracle · orders, purchasing, cost, finance", "days · months"),
        ("Level 3", "MES · manufacturing operations", "lot / route, track-in / out, traceability, quality, OEE", "shift · hours · minutes"),
        ("Level 2", "Supervisory control", "HMI, SCADA, DCS, the equipment PC (AOI, tester, mounter)", "seconds"),
        ("Level 1", "Basic control", "PLC, MCU board, motion card, I/O", "milliseconds"),
        ("Level 0", "Physical process", "sensors, actuators, motors, the board on the conveyor", "real time"),
    ]
    widths = [300, 400, 500, 600, 700]
    y = 30
    for (lv, name, sub, t), w in zip(rows, widths):
        x = 450 - w / 2
        strong = lv == "Level 3"
        g += box(x, y, w, 52, f"{lv} · {name}", sub, strong=strong, center=True)
        g += label(x - 12, y + 30, t, anchor="end")
        y += 64
    # EAP to the right, bridging level 2 and level 3
    g += '<rect x="745" y="132" width="140" height="44" fill="var(--bg)" stroke="var(--accent)" stroke-width="2"/>\n'
    g += '<text x="815" y="152" text-anchor="middle" font-weight="700" fill="var(--accent)">EAP</text>\n'
    g += '<text x="815" y="167" text-anchor="middle" font-size="10.5" fill="var(--ink-2)">equipment ↔ MES</text>\n'
    g += arrow("M815 132 L815 120 L652 120", accent=True) + arrow("M815 176 L815 184 L702 184", accent=True)
    g += heading(450, 18, "ISA-95 · where each system sits", "middle", size=13)
    fig = figure(900, 360, "ISA-95 pyramid: level 0 process, level 1 PLC, level 2 SCADA and equipment PC, level 3 MES, level 4 ERP; EAP sits between level 2 and level 3",
                 g, "<b>EAP là cây cầu giữa tầng 2 và tầng 3.</b> Máy nói ngôn ngữ của máy (PLC, SECS/GEM, OPC UA, file log); "
                    "MES nói ngôn ngữ của sản xuất (lot, công đoạn, kết quả). EAP dịch giữa hai bên.")
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Nhà máy chia hệ thống thành nhiều tầng; mỗi tầng nhanh hơn tầng trên và biết ít hơn về kinh doanh.</em></p>
<p><b>ISA-95</b> (IEC 62264) là chuẩn mô tả cách hệ thống điều khiển máy nối với hệ thống quản lý doanh nghiệp. Nó chia nhà máy thành 5 tầng.
Biết mình đang làm ở tầng nào giúp trả lời ngay câu hỏi "hệ thống này nói chuyện với ai, nhanh cỡ nào, dữ liệu gì".</p>
''' + fig + '''
<h2 id="cac-tang">Các tầng</h2>
<div class="table-wrap"><table>
<thead><tr><th>Tầng</th><th>Làm gì</th><th>Ví dụ quen thuộc</th><th>Nhịp</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>0</b> · Quá trình</td><td>Vật lý: dòng điện, nhiệt, chuyển động</td><td>Cảm biến, solenoid, motor, bo mạch trên băng tải</td><td>tức thời</td></tr>
<tr><td class="nowrap"><b>1</b> · Điều khiển cơ bản</td><td>Đọc cảm biến, bật tắt cơ cấu theo logic</td><td>PLC LS / Mitsubishi, board STM32, card EtherCAT</td><td>ms</td></tr>
<tr><td class="nowrap"><b>2</b> · Giám sát</td><td>Màn hình vận hành, chạy trình tự test, giám sát nhiều máy</td><td>Phần mềm C# của tester, AOI, HMI, SCADA</td><td>giây</td></tr>
<tr><td class="nowrap"><b>3</b> · Điều hành sản xuất</td><td>Biết lot nào ở đâu, bo nào đạt, máy nào dừng, ca nào làm được bao nhiêu</td><td><b>MES</b>, hệ thống chất lượng, kho vật tư</td><td>phút, giờ, ca</td></tr>
<tr><td class="nowrap"><b>4</b> · Kinh doanh</td><td>Đơn hàng, mua vật tư, giá thành, kế hoạch tháng</td><td><b>ERP</b> (SAP, Oracle)</td><td>ngày, tháng</td></tr>
</tbody></table></div>

<h2 id="eap-o-dau">EAP ở đâu</h2>
<p>EAP không có tầng riêng trong chuẩn; trong thực tế nó nằm <b>giữa tầng 2 và tầng 3</b>. Mỗi loại máy có một EAP (hoặc một module EAP),
nói giao thức của máy ở phía dưới và nói tin nhắn của MES ở phía trên. Xem <a href="03_eap.html">EAP</a>.</p>

'''
    write("nen_tang/01_isa95.html", body=body)


# ---------------------------------------------------------------- 02 MES
def mes():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>MES trả lời câu hỏi: ngay lúc này, cái gì đang được làm, ở đâu, đạt hay hỏng, và vì sao.</em></p>
<p><b>MES</b> (Manufacturing Execution System, hệ thống điều hành sản xuất) theo dõi sản phẩm từ lúc vào line tới lúc ra kho.
ERP biết "tháng này phải giao 100.000 bo"; MES biết "bo PCB2611230009 đang ở lò reflow, nhiệt đỉnh 252 °C, sẽ bị AOI loại".</p>

<h2 id="khai-niem">Các khái niệm cốt lõi</h2>
<div class="table-wrap"><table>
<thead><tr><th>Khái niệm</th><th>Nghĩa</th><th>Ví dụ SMT / PCB</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>Lot</b></td><td>Một nhóm sản phẩm làm cùng nhau, cùng model, cùng vật tư</td><td>Lot 500 panel cùng model, cùng cuộn linh kiện</td></tr>
<tr><td class="nowrap"><b>Serial / Panel / Array</b></td><td>Định danh từng đơn vị; một panel chứa nhiều array (bo con)</td><td>Panel quét mã, 8 array được test song song</td></tr>
<tr><td class="nowrap"><b>Route / Operation</b></td><td>Thứ tự công đoạn sản phẩm phải đi qua</td><td>Printer → SPI → Mounter → Reflow → AOI → ICT → Programming → FCT</td></tr>
<tr><td class="nowrap"><b>Track-in</b></td><td>Báo MES "lot / bo này bắt đầu ở công đoạn này"; MES kiểm tra trước khi cho chạy</td><td>Quét mã ở đầu máy AOI</td></tr>
<tr><td class="nowrap"><b>Track-out</b></td><td>Báo MES "xong công đoạn, kết quả thế này"; MES chuyển sang công đoạn tiếp</td><td>AOI xong, gửi PASS / FAIL và mã lỗi</td></tr>
<tr><td class="nowrap"><b>Hold / Release</b></td><td>Khóa lot hoặc máy không cho chạy tiếp, chờ kỹ sư xử lý</td><td>Tỷ lệ lỗi vượt ngưỡng → hold lot</td></tr>
<tr><td class="nowrap"><b>Rework / Scrap</b></td><td>Sửa lại / hủy sản phẩm lỗi</td><td>Bo thiếu linh kiện đi rework rồi quay lại AOI</td></tr>
<tr><td class="nowrap"><b>Genealogy</b></td><td>Bo này dùng vật tư nào, lot linh kiện nào</td><td>Truy ra cuộn tụ lỗi đã gắn lên những bo nào</td></tr>
</tbody></table></div>

<h2 id="chuc-nang">Chức năng chính</h2>
<ol>
<li><b>Theo dõi WIP</b> (work in process): lot nào đang ở công đoạn nào, bao nhiêu cái.</li>
<li><b>Kiểm soát route</b> (interlock theo trình tự): bo chưa qua AOI thì không được vào ICT; sai model thì máy không được chạy.</li>
<li><b>Truy xuất</b> (traceability): theo serial tra ra từng trạm, từng số đo, từng vật tư.</li>
<li><b>Chất lượng</b>: ghi NG, mã lỗi, Pareto lỗi, SPC (biểu đồ kiểm soát), tự hold khi vượt ngưỡng.</li>
<li><b>Recipe / chương trình máy</b>: bảo đảm máy chạy đúng chương trình của model đang làm.</li>
<li><b>Hiệu suất thiết bị</b>: trạng thái máy, thời gian dừng, OEE.</li>
</ol>

<h2 id="chi-so">Chỉ số hay gặp</h2>
<div class="table-wrap"><table>
<thead><tr><th>Chỉ số</th><th>Công thức</th><th>Ghi chú</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>Yield</b></td><td>số PASS ÷ số đã test</td><td>Theo công đoạn hoặc cả line</td></tr>
<tr><td class="nowrap"><b>FPY</b> (First Pass Yield)</td><td>số PASS ngay lần đầu ÷ tổng</td><td>Không tính bo đã rework, nên khắt khe hơn yield</td></tr>
<tr><td class="nowrap"><b>OEE</b></td><td>Availability × Performance × Quality</td><td>Máy chạy bao nhiêu thời gian, nhanh bằng bao nhiêu % nhịp chuẩn, ra bao nhiêu % hàng tốt</td></tr>
<tr><td class="nowrap"><b>Takt time</b></td><td>thời gian có ÷ số lượng cần</td><td>Nhịp line phải đạt để kịp đơn hàng</td></tr>
<tr><td class="nowrap"><b>Pareto lỗi</b></td><td>đếm theo mã lỗi, sắp giảm dần</td><td>Vài lỗi đầu thường chiếm phần lớn</td></tr>
</tbody></table></div>

<h2 id="mes-lay-du-lieu">MES lấy dữ liệu từ đâu</h2>
<p>MES không tự nói chuyện với máy. Dữ liệu tới MES qua một trong các đường sau, từ đơn giản tới bài bản:</p>
<div class="table-wrap"><table>
<thead><tr><th>Cách</th><th>Ví dụ</th><th>Điểm yếu</th></tr></thead>
<tbody>
<tr><td>Phần mềm máy ghi file (CSV / TXT) vào thư mục chung, MES tự kéo về</td><td>Log test của tester Hansol</td><td>Trễ, không chặn được máy, khó kiểm soát lỗi file</td></tr>
<tr><td>Phần mềm máy ghi thẳng vào database của MES</td><td>INSERT vào SQL Server</td><td>Phần mềm máy phải biết schema MES</td></tr>
<tr><td><b>EAP</b> nói giao thức của máy và gửi tin nhắn cho MES</td><td>SECS/GEM, OPC UA, CFX qua message broker</td><td>Phải xây và bảo trì EAP, nhưng là cách chuẩn ở nhà máy lớn</td></tr>
</tbody></table></div>

<h2 id="trong-demo">Trong demo</h2>
<p>Phía MES của demo chỉ làm phần <b>truy xuất</b>, <b>chất lượng</b> (yield, Pareto) và một luật <b>hold</b> (interlock 3 NG liên tiếp).
Chưa có lot, route, track-in hay recipe; xem <a href="04_luong_eap_mes.html">Track-In / Track-Out Flow</a> để biết phần còn thiếu trông thế nào.</p>
'''
    write("nen_tang/02_mes.html", body=body)


# ---------------------------------------------------------------- 03 EAP
def eap():
    g = ""
    g = ""
    # one straight chain at y = 121: hardware <-> machine software (proxy) <-> EAP <-> message bus, MES below the bus
    g += box(10, 96, 140, 50, "Machine hardware", "sensors · motors · I/O", center=True)
    g += box(180, 96, 160, 50, "Machine software / PLC", "proxy: tester · AOI app", center=True)
    g += label(260, 166, "file · TCP · HTTP · OPC UA · SECS")
    g += '<rect x="400" y="20" width="250" height="204" fill="var(--surface)" stroke="var(--accent)" stroke-width="2"/>\n'
    g += heading(525, 44, "EAP", "middle")
    g += box(412, 56, 226, 34, "Driver: SECS/GEM · OPC UA · PLC", center=True)
    g += box(412, 100, 226, 34, "Data collection · alarm · status", center=True)
    g += box(412, 144, 226, 34, "Remote command · interlock", center=True)
    g += box(412, 186, 226, 30, "Store-and-forward buffer", center=True, dashed=True)
    g += box(716, 96, 176, 50, "Message bus", "RabbitMQ · Kafka · AMQP", center=True)
    g += box(716, 176, 176, 50, "MES", "lot · route · quality · trace", center=True, strong=True)
    g += arrow("M150 121 L180 121", both=True)
    g += arrow("M340 121 L400 121", both=True)
    g += label(370, 110, "protocol")
    g += arrow("M650 121 L716 121", accent=True, both=True)
    g += label(683, 110, "messages", accent=True)
    g += arrow("M804 146 L804 176", both=True)
    fig = figure(900, 240, "EAP: machine hardware is driven by the machine software or PLC, which acts as a proxy; the EAP talks to that software over a protocol, and to the MES through a message bus",
                 g, "<b>Phần mềm máy làm proxy.</b> EAP hiếm khi nói thẳng với cảm biến: phần mềm của máy (tester, app AOI) hoặc PLC điều khiển phần cứng, "
                    "và EAP nói chuyện với phần mềm đó. Phía máy thay theo loại máy; phía MES giống nhau cho mọi máy.")
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>EAP biến "máy nói" thành "sản xuất hiểu", và biến "sản xuất muốn" thành "máy làm".</em></p>
<p><b>EAP</b> (Equipment Automation Program, có nơi gọi là Equipment Interface, Equipment Integration hay Cell Controller) là phần mềm
đứng giữa máy và MES. Nhà máy có hàng trăm máy của nhiều hãng, mỗi hãng một giao thức; MES không thể học hết. EAP lo việc đó.</p>
''' + fig + '''
<h2 id="chuong-trinh-hay-module">EAP chạy ở đâu</h2>
<p>EAP là một chương trình, nhưng không phải lúc nào cũng đứng riêng. Theo chỗ chạy, có bốn kiểu:</p>
<div class="table-wrap"><table>
<thead><tr><th>Kiểu</th><th>Chạy ở đâu</th><th>Nói với máy bằng</th><th>Ví dụ</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>1. Module trong chương trình máy</b></td><td>Cùng tiến trình với phần mềm máy</td><td>Gọi hàm trực tiếp</td><td>Tester tự viết có một module lo việc gửi kết quả cho MES</td></tr>
<tr><td class="nowrap"><b>2. Chương trình riêng, cùng PC máy</b></td><td>Một tiến trình khác trên chính PC của máy test</td><td>File log, named pipe, TCP / OPC UA qua localhost</td><td>Phần mềm máy ghi CSV; một chương trình EAP chạy nền đọc file rồi gửi lên MES</td></tr>
<tr><td class="nowrap"><b>3. Chương trình riêng, chạy từ xa</b></td><td>Trên một server gần line, qua mạng</td><td>SECS/GEM, OPC UA, Modbus TCP</td><td>Một service nối tới máy AOI bằng SECS/GEM; phần mềm máy không biết gì về MES</td></tr>
<tr><td class="nowrap"><b>4. Module của nền tảng EAP</b></td><td>Trong một hệ thống lớn trên server</td><td>Driver cắm vào nền tảng</td><td>Nhà máy lớn có nền tảng EAP chung (kết nối MES, log, giám sát); mỗi loại máy viết thêm một module driver</td></tr>
</tbody></table></div>
<p>Kiểu 1 và 2 hợp với máy tự chế và tester: người viết phần mềm máy làm luôn phần nối MES, hoặc tách nó ra một chương trình nhỏ bên cạnh.
Kiểu 3 và 4 hợp với máy thương mại có sẵn SECS/GEM hoặc OPC UA: phần mềm máy giữ nguyên của hãng, nhà máy chỉ viết phần nối máy với MES.</p>
<p>Demo này là <b>kiểu 2</b>: <code>Mes.Client</code> là phần EAP riêng, nói với máy (<code>SmtLine.Server</code>) qua OPC UA tại <code>localhost</code>.
Đổi <code>localhost</code> thành IP của máy là thành <b>kiểu 3</b>, không phải sửa gì khác.</p>

<h2 id="may-dua-du-lieu">Máy đưa dữ liệu cho EAP bằng cách nào</h2>
<p>Phần mềm máy chỉ cần đưa kết quả cho EAP; việc nói với MES là của EAP. Có hai hướng: máy <b>đẩy</b> (push) hoặc EAP <b>kéo về</b> (pull).</p>
<div class="table-wrap"><table>
<thead><tr><th>Cách</th><th>Hướng</th><th>Ý chính</th><th>Hợp khi</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>File log</b> (CSV, TXT, XML)</td><td>EAP kéo về</td><td>Máy ghi file vào thư mục; EAP theo dõi thư mục (hoặc kéo qua mạng / FTP), đọc xong thì chuyển file sang thư mục đã xử lý</td><td>Máy cũ, không sửa được phần mềm; đơn giản nhất</td></tr>
<tr><td class="nowrap"><b>TCP socket</b></td><td>Máy đẩy</td><td>Máy mở kết nối tới EAP, gửi mỗi kết quả một dòng hoặc một gói có độ dài</td><td>Cần nhanh, tự định nghĩa giao thức</td></tr>
<tr><td class="nowrap"><b>HTTP REST</b></td><td>Máy đẩy</td><td>Máy gửi <code>POST</code> một JSON tới API của EAP, nhận lại mã trả lời</td><td>Dễ thử, dễ đọc log, tường lửa dễ mở</td></tr>
<tr><td class="nowrap"><b>JSON-RPC</b></td><td>Hai chiều</td><td>Gọi hàm từ xa bằng JSON (qua TCP, named pipe hay HTTP): máy gọi <code>ReportResult</code>, EAP gọi <code>Start</code></td><td>Cần cả gửi kết quả lẫn nhận lệnh</td></tr>
<tr><td class="nowrap"><b>Named pipe</b></td><td>Hai chiều</td><td>Như TCP nhưng chỉ trong một máy, không qua mạng</td><td>EAP chạy cùng PC với máy</td></tr>
<tr><td class="nowrap"><b>Database</b></td><td>EAP kéo về</td><td>Máy ghi vào bảng; EAP đọc các dòng mới</td><td>Máy đã có sẵn database</td></tr>
<tr><td class="nowrap"><b>MQTT</b></td><td>Máy đẩy</td><td>Máy publish lên một topic của broker; EAP subscribe</td><td>Nhiều thiết bị nhỏ, IoT</td></tr>
<tr><td class="nowrap"><b>OPC UA</b></td><td>EAP kéo / đăng ký</td><td>Máy là OPC UA server; EAP đọc tag hoặc đăng ký nhận thay đổi</td><td>Máy hoặc PLC đời mới; demo này dùng cách này</td></tr>
<tr><td class="nowrap"><b>SECS/GEM</b></td><td>Hai chiều</td><td>Máy gửi sự kiện S6F11, EAP gửi lệnh S2F41</td><td>Máy thương mại ngành bán dẫn, PCB</td></tr>
</tbody></table></div>
<p>Dù đi đường nào, dữ liệu tới EAP đều giống nhau: <b>mã bo / lot, trạm, kết quả, số đo, thời gian</b>. Khi chọn cách, cần trả lời ba câu:
mất mạng thì sao (máy có lưu lại để gửi sau không), EAP có cần ra lệnh ngược lại cho máy không, và ai đảm bảo một kết quả không bị gửi hai lần.</p>

<h2 id="eap-voi-mes">Sau đó EAP làm gì với MES</h2>
<ol>
<li><b>Kiểm tra trước khi chạy</b> (track-in): hỏi MES bo / lot này có được chạy ở trạm này không, recipe nào.</li>
<li><b>Chuẩn hóa</b>: đổi dữ liệu riêng của từng máy thành một dạng tin nhắn chung (ví dụ kiểu CFX <code>UnitsProcessed</code>).</li>
<li><b>Gửi cho MES</b>: qua message bus (RabbitMQ, Kafka), web service hoặc ghi vào database của MES; chờ MES xác nhận đã nhận.</li>
<li><b>Lưu tạm và gửi lại</b> khi MES hoặc mạng rớt, để không mất kết quả nào.</li>
<li><b>Chốt khi xong</b> (track-out): báo MES số đạt / hỏng, để MES chuyển lot sang công đoạn tiếp.</li>
<li><b>Nhận lệnh ngược lại</b>: MES hold lot hay dừng máy thì EAP chuyển lệnh xuống máy (chặn Start, Stop).</li>
</ol>
<p>Luồng chi tiết từng bước xem <a href="04_luong_eap_mes.html">Track-In / Track-Out Flow</a>.</p>

<h2 id="chuc-nang">Sáu việc của EAP</h2>
<div class="table-wrap"><table>
<thead><tr><th>Việc</th><th>Làm gì</th><th>Ví dụ</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>1. Kết nối máy</b></td><td>Nói đúng giao thức của từng máy, tự nối lại khi rớt</td><td>SECS/GEM (HSMS qua TCP), OPC UA, Modbus / MC Protocol tới PLC, đọc file log</td></tr>
<tr><td class="nowrap"><b>2. Thu thập dữ liệu</b></td><td>Nhận sự kiện (bắt đầu, kết thúc, đổi trạng thái), dữ liệu đo, alarm</td><td>Kết quả AOI từng bo, nhiệt lò, số lần gắp hỏng</td></tr>
<tr><td class="nowrap"><b>3. Dịch sang tin nhắn MES</b></td><td>Đổi dữ liệu máy thành một dạng chung, gửi qua message bus</td><td>JSON kiểu CFX <code>UnitsProcessed</code></td></tr>
<tr><td class="nowrap"><b>4. Điều khiển từ xa</b></td><td>Nhận lệnh từ MES rồi ra lệnh cho máy</td><td>START / STOP, chọn recipe theo model</td></tr>
<tr><td class="nowrap"><b>5. Interlock</b></td><td>Không cho máy chạy khi MES không đồng ý</td><td>Sai công đoạn, sai recipe, lot đang hold, vật tư hết hạn</td></tr>
<tr><td class="nowrap"><b>6. Lưu tạm và gửi lại</b></td><td>MES hoặc mạng rớt thì lưu cục bộ, có mạng lại thì gửi bù, không mất bản ghi</td><td>Hàng đợi trên đĩa, SQLite cục bộ</td></tr>
</tbody></table></div>

<h2 id="giao-thuc-may">Giao thức phía máy</h2>
<div class="table-wrap"><table>
<thead><tr><th>Giao thức</th><th>Hay gặp ở</th><th>Ý chính</th></tr></thead>
<tbody>
<tr><td class="nowrap"><b>SECS/GEM</b></td><td>Bán dẫn, PCB, nhiều máy SMT đời mới</td><td>Tin nhắn dạng <code>SxFy</code>; HSMS chạy trên TCP; GEM quy định máy phải có sự kiện, alarm, lệnh từ xa, recipe</td></tr>
<tr><td class="nowrap"><b>OPC UA</b></td><td>Máy mới, PLC đời mới, DCS / SCADA</td><td>Cây node, read / write / call / subscription; xem <a href="../opc_ua/01_tong_quan.html">What Is OPC UA</a></td></tr>
<tr><td class="nowrap"><b>IPC-CFX</b></td><td>SMT</td><td>Máy tự gửi tin nhắn JSON qua AMQP; xem <a href="../kien_truc/06_cfx.html">CFX Messages</a></td></tr>
<tr><td class="nowrap"><b>IPC-HERMES-9852</b></td><td>SMT, giữa các máy liền nhau</td><td>Máy trước báo máy sau bo sắp tới, kèm ID bo; thay cho tín hiệu SMEMA</td></tr>
<tr><td class="nowrap"><b>PLC</b></td><td>Máy tự chế, jig, băng tải</td><td>Modbus RTU / TCP, MC Protocol, LS Cnet; EAP đọc ghi thanh ghi, tự làm bắt tay</td></tr>
<tr><td class="nowrap"><b>File / database</b></td><td>Máy cũ, tester tự viết</td><td>Đọc CSV / XML máy xuất ra, hoặc đọc bảng database của máy</td></tr>
</tbody></table></div>

<h2 id="secs-gem">SECS/GEM: mấy tin nhắn cần nhớ</h2>
<div class="table-wrap"><table>
<thead><tr><th>Tin nhắn</th><th>Chiều</th><th>Nghĩa</th></tr></thead>
<tbody>
<tr><td class="mono">S1F1 / S1F2</td><td>host ↔ máy</td><td>Are You There / trả lời: kiểm tra còn sống</td></tr>
<tr><td class="mono">S1F13 / S1F14</td><td>host ↔ máy</td><td>Thiết lập liên lạc</td></tr>
<tr><td class="mono">S2F41 / S2F42</td><td>host → máy</td><td>Lệnh từ xa (START, STOP, PP-SELECT chọn recipe) / máy trả lời nhận hay từ chối</td></tr>
<tr><td class="mono">S5F1 / S5F2</td><td>máy → host</td><td>Báo alarm / host xác nhận</td></tr>
<tr><td class="mono">S6F11 / S6F12</td><td>máy → host</td><td>Báo sự kiện kèm dữ liệu (event report) / host xác nhận</td></tr>
<tr><td class="mono">S7F3 / S7F4</td><td>host → máy</td><td>Gửi chương trình (recipe) xuống máy</td></tr>
</tbody></table></div>
<p>Trong SECS/GEM, EAP đóng vai <b>host</b>. Chữ <code>S</code> là stream (nhóm chủ đề), <code>F</code> là function; số lẻ là câu hỏi hoặc thông báo, số chẵn là câu trả lời.</p>

<h2 id="thiet-ke">Những điều làm một EAP tốt</h2>
<ul>
<li><b>Không chặn luồng nhận:</b> nhận sự kiện nhanh, xử lý ở luồng khác (producer-consumer). Demo làm đúng điều này, xem <a href="../kien_truc/05_pipeline.html">EAP / MES Pipeline</a>.</li>
<li><b>Đọc dữ liệu sau trigger:</b> máy ghi dữ liệu xong mới bật cờ, EAP thấy cờ mới đọc. Demo dùng tag <code>Seq</code>.</li>
<li><b>Không mất bản ghi:</b> có hàng đợi bền (trên đĩa) và gửi lại; khi dừng thì xả hết hàng đợi trước khi đóng.</li>
<li><b>Tách driver:</b> phần nói với máy và phần nói với MES tách riêng, để thay máy chỉ thay driver.</li>
<li><b>Log đủ để truy lỗi:</b> mỗi tin nhắn vào ra có thời gian, mã bo, kết quả.</li>
<li><b>Timeout và tự nối lại:</b> mạng nhà máy rớt là chuyện thường; EAP phải tự phục hồi, không cần khởi động lại.</li>
</ul>

<h2 id="demo">Demo này là EAP ở mức nào</h2>
<div class="table-wrap"><table>
<thead><tr><th>Việc của EAP</th><th>Demo</th></tr></thead>
<tbody>
<tr><td>1. Kết nối máy</td><td>Có: OPC UA session, subscription</td></tr>
<tr><td>2. Thu thập dữ liệu</td><td>Có: trigger <code>Seq</code> rồi Read 3 giá trị; alarm qua subscription</td></tr>
<tr><td>3. Dịch sang tin nhắn MES</td><td>Có: <code>CfxMessage</code> dạng CFX <code>UnitsProcessed</code></td></tr>
<tr><td>4. Điều khiển từ xa</td><td>Có: Call Start / Stop / ResetAlarm, Write TaktTime</td></tr>
<tr><td>5. Interlock</td><td>Một phần: dừng line khi 3 AOI NG liên tiếp; chưa có kiểm tra route / recipe trước khi chạy</td></tr>
<tr><td>6. Lưu tạm và gửi lại</td><td>Chưa: hàng đợi chỉ nằm trong bộ nhớ</td></tr>
</tbody></table></div>
'''
    write("nen_tang/03_eap.html", body=body)


# ---------------------------------------------------------------- 04 flow
def luong():
    parts = [("op", "Operator", "scanner"), ("eq", "Equipment", "AOI · SECS/GEM"),
             ("eap", "EAP", "host"), ("mes", "MES", "server")]
    steps = [
        ("call", "op", "eap", "scan lot / panel ID"),
        ("call", "eap", "mes", "TrackIn request (lot, equipment)"),
        ("self", "mes", "check route, hold, model, recipe"),
        ("reply", "mes", "eap", "OK + recipe name"),
        ("call", "eap", "eq", "S2F41 PP-SELECT recipe"),
        ("reply", "eq", "eap", "S2F42 accepted"),
        ("call", "eap", "eq", "S2F41 START"),
        ("reply", "eq", "eap", "S6F11 ProcessStarted"),
        ("reply", "eq", "eap", "S6F11 UnitDone + data (per board)"),
        ("call", "eap", "mes", "UnitData message (serial, result, defects)"),
        ("reply", "eq", "eap", "S6F11 ProcessCompleted"),
        ("call", "eap", "mes", "TrackOut (lot, counts)"),
        ("self", "mes", "move lot to next operation"),
        ("frame", "alt: MES says NG (wrong route / lot on hold)", 2),
        ("reply", "mes", "eap", "TrackIn rejected + reason"),
        ("call", "eap", "eq", "no START · show reason to operator"),
    ]
    fig = sequence_svg("svg-trackinout", parts, steps,
                       "<b>Track-in → chạy → track-out.</b> MES quyết định có cho chạy hay không trước khi máy bắt đầu; EAP lo phần nói chuyện với máy.",
                       "Sequence: operator scans the lot, EAP asks MES for track-in, MES checks route and returns the recipe, EAP selects the recipe and starts the machine, the machine reports events and data, EAP sends unit data and track-out to MES",
                       col=210)
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Một lot đi qua một máy: hỏi trước khi chạy, báo trong khi chạy, chốt khi xong.</em></p>
<p>Đây là luồng điển hình ở nhà máy dùng SECS/GEM. Tên tin nhắn phía MES (TrackIn, UnitData, TrackOut) khác nhau tùy nhà máy;
ý nghĩa thì giống nhau.</p>
''' + fig + '''
<h2 id="tung-buoc">Từng bước</h2>
<ol>
<li><b>Quét mã:</b> người vận hành (hoặc máy quét tự động) đọc mã lot / panel ở đầu máy.</li>
<li><b>Track-in:</b> EAP hỏi MES. MES kiểm tra: lot có đúng công đoạn này không, có đang hold không, model và recipe là gì.</li>
<li><b>Chọn recipe:</b> MES trả tên recipe; EAP ra lệnh cho máy chọn đúng chương trình (S2F41 PP-SELECT), hoặc gửi chương trình xuống (S7F3).</li>
<li><b>Chạy:</b> EAP ra lệnh START. Máy báo sự kiện bắt đầu, rồi từng bo xong kèm dữ liệu (S6F11).</li>
<li><b>Dữ liệu từng bo:</b> EAP đổi dữ liệu máy thành tin nhắn MES (serial, kết quả, mã lỗi) và gửi đi.</li>
<li><b>Track-out:</b> máy báo xong lot; EAP báo MES số lượng đạt / hỏng; MES chuyển lot sang công đoạn tiếp.</li>
<li><b>Bị từ chối:</b> nếu MES nói không (sai công đoạn, lot đang hold), EAP <b>không</b> ra lệnh START và báo lý do cho người vận hành. Đây là interlock.</li>
</ol>

<h2 id="so-voi-demo">So với demo</h2>
<div class="table-wrap"><table>
<thead><tr><th>Luồng thật (SECS/GEM)</th><th>Trong demo (OPC UA)</th></tr></thead>
<tbody>
<tr><td>S6F11 sự kiện + dữ liệu</td><td>Tag <code>Seq</code> đổi (subscription), rồi Read Serial / Result / số đo</td></tr>
<tr><td>S5F1 alarm</td><td>Tag <code>Alarm.Active</code> và <code>Alarm.Message</code></td></tr>
<tr><td>S2F41 START / STOP</td><td>Call <code>Start()</code> / <code>Stop()</code> trên từng máy</td></tr>
<tr><td>Tin nhắn UnitData cho MES</td><td><code>CfxMessage</code> <code>UnitsProcessed</code> qua hàng đợi</td></tr>
<tr><td>MES hold khi chất lượng xấu</td><td>Interlock 3 AOI NG liên tiếp → Stop</td></tr>
<tr><td>Track-in có kiểm tra route / recipe</td><td><b>Chưa có</b></td></tr>
<tr><td>Recipe theo model</td><td><b>Chưa có</b></td></tr>
</tbody></table></div>
'''
    write("nen_tang/04_luong_eap_mes.html", body=body)


def build():
    smt_line(); isa95(); mes(); eap(); luong()
    section_index("nen_tang/nen_tang.html",
                  "<p>Bốn trang về bức tranh lớn trước khi vào chi tiết demo: các tầng của nhà máy, MES làm gì, EAP làm gì, "
                  "và một lot đi qua máy thì EAP và MES nói gì với nhau.</p>")
