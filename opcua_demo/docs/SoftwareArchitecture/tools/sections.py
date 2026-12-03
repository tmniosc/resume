"""The site map, the page titles and the cross-links, in the Philosophy notes style:
a home page, four branch hubs (Vietnamese names), pages with English titles and a
Vietnamese summary. assets/site.js is generated from this file."""

SITE = "SMT Line OPC UA + MES"
UPDATED = "2026-11-23"

# path -> (English title, Vietnamese summary)
PAGES = {
    "index.html": (SITE, "Demo một line SMT mở dữ liệu bằng OPC UA, và một EAP / MES nhận dữ liệu đó để truy xuất từng bo, tính yield bằng SQL và chặn line khi chất lượng xấu."),

    "nen_tang/nen_tang.html": ("Nền tảng", "EAP và MES là gì, nằm ở đâu trong nhà máy, làm việc với nhau thế nào. Đọc trước phần Kiến trúc."),
    "nen_tang/00_smt_line.html": ("SMT Line Process", "Các công đoạn của một line SMT, từ in kem hàn tới test chức năng: mỗi công đoạn làm gì, kiểm tra gì."),
    "nen_tang/01_isa95.html": ("ISA-95 Levels", "Các tầng tự động hóa trong nhà máy: cảm biến, PLC, SCADA, MES, ERP; EAP đứng giữa máy và MES."),
    "nen_tang/02_mes.html": ("MES", "Hệ thống điều hành sản xuất: lot, route, track-in / track-out, truy xuất, chất lượng, OEE."),
    "nen_tang/03_eap.html": ("EAP", "Phần mềm nối máy với MES: kết nối, thu thập dữ liệu, điều khiển từ xa, interlock, lưu tạm khi mất mạng."),
    "nen_tang/04_luong_eap_mes.html": ("Track-In / Track-Out Flow", "Một lot đi qua một máy: máy, EAP và MES hỏi đáp thế nào, với SECS/GEM và với demo này."),

    "opc_ua/opc_ua.html": ("OPC UA", "OPC UA nhìn như một giao thức: tầng, node, kết nối, dịch vụ, subscription, bảo mật, event; mã giả, không mã nguồn."),
    "opc_ua/01_tong_quan.html": ("What Is OPC UA", "Giao thức tầng ứng dụng chạy trên nhiều tầng vận chuyển; client / server và PubSub; so với OPC Classic, Modbus, SECS/GEM."),
    "opc_ua/02_address_space.html": ("Address Space & Nodes", "Tám loại node, NodeId và namespace, attribute, reference, và cây node của demo."),
    "opc_ua/03_ket_noi.html": ("Channel & Session", "Endpoint, kênh an toàn, session: trình tự bắt tay, khung tin trên dây, nối lại khi mất mạng."),
    "opc_ua/04_dich_vu.html": ("Services", "Request / response, các nhóm dịch vụ, Browse, Read, Write, Call có tham số, và bảng StatusCode."),
    "opc_ua/05_subscription.html": ("Subscriptions", "Subscription và MonitoredItem, Publish thật ra là gì, sampling và queue, deadband, mẫu trigger-rồi-đọc."),
    "opc_ua/06_bao_mat.html": ("Security", "Chứng chỉ ứng dụng, security mode và policy, user token, quyền theo user, và bảo mật trong demo."),
    "opc_ua/07_su_kien.html": ("Events & Alarms", "Event khác data change thế nào, EventFilter, severity, Alarms & Conditions."),
    "opc_ua/08_thuc_hanh.html": ("OPC UA Browser Tab", "Tab con OPC UA BROWSER của demo và mười bài tập: máy, gateway, quyền, mất liên lạc."),

    "kien_truc/kien_truc.html": ("Kiến trúc", "Demo được dựng thế nào: các phần, dữ liệu đi đâu, luồng nào làm gì."),
    "kien_truc/01_boi_canh.html": ("System Context", "Bối cảnh hệ thống: một tiến trình WPF chứa 8 server máy, gateway và EAP / MES, nói với nhau qua opc.tcp."),
    "kien_truc/02_phan_tang.html": ("Layers & File Map", "Phân tầng và bản đồ file: năm project, mỗi file làm gì, quy tắc giữ các tầng sạch."),
    "kien_truc/03_address_space.html": ("Servers & Gateway", "Mỗi máy một OPC UA server, gateway khi EAP chọn chế độ Gateway, hai cách EAP nối máy (Direct / Gateway), cây node của máy và của gateway, vì sao có Seq."),
    "kien_truc/04_mot_bo.html": ("Board Flow", "Một bo đi qua line: takt, tám trạm, quy tắc đạt, lỗi giả lập và alarm reflow."),
    "kien_truc/05_pipeline.html": ("EAP / MES Pipeline", "Hai hàng đợi, ba luồng: trigger, đọc dữ liệu, tin nhắn CFX, database và luật MES."),
    "kien_truc/06_cfx.html": ("CFX Messages", "Tin nhắn kiểu IPC-CFX mà EAP gửi cho MES: các trường, ví dụ một bo, và CFX thật khác gì."),
    "kien_truc/07_database.html": ("Database & Reports", "Schema SQLite, ghi trong transaction, các câu SQL cho yield, Pareto và truy xuất."),
    "kien_truc/08_giao_dien.html": ("Four-Tab UI", "CONNECTIONS gom mọi kết nối (kèm OPC UA BROWSER), rồi SMT LINE, EAP, MES theo chuỗi nhà máy; mỗi vùng hiện gì, lấy dữ liệu từ đâu."),
    "kien_truc/09_gioi_han.html": ("Limits & Open Work", "Demo khác hệ thống thật ở đâu, điều gì chưa kiểm chứng, hướng mở rộng."),


    "so_do_lop/so_do_lop.html": ("Sơ đồ", "Sơ đồ lớp và sơ đồ tuần tự, vẽ bằng SVG, chữ trong hình tiếng Anh."),
    "so_do_lop/00_cach_doc.html": ("Reading the Drawings", "Cách đọc sơ đồ: các ký hiệu quan hệ lớp và mũi tên tuần tự."),
    "so_do_lop/01_toan_he_thong.html": ("Class Overview", "Toàn hệ thống: các lớp chính và quan hệ giữa chúng, OPC UA là đường nối duy nhất giữa hai phía."),
    "so_do_lop/02_mot_bo.html": ("One Board, End to End", "Một kết quả AOI đi từ trạm giả lập tới màn hình MES."),
    "so_do_lop/03_khoi_dong.html": ("Start & Stop", "Thứ tự khởi động và dừng của server, session, hàng đợi và worker."),
}

# branch hub -> children, in reading order
TREE = [
    ("nen_tang/nen_tang.html", [
        "nen_tang/00_smt_line.html", "nen_tang/01_isa95.html", "nen_tang/02_mes.html", "nen_tang/03_eap.html", "nen_tang/04_luong_eap_mes.html"]),
    ("opc_ua/opc_ua.html", [
        "opc_ua/01_tong_quan.html", "opc_ua/02_address_space.html", "opc_ua/03_ket_noi.html", "opc_ua/04_dich_vu.html",
        "opc_ua/05_subscription.html", "opc_ua/06_bao_mat.html", "opc_ua/07_su_kien.html", "opc_ua/08_thuc_hanh.html"]),
    ("kien_truc/kien_truc.html", [
        "kien_truc/01_boi_canh.html", "kien_truc/02_phan_tang.html", "kien_truc/03_address_space.html",
        "kien_truc/04_mot_bo.html", "kien_truc/05_pipeline.html", "kien_truc/06_cfx.html", "kien_truc/07_database.html",
        "kien_truc/08_giao_dien.html", "kien_truc/09_gioi_han.html"]),
    ("so_do_lop/so_do_lop.html", [
        "so_do_lop/00_cach_doc.html", "so_do_lop/01_toan_he_thong.html",
        "so_do_lop/02_mot_bo.html", "so_do_lop/03_khoi_dong.html"]),
]

# page -> pages it is related to (shown as "Liên quan" in the kv block)
RELATED = {
    "nen_tang/00_smt_line.html": ["nen_tang/02_mes.html", "kien_truc/04_mot_bo.html"],
    "nen_tang/01_isa95.html": ["nen_tang/02_mes.html", "nen_tang/03_eap.html"],
    "nen_tang/02_mes.html": ["nen_tang/03_eap.html", "kien_truc/07_database.html"],
    "nen_tang/03_eap.html": ["nen_tang/04_luong_eap_mes.html", "kien_truc/05_pipeline.html", "kien_truc/06_cfx.html"],
    "nen_tang/04_luong_eap_mes.html": ["nen_tang/03_eap.html", "so_do_lop/02_mot_bo.html"],
    "kien_truc/01_boi_canh.html": ["nen_tang/03_eap.html", "kien_truc/08_giao_dien.html", "so_do_lop/01_toan_he_thong.html"],
    "kien_truc/02_phan_tang.html": ["so_do_lop/01_toan_he_thong.html"],
    "kien_truc/03_address_space.html": ["opc_ua/02_address_space.html", "kien_truc/04_mot_bo.html"],
    "kien_truc/04_mot_bo.html": ["kien_truc/03_address_space.html", "so_do_lop/02_mot_bo.html"],
    "kien_truc/05_pipeline.html": ["opc_ua/05_subscription.html", "kien_truc/06_cfx.html", "so_do_lop/02_mot_bo.html"],
    "kien_truc/07_database.html": ["kien_truc/05_pipeline.html"],
    "kien_truc/08_giao_dien.html": ["kien_truc/01_boi_canh.html", "opc_ua/08_thuc_hanh.html"],
    "kien_truc/09_gioi_han.html": ["kien_truc/06_cfx.html", "kien_truc/07_database.html"],
    "opc_ua/01_tong_quan.html": ["nen_tang/03_eap.html", "opc_ua/03_ket_noi.html"],
    "opc_ua/02_address_space.html": ["kien_truc/03_address_space.html", "opc_ua/04_dich_vu.html"],
    "opc_ua/03_ket_noi.html": ["opc_ua/06_bao_mat.html", "so_do_lop/03_khoi_dong.html"],
    "opc_ua/04_dich_vu.html": ["opc_ua/02_address_space.html", "opc_ua/08_thuc_hanh.html"],
    "opc_ua/05_subscription.html": ["kien_truc/05_pipeline.html", "so_do_lop/02_mot_bo.html"],
    "opc_ua/06_bao_mat.html": ["opc_ua/03_ket_noi.html", "kien_truc/09_gioi_han.html"],
    "opc_ua/07_su_kien.html": ["opc_ua/05_subscription.html", "kien_truc/04_mot_bo.html"],
    "opc_ua/08_thuc_hanh.html": ["kien_truc/08_giao_dien.html"],
    "kien_truc/06_cfx.html": ["kien_truc/05_pipeline.html", "kien_truc/07_database.html"],
    "so_do_lop/01_toan_he_thong.html": ["kien_truc/02_phan_tang.html"],
    "so_do_lop/02_mot_bo.html": ["kien_truc/05_pipeline.html"],
    "so_do_lop/03_khoi_dong.html": ["kien_truc/05_pipeline.html#dung"],
}


def parent_of(path):
    for hub, children in TREE:
        if path in children:
            return hub
    return "index.html" if path != "index.html" else None


def children_of(path):
    if path == "index.html":
        return [hub for hub, _ in TREE]
    for hub, children in TREE:
        if hub == path:
            return children
    return []
