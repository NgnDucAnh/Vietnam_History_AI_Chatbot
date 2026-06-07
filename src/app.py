import os
import streamlit as st
from dotenv import load_dotenv
from langchain_neo4j import Neo4jGraph, Neo4jVector
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_neo4j.chains.graph_qa.cypher import GraphCypherQAChain
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate

# 1. Nạp biến môi trường ngay lập tức để tránh lỗi kết nối
load_dotenv()

# --- CẤU HÌNH GIAO DIỆN WEB ---
st.set_page_config(
    page_title="Hệ thống học Lịch sử Việt Nam", 
    page_icon="🇻🇳", 
    layout="centered"
)

st.markdown("""
    <style>
    .main {
        background-color: #f5f5f5;
    }
    .stChatMessage {
        border-radius: 15px;
        padding: 10px;
        margin-bottom: 10px;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🇻🇳 Phần mềm học Lịch sử Việt Nam")
st.subheader("Hệ thống Hybrid GraphRAG (Neo4j + AI)")
st.caption("Sinh viên thực hiện: Nguyễn Đức Anh & Trần Minh Tùng - Học viện Công nghệ Bưu chính Viễn thông")

# --- KHỞI TẠO HỆ THỐNG (CÓ CACHE) ---
@st.cache_resource
def init_system():
    # Kết nối Đồ thị
    graph = Neo4jGraph(
        url=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD")
    )
    
    # Khởi tạo Mô hình AI và Embeddings
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, max_retries=1, timeout=20)
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    
    # Kết nối Vector Store (Neo4j)
    vector_store = Neo4jVector.from_existing_index(
        embedding=embeddings,
        url=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD"),
        index_name="chunk_vector",
        text_node_property="text",
    )

    # PROMPT TẠO CYPHER (Khắc phục lỗi cú pháp và logic)
    CYPHER_GENERATION_TEMPLATE = """
    Bạn là một kỹ sư cơ sở dữ liệu Neo4j chuyên về Lịch sử Việt Nam. 
    Nhiệm vụ của bạn là viết câu lệnh Cypher chuẩn xác để truy vấn đồ thị.

    QUY TẮC SINH CODE BẮT BUỘC:
    1. LUÔN dùng nhãn :Entity cho mọi node.
    2. LUÔN dùng cấu trúc đầy đủ: MATCH (n:Entity)-[r]->(m:Entity) 
       TUYỆT ĐỐI KHÔNG dùng cấu trúc thiếu biến r hoặc m.
    3. TÌM KIẾM MỀM: Dùng toLower() và CONTAINS cho cả n.id và m.id.
       Ví dụ: (toLower(n.id) CONTAINS toLower('tên')) OR (toLower(m.id) CONTAINS toLower('tên'))
    4. ALIAS: Luôn dùng dấu nháy ngược (`) cho tên cột. 
       Ví dụ: RETURN n.id AS `Chủ thể`, type(r) AS `Hành động`, m.id AS `Đối tượng`

    SCHEMA: {schema}
    Câu hỏi: {question}
    Cypher Query:"""

    cypher_prompt = PromptTemplate(
        input_variables=["schema", "question"], 
        template=CYPHER_GENERATION_TEMPLATE
    )
    
    # Chuỗi truy vấn đồ thị
    graph_chain = GraphCypherQAChain.from_llm(
        llm=llm, 
        graph=graph, 
        verbose=True, 
        cypher_prompt=cypher_prompt,
        allow_dangerous_requests=True,
        return_direct=True 
    )
    
    return graph_chain, vector_store, llm

try:
    graph_chain, vector_store, final_llm = init_system()
except Exception as e:
    st.error(f"⚠️ Lỗi kết nối hệ thống: {e}")
    st.stop()

# --- XỬ LÝ LỊCH SỬ CHAT ---
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Chào Đức Anh! Tôi đã sẵn sàng cùng bạn khám phá lịch sử qua Đồ thị tri thức. Bạn muốn tìm hiểu về sự kiện hay nhân vật nào?"}
    ]

for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

# --- LUỒNG XỬ LÝ CÂU HỎI ---
user_query = st.chat_input("Nhập câu hỏi lịch sử...")

if user_query:
    st.chat_message("user").write(user_query)
    st.session_state.messages.append({"role": "user", "content": user_query})
    
    with st.chat_message("assistant"):
        with st.spinner("Hệ thống Hybrid RAG đang phân tích dữ liệu..."):
            try:
                # 1. TRUY VẤN VECTOR (Lấy bối cảnh văn bản)
                vector_docs = vector_store.similarity_search(user_query, k=3)
                vector_context = "\n\n".join([f"[Đoạn văn {i+1}]: {doc.page_content}" for i, doc in enumerate(vector_docs)])
                
                # 2. TRUY VẤN ĐỒ THỊ (Lấy logic quan hệ)
                try:
                    graph_res = graph_chain.invoke({"query": user_query})
                    graph_context = str(graph_res['result'])
                except:
                    graph_context = "Không có dữ liệu đồ thị cụ thể cho câu hỏi này."

                # 3. TỔNG HỢP (Prompt Giáo sư Lịch sử)
                final_prompt = ChatPromptTemplate.from_messages([
                    ("system", """Bạn là một Giáo sư Lịch sử Việt Nam uyên bác. 
                    Nhiệm vụ của bạn là trả lời câu hỏi CHỈ DỰA VÀO 2 nguồn tài liệu được cung cấp dưới đây.

                    QUY TẮC TỐI THƯỢNG (CHỐNG RÒ RỈ KIẾN THỨC):
                    1. TUYỆT ĐỐI KHÔNG SỬ DỤNG kiến thức có sẵn của bạn. Chỉ trích xuất thông tin từ 'Dữ liệu Đồ thị' và 'Dữ liệu Văn bản'.
                    2. Nếu thông tin TRỐNG hoặc KHÔNG LIÊN QUAN đến câu hỏi (ví dụ người dùng hỏi về thể thao, giải trí, toán học...), BẮT BUỘC phải trả lời chính xác câu này: "Xin lỗi, dữ liệu lịch sử của tôi chưa có thông tin về vấn đề này."
                    3. Không được tự bịa ra câu trả lời, không đoán mò.
                    
                    YÊU CẦU TRÌNH BÀY (CHỈ ÁP DỤNG NẾU CÓ DỮ LIỆU):
                    - Nếu yêu cầu 'trình bày', 'chi tiết', hãy viết dài, chia đoạn, gạch đầu dòng rõ ràng.
                    - Giọng văn trang trọng, khách quan."""),
                    ("user", """Câu hỏi của sinh viên: {question}
                    
                    --- TÀI LIỆU ĐỒ THỊ ---
                    {graph_context}
                    
                    --- TÀI LIỆU VĂN BẢN VECTOR ---
                    {vector_context}
                    """)
                ])
                
                # Sinh câu trả lời cuối cùng
                response_chain = final_prompt | final_llm
                full_response = response_chain.invoke({
                    "question": user_query,
                    "graph_context": graph_context,
                    "vector_context": vector_context
                }).content
                
                st.write(full_response)
                st.session_state.messages.append({"role": "assistant", "content": full_response})
                
                # HIỂN THỊ DỮ LIỆU THÔ ĐỂ KIỂM CHỨNG (Debug)
                with st.expander("🔍 Nhật ký truy vấn dữ liệu (Dành cho Hội đồng chấm thi)"):
                    tab1, tab2 = st.tabs(["Dữ liệu Đồ thị", "Dữ liệu Vector"])
                    with tab1:
                        st.code(graph_context, language="json")
                    with tab2:
                        st.write(vector_context)

            except Exception as e:
                st.error("Rất tiếc, hệ thống gặp khó khăn khi kết nối. Hãy thử diễn đạt câu hỏi rõ ràng hơn.")
                st.info(f"Chi tiết kỹ thuật: {e}")













# import os
# import streamlit as st
# from dotenv import load_dotenv
# from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
# from langchain_openai import ChatOpenAI
# from langchain_core.prompts import PromptTemplate

# # 1. ÉP HỆ THỐNG TẢI FILE .env NGAY TỪ GIÂY ĐẦU TIÊN
# load_dotenv()

# # --- CẤU HÌNH GIAO DIỆN WEB ---
# st.set_page_config(page_title="Hệ thống học Lịch sử VN", page_icon="🇻🇳", layout="centered")
# st.title("🇻🇳 Chatbot Lịch sử Việt Nam (GraphRAG)")
# st.caption("Đồ án ứng dụng Đồ thị tri thức (Knowledge Graph) và AI để hỏi đáp lịch sử.")

# # --- KẾT NỐI HỆ THỐNG ---
# @st.cache_resource
# def init_system():
#     # Đã bỏ load_dotenv() ở đây vì đã gọi ở trên cùng
    
#     # In thử ra Terminal để chắc chắn web đã đọc được file .env
#     print("URL đang dùng:", os.getenv("NEO4J_URI")) 
    
#     # Kết nối Neo4j
#     graph = Neo4jGraph(
#         url=os.getenv("NEO4J_URI"),
#         username=os.getenv("NEO4J_USERNAME"),
#         password=os.getenv("NEO4J_PASSWORD")
#     )
    
#     # Khởi tạo AI
#     llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    
#     # Prompt thông minh
#     CYPHER_GENERATION_TEMPLATE = """
#     Bạn là một chuyên gia Lịch sử Việt Nam. Nhiệm vụ của bạn là viết câu lệnh Cypher chuẩn xác để truy vấn đồ thị.

#     QUY TẮC CỐT LÕI:
#     1. LUÔN dùng nhãn :Entity cho mọi node.
#     2. TÌM KIẾM MỀM: Dùng hàm toLower() và CONTAINS. Ví dụ thay vì {{name: 'Mỹ'}}, hãy dùng: toLower(n.id) CONTAINS toLower('Mỹ')
#     3. TRUY VẤN QUAN HỆ: Dùng CONTAINS để tìm từ khóa trong tên quan hệ.
#     4. LẤY ĐỦ DỮ LIỆU: Trả về node nguồn, loại quan hệ và node đích.
#     5. SỬ DỤNG DẤU NHÁY NGƯỢC: Luôn dùng dấu ` để bao quanh tên cột.

#     SCHEMA: {schema}
#     Câu hỏi: {question}
#     Cypher Query:"""

#     cypher_prompt = PromptTemplate(
#         input_variables=["schema", "question"], 
#         template=CYPHER_GENERATION_TEMPLATE
#     )
    
#     # Tạo Chain
#     chain = GraphCypherQAChain.from_llm(
#         llm=llm, 
#         graph=graph, 
#         verbose=True, 
#         cypher_prompt=cypher_prompt,
#         allow_dangerous_requests=True 
#     )
#     return chain

# # Khởi tạo hoặc lấy chain từ cache
# try:
#     qa_chain = init_system()
# except Exception as e:
#     st.error(f"Lỗi kết nối cơ sở dữ liệu Neo4j: {e}")
#     st.stop()

# # ... (Giữ nguyên phần code Chat UI từ mục 3 trở đi) ...

# # --- 3. QUẢN LÝ LỊCH SỬ CHAT TRÊN WEB ---
# # Tạo một biến để lưu trữ các tin nhắn trong phiên làm việc
# if "messages" not in st.session_state:
#     st.session_state.messages = [
#         {"role": "assistant", "content": "Chào bạn! Tôi là Chatbot Lịch sử. Bạn muốn hỏi về sự kiện, nhân vật hay âm mưu nào?"}
#     ]

# # Hiển thị các tin nhắn cũ lên màn hình
# for msg in st.session_state.messages:
#     st.chat_message(msg["role"]).write(msg["content"])

# # --- 4. XỬ LÝ KHI NGƯỜI DÙNG NHẬP CÂU HỎI ---
# user_query = st.chat_input("Nhập câu hỏi lịch sử của bạn vào đây...")

# if user_query:
#     # 4.1. In câu hỏi của user lên web và lưu vào lịch sử
#     st.chat_message("user").write(user_query)
#     st.session_state.messages.append({"role": "user", "content": user_query})
    
#     # 4.2. Gọi AI xử lý và hiển thị hiệu ứng "đang gõ..."
#     with st.chat_message("assistant"):
#         with st.spinner("Đang lục lọi trong Đồ thị tri thức Neo4j..."):
#             try:
#                 response = qa_chain.invoke({"query": user_query})
#                 answer = response['result']
#                 st.write(answer)
#                 # Lưu câu trả lời vào lịch sử
#                 st.session_state.messages.append({"role": "assistant", "content": answer})
#             except Exception as e:
#                 st.error("Rất tiếc, tôi chưa tìm thấy thông tin phù hợp trong dữ liệu đồ thị.")
#                 print(f"Lỗi truy vấn: {e}")