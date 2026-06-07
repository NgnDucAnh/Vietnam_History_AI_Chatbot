import os

from dotenv import load_dotenv

from langchain_community.graphs import Neo4jGraph

from langchain_openai import ChatOpenAI

from langchain_community.chains.graph_qa.cypher import GraphCypherQAChain
from langchain_core.prompts import PromptTemplate

# 1. Tải bí mật từ file .env
load_dotenv()

print("⏳ Đang đánh thức Chatbot và kết nối với Đồ thị Neo4j (Phiên bản mới)...")

# 2. Kết nối trực tiếp vào Neo4j (Dùng Neo4jGraph từ langchain_neo4j)
try:
    graph = Neo4jGraph(
        url=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD")
    )
except Exception as e:
    print(f"❌ Lỗi kết nối Neo4j: {e}")
    exit()

# 3. Cấu hình Prompt Template để AI thông minh và viết Cypher chuẩn
# 3. Cấu hình Prompt Template để AI thông minh và viết Cypher chuẩn
CYPHER_GENERATION_TEMPLATE = """
Bạn là một chuyên gia Lịch sử Việt Nam. Nhiệm vụ của bạn là viết câu lệnh Cypher chuẩn xác để truy vấn đồ thị.

QUY TẮC CỐT LÕI:
1. LUÔN dùng nhãn :Entity cho mọi node.
2. TÌM KIẾM MỀM (Fuzzy Search): Vì tên gọi có thể lệch hoa thường, hãy dùng hàm toLower() và CONTAINS.
   Ví dụ: Thay vì {{name: 'Mỹ'}}, hãy dùng: toLower(n.id) CONTAINS toLower('Mỹ')
3. TRUY VẤN QUAN HỆ: Nếu người dùng hỏi về "Âm mưu", hãy tìm các quan hệ (relationships) mà tên của nó chứa chữ "ÂM_MƯU".
4. LẤY CẢ TÊN QUAN HỆ: Khi trả về kết quả, hãy lấy cả tên của node nguồn, node đích và LOẠI QUAN HỆ để AI có đủ dữ liệu tóm tắt.
5. SỬ DỤNG DẤU NHÁY NGƯỢC: Luôn dùng dấu ` để bao quanh tên cột (alias).

SCHEMA: {schema}

VÍ DỤ TỐT:
Câu hỏi: "Mỹ có âm mưu gì?"
Cypher: MATCH (n:Entity)-[r]->(m:Entity) WHERE toLower(n.id) CONTAINS 'mỹ' AND type(r) CONTAINS 'ÂM_MƯU' RETURN n.id AS `Chủ thể`, type(r) AS `Hành động`, m.id AS `Đối tượng`

Câu hỏi: {question}
Cypher Query:"""

CYPHER_PROMPT = PromptTemplate(
    input_variables=["schema", "question"], 
    template=CYPHER_GENERATION_TEMPLATE
)

# 4. Khởi tạo "Bộ não" ChatGPT
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# 5. Tạo chuỗi GraphRAG (KẾT HỢP AI VÀ ĐỒ THỊ)
chain = GraphCypherQAChain.from_llm(
    llm=llm, 
    graph=graph, 
    verbose=True, 
    cypher_prompt=CYPHER_PROMPT, # Sử dụng template thông minh đã tạo ở trên
    allow_dangerous_requests=True 
)

print("\n✅ KẾT NỐI THÀNH CÔNG!")
print("="*60)
print("🤖 PHẦN MỀM HỌC LỊCH SỬ VIỆT NAM - CHATBOT ĐÃ SẴN SÀNG")
print("="*60)

# 6. Vòng lặp giao tiếp
while True:
    question = input("\n🧑 Sinh viên: ")
    if question.lower() in ['thoat', 'exit', 'quit']:
        print("Tạm biệt! Chúc bạn làm đồ án điểm cao!")
        break
    
    if not question.strip():
        continue
        
    try:
        print("🤖 Chatbot đang tra cứu đồ thị tri thức...")
        response = chain.invoke({"query": question})
        print(f"\n🤖 Chatbot: {response['result']}")
    except Exception as e:
        print(f"\n❌ Hệ thống gặp lỗi truy vấn: {e}")