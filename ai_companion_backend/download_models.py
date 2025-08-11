from sentence_transformers import SentenceTransformer, CrossEncoder
print("--- 开始下载所需模型到本地缓存 ---")

print("1. 正在下载嵌入模型: all-MiniLM-L6-v2...")
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
print("   下载完成！")

print("2. 正在下载重排模型: ms-marco-MiniLM-L-6-v2...")
CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
print("   下载完成！")

print("\n所有模型已成功下载到你的本地Hugging Face缓存中。")
print(r"下一步：请去 C:\Users\y1509\.cache\ 文件夹，找到huggingface文件夹并压缩它。")