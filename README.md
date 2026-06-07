# Hệ thống học Lịch sử Việt Nam (GraphRAG)

Một ứng dụng Streamlit kết hợp Neo4j (knowledge graph) và mô hình ngôn ngữ để trả lời câu hỏi lịch sử dựa trên dữ liệu văn bản và đồ thị.

**Yêu cầu**
- Python 3.10+
- Neo4j (phiên bản tương thích, ví dụ Neo4j 5+)
- API key cho dịch vụ LLM (ví dụ OpenAI)

**Cài đặt nhanh**

1. Tạo virtual environment và cài dependencies:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
```

2. Tạo file biến môi trường `.env` tại thư mục gốc và thêm các biến sau (ví dụ):

```
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password
OPENAI_API_KEY=sk-...
```

**Chuẩn bị dữ liệu (tùy chọn)**
- Nếu bạn cần nhập dữ liệu đồ thị hoặc xây dựng chỉ mục vector, dùng các script trong thư mục `scripts/`:

```bash
python scripts/import_to_neo4j.py
python scripts/import_vectors.py
```

Những script trên giả định bạn đã thiết lập `.env` và một database Neo4j đang chạy.

**Chạy ứng dụng**

Để chạy giao diện web (Streamlit):

```bash
streamlit run src/app.py
```

Mặc định Streamlit sẽ mở trang web tại `http://localhost:8501`.

**Cấu trúc chính**
- `src/app.py`: giao diện Streamlit và luồng xử lý chính.
- `src/chatbot.py`: (nếu có) helper cho chatbot.
- `scripts/`: chứa các tiện ích để crawl, tiền xử lý, import dữ liệu và tạo vector index.
- `data/`: chứa dữ liệu thô và các file đã được xử lý.

**Khắc phục sự cố**
- Lỗi kết nối Neo4j: kiểm tra `NEO4J_URI`, username/password và đảm bảo Neo4j đang chạy.
- Lỗi LLM / OpenAI: kiểm tra `OPENAI_API_KEY`, hạn mức tài khoản, và kết nối mạng.
- Thiếu package: đảm bảo đã chạy `pip install -r requirements.txt` trong virtualenv đúng.

**Ghi chú thêm**
- Nếu bạn chạy trên máy chủ hoặc container, hãy cấu hình `NEO4J_URI` tương ứng (bolt+s:// hoặc neo4j+s:// khi dùng kết nối TLS).
- Một số script trong `scripts/` có thể yêu cầu tham số bổ sung — kiểm tra đầu file script để biết chi tiết.

Nếu bạn muốn, tôi có thể bổ sung ví dụ file `.env.template` hoặc tạo script chạy tự động (PowerShell / Bash) để khởi tạo môi trường.
