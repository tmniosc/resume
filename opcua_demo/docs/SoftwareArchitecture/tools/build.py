import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import frame
from frame import write, OUT
import p_nt, p_kt, p_sd, p_opc


def index():
    body = '''
<h2 id="tong-quan">Tổng quan</h2>
<p class="lede"><em>Một line SMT giả lập, một EAP / MES thật, nói với nhau bằng OPC UA.</em></p>
<p>Line có tám trạm <strong>Printer → SPI → Mounter → Reflow → AOI → ICT → Programming → FCT</strong>; mỗi bo mang một số serial, được nạp tay (MANUAL) hoặc tự nạp (AUTO), và đi qua từng trạm theo chu kỳ của trạm đó.
<strong>EAP / MES</strong> nhận kết quả từng trạm qua OPC UA, đổi thành tin nhắn kiểu <strong>IPC-CFX</strong>, lưu vào <strong>SQL</strong>
để truy xuất theo bo, tính yield và Pareto lỗi, và dừng line khi AOI báo NG liên tiếp.
Mỗi máy có <strong>OPC UA server riêng</strong> (:4841 - :4848), có thêm một <strong>gateway</strong> (:4840) gom cả 8 máy khi EAP chọn chế độ Gateway; EAP nối thẳng từng máy hoặc qua gateway. Ứng dụng WPF <strong>SmtLine.App</strong> có tab CONNECTIONS gom mọi kết nối (kèm công cụ OPC UA BROWSER của kỹ sư), rồi ba tab theo chuỗi nhà máy: SMT LINE (máy), EAP, MES,
theo dõi mọi phía trong một cửa sổ. Kết nối có mã hóa (SignAndEncrypt) và đăng nhập; server phát event khi có alarm hay thao tác.</p>

<div class="table-wrap"><table>
  <thead><tr><th>Nhánh</th><th>Câu hỏi</th><th>Bên trong</th><th>Số trang</th></tr></thead>
  <tbody>
    <tr><td class="nowrap"><a href="nen_tang/nen_tang.html"><strong>Nền tảng</strong></a></td><td>EAP và MES là gì?</td>
      <td><a href="nen_tang/00_smt_line.html">SMT Line Process</a>, <a href="nen_tang/01_isa95.html">ISA-95 Levels</a>, <a href="nen_tang/02_mes.html">MES</a>, <a href="nen_tang/03_eap.html">EAP</a>,
        <a href="nen_tang/04_luong_eap_mes.html">Track-In / Track-Out Flow</a>.</td><td class="nowrap">5 trang</td></tr>
    <tr><td class="nowrap"><a href="opc_ua/opc_ua.html"><strong>OPC UA</strong></a></td><td>Giao thức hoạt động thế nào?</td>
      <td><a href="opc_ua/01_tong_quan.html">What Is OPC UA</a>, <a href="opc_ua/02_address_space.html">Address Space &amp; Nodes</a>,
        <a href="opc_ua/03_ket_noi.html">Channel &amp; Session</a>, <a href="opc_ua/04_dich_vu.html">Services</a>,
        <a href="opc_ua/05_subscription.html">Subscriptions</a>, <a href="opc_ua/06_bao_mat.html">Security</a>,
        <a href="opc_ua/07_su_kien.html">Events &amp; Alarms</a>, <a href="opc_ua/08_thuc_hanh.html">OPC UA Browser Tab</a>.</td><td class="nowrap">8 trang</td></tr>
    <tr><td class="nowrap"><a href="kien_truc/kien_truc.html"><strong>Kiến trúc</strong></a></td><td>Demo được dựng thế nào?</td>
      <td><a href="kien_truc/01_boi_canh.html">System Context</a>, <a href="kien_truc/03_address_space.html">Servers &amp; Gateway</a>,
        <a href="kien_truc/04_mot_bo.html">Board Flow</a>, <a href="kien_truc/05_pipeline.html">EAP / MES Pipeline</a>, <a href="kien_truc/06_cfx.html">CFX Messages</a>,
        <a href="kien_truc/07_database.html">Database &amp; Reports</a>, <a href="kien_truc/08_giao_dien.html">Four-Tab UI</a>.</td><td class="nowrap">9 trang</td></tr>
    <tr><td class="nowrap"><a href="so_do_lop/so_do_lop.html"><strong>Sơ đồ</strong></a></td><td>Ai giữ ai, ai gọi ai?</td>
      <td><a href="so_do_lop/01_toan_he_thong.html">Class Overview</a>, <a href="so_do_lop/02_mot_bo.html">One Board, End to End</a>,
        <a href="so_do_lop/03_khoi_dong.html">Start &amp; Stop</a>.</td><td class="nowrap">4 trang</td></tr>
  </tbody>
</table></div>

<div class="callout note"><p class="label">Bắt đầu</p>
  <p>Đọc <a href="nen_tang/00_smt_line.html">SMT Line Process</a> rồi đi lần lượt bằng nút <em>Next</em> cuối mỗi trang:
    Nền tảng → OPC UA → Kiến trúc → Sơ đồ. Mở <code>SmtLine.App</code> bên cạnh để đối chiếu.</p></div>

<h2 id="so-lieu">Số liệu</h2>
<div class="table-wrap"><table>
<thead><tr><th>Mục</th><th>Giá trị</th></tr></thead>
<tbody>
<tr><td class="nowrap">Nền tảng</td><td>.NET 10 · WPF (net10.0-windows) · bốn class library net10.0</td></tr>
<tr><td class="nowrap">Mã nguồn</td><td>khoảng 4.700 dòng C# + XAML trong 5 project</td></tr>
<tr><td class="nowrap">Thư viện</td><td>OPC Foundation .NET Standard 1.5.374.126 (Server, Client) · Microsoft.Data.Sqlite 11.0.0</td></tr>
<tr><td class="nowrap">Server</td><td>8 server máy <code>opc.tcp://localhost:4841/Printer</code> … <code>:4848/FCT</code> (namespace <code>urn:tng:smtline</code>) · gateway <code>:4840/SmtLine</code> khi EAP chọn Gateway (<code>urn:tng:smtline:gateway</code>) · mỗi server None và SignAndEncrypt (Basic256Sha256) · anonymous đọc, <code>operator</code> ghi và gọi</td></tr>
<tr><td class="nowrap">Address space</td><td>Mỗi máy: Status, Recipe, SerialNumber, Result, số đo, Seq, Alarm Active / Message · 4 method (LoadRecipe có tham số vào / ra) · event; Printer thêm TaktTime, FCT thêm Counter OK / NG · gateway gom thành <code>Line1/&lt;máy&gt;</code> + Online</td></tr>
<tr><td class="nowrap">Nhịp</td><td>Timer mô phỏng 250 ms · chu kỳ máy 1.0 - 3.0 s · nạp tự động 1.0 - 5.0 s · sampling 100 ms · publishing 200 ms · keep-alive 1 s · nối lại mỗi 3 s</td></tr>
<tr><td class="nowrap">EAP / MES</td><td>Direct (8 session) hoặc Gateway (1 session) · 2 hàng đợi, 2 worker · SQLite 2 bảng · tin nhắn CFX dạng JSON · auto reset alarm 3 s · interlock 3 NG liên tiếp</td></tr>
</tbody>
</table></div>

<h2 id="trang-thai">Trạng thái</h2>
<p>Đã chạy trọn vẹn trên một máy: 8 server máy, gateway, EAP ở cả hai chế độ Direct và Gateway, subscription, Write / Call, alarm và tự reset,
database và báo cáo; kết nối SignAndEncrypt với user operator, anonymous bị từ chối ghi / gọi (<code>BadUserAccessDenied</code>), event, LoadRecipe, tab con OPC UA BROWSER. Stop Server dừng 9 server trong khoảng 25 ms, cửa sổ không bị đứng.
Đã thử tắt server của một máy: Direct thì link của máy đó đứt rồi tự nối lại; Gateway thì gateway báo <code>BadNoCommunication</code> và event "unreachable".
Lần chạy console 60 s: 54 bo, yield 90.7 %. <strong>Chưa kiểm chứng interlock</strong> (cần 3 NG liên tiếp) và chưa thử client ở máy khác.
Xem <a href="kien_truc/09_gioi_han.html">Limits &amp; Open Work</a>.</p>
<div class="callout warn"><p class="label">Khi mã nguồn đổi</p>
<p>Tài liệu bám sát mã nguồn và lệch đi một cách lặng lẽ: quy tắc trạm (<code>SmtLine.Server/LineSimulator.cs</code>), tên node (<code>StationNodeManager.cs</code>, <code>SmtLine.Gateway/GatewayNodeManager.cs</code>),
thông số subscription và luật MES (<code>Mes.Client/MesClient.cs</code>), schema và SQL (<code>Mes.Client/MesDatabase.cs</code>).
Sửa nội dung ở <code>tools/p_*.py</code>, menu ở <code>tools/sections.py</code>, rồi chạy <code>python tools/build.py</code>.</p></div>
'''
    write("index.html", body=body, facts=[("Trang", 26)])


README = '''# SMT Line OPC UA + MES — tài liệu

Một site HTML tĩnh theo template **dark-noir-docs**, cùng kiểu với `E:\\tmniosc\\notes\\philosophy`:
mở **`index.html`** bằng trình duyệt (double-click), không cần server, không cần mạng.
Mục lục dạng cây bên trái (CONTENTS), mục lục của trang bên phải, nút Previous / Next cuối trang.

| Đường dẫn | Nội dung |
|------|----------|
| `index.html` | Trang chủ: bốn nhánh, số liệu, trạng thái |
| `nen_tang/` | 5 trang: SMT Line Process, ISA-95 Levels, MES, EAP, Track-In / Track-Out Flow |
| `opc_ua/` | 8 trang: What Is OPC UA, Address Space & Nodes, Channel & Session, Services, Subscriptions, Security, Events & Alarms, OPC UA Browser Tab (giao thức và mã giả) |
| `kien_truc/` | 9 trang: System Context, Layers & File Map, Address Space, Board Flow, EAP / MES Pipeline, CFX Messages, Database & Reports, Four-Tab UI, Limits & Open Work |
| `so_do_lop/` | 4 trang: Reading the Drawings, Class Overview, One Board End to End, Start & Stop (SVG, không dùng Mermaid) |
| `assets/` | `noir.css` + `noir.js` (bản của site philosophy), `site.css` (dl.kv, thụt lề mục lục), `arch.css` (màu cho SVG), `diagram-view.js`, `site.js` (sinh ra), `fonts/`, `img/` |
| `tools/` | bộ sinh site: `sections.py` (tiêu đề, cây, liên kết), `frame.py` (khung trang), `p_*.py` (nội dung), `build.py` |

## Quy ước (theo site philosophy)

- Tiêu đề trang (h1, mục lục) tiếng Anh; dòng tóm tắt và nội dung tiếng Việt; chữ trong hình tiếng Anh.
- Mỗi trang mở đầu bằng khối **Thuộc / Trang con / Liên quan** (`dl.kv`), sinh từ `sections.py`.
- Đầu trang có chip **Updated**; đổi ngày ở `UPDATED` trong `sections.py`.
- Sửa nội dung ở `tools/p_*.py` rồi chạy `python tools/build.py`; sửa thẳng file HTML thì lần dựng sau mất.
'''

if __name__ == "__main__":
    frame.write_site_js()
    p_nt.build(); p_opc.build(); p_kt.build(); p_sd.build()
    index()
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(README)
    print("ok")
