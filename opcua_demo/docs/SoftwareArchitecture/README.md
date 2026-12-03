# SMT Line OPC UA + MES — tài liệu

Một site HTML tĩnh theo template **dark-noir-docs**, cùng kiểu với `E:\tmniosc\notes\philosophy`:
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
