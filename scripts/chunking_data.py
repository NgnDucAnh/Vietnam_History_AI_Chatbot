import os
import json
from langchain_text_splitters import RecursiveCharacterTextSplitter

def process_and_chunk_all_txt_files():
    # 1. Cấu hình LangChain Text Splitter
    text_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ".", " "], 
        chunk_size=800,       # Cắt khoảng 800 ký tự mỗi đoạn
        chunk_overlap=150,    # Lấy 150 ký tự cuối đoạn trước bù vào đầu đoạn sau
        length_function=len
    )

    all_chunks = []
    chunk_counter = 0

    # 2. Quét toàn bộ các file .txt trong thư mục hiện tại
    print("Đang quét các file dữ liệu...")
    for filename in os.listdir('.'):
        if filename.endswith('.txt'):
            print(f"Đang xử lý file: {filename}")
            
            with open(filename, 'r', encoding='utf-8') as f:
                document_text = f.read()

            # Bỏ qua file rỗng
            if not document_text.strip():
                print(f"  -> File {filename} trống, bỏ qua.")
                continue

            # 3. Tiến hành cắt văn bản
            chunks = text_splitter.split_text(document_text)
            
            # 4. Lưu lại thông tin Nguồn (Source) cho từng chunk
            for chunk in chunks:
                chunk_counter += 1
                all_chunks.append({
                    "chunk_id": chunk_counter,
                    "source": filename,
                    "text": chunk
                })

    # 5. Lưu toàn bộ kết quả ra một file JSON
    output_file = 'processed_chunks.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=4)

    print("-" * 40)
    print(f"🎉 HOÀN THÀNH! Đã cắt được tổng cộng {chunk_counter} đoạn (chunks).")
    print(f"Toàn bộ dữ liệu đã được lưu gọn gàng vào file: {output_file}")

if __name__ == "__main__":
    process_and_chunk_all_txt_files()