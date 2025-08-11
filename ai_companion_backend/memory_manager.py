# memory_manager.py
import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder
from typing import List, Dict

class MemoryManager:
    def __init__(self):
        """
        初始化MemoryManager。
        这个过程会在服务器启动时执行一次。
        """
        print("正在初始化MemoryManager...")

        # 1. 加载嵌入模型 (用于召回)
        print("--> 正在加载嵌入模型 (用于召回)...")
        # device='cpu' 明确指定使用CPU，避免在没有GPU的机器上报错
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
        print("--> 嵌入模型加载完毕。")

        # 2. 加载Cross-encoder重排模型 (用于重排)
        print("--> 正在加载Cross-encoder模型 (用于重排)...")
        self.rerank_model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2', device='cpu')
        print("--> Cross-encoder模型加载完毕。")

        # 3. 初始化向量数据库ChromaDB
        print("--> 正在初始化向量数据库...")
        self.chroma_client = chromadb.PersistentClient(path=".chroma")
        self.collection = self.chroma_client.get_or_create_collection(name="conversation_memory")
        print("--> 向量数据库初始化完毕。")
        
        print("MemoryManager初始化完成！")

    def add_memory(self, session_id: str, text: str):
        """
        【已实现】接收文本，向量化后存入ChromaDB。
        """
        # 使用嵌入模型将文本转换为向量
        vector = self.embedding_model.encode(text).tolist()
        
        # 为这条记忆创建一个唯一的ID
        doc_id = f"doc_{self.collection.count()}"
        
        # 将向量、原始文本和元数据存入数据库
        self.collection.add(
            ids=[doc_id],
            embeddings=[vector],
            documents=[text],
            metadatas=[{"session_id": session_id}]
        )
        print(f"✅ 记忆已添加: '{text}'")

    def retrieve(self, session_id: str, query: str, top_k: int = 5) -> List[str]:
        """
        【已实现】根据用户问题，从数据库中召回初步相关的记忆片段。
        """
        if self.collection.count() == 0:
            return []
        
        # 将用户问题转换为向量
        query_vector = self.embedding_model.encode(query).tolist()
        
        # 在数据库中进行相似度搜索
        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=top_k,
            # where={"session_id": session_id} # 用于未来支持多用户的过滤
        )
        
        retrieved_documents = results['documents'][0]
        print(f"🔍 召回了 {len(retrieved_documents)} 条初步记忆: {retrieved_documents}")
        return retrieved_documents

    def rerank(self, query: str, documents: List[str], top_n: int = 3) -> List[str]:
        """
        【已实现】使用Cross-encoder对召回的记忆进行重排序，返回最相关的几个。
        """
        if not documents:
            return []

        # 1. 将用户问题和每个召回的文档组合成对
        pairs = [[query, doc] for doc in documents]
        
        # 2. 使用重排模型对所有“对”进行打分
        scores = self.rerank_model.predict(pairs)
        
        # 3. 将分数和文档组合并按分数从高到低排序
        scored_docs = sorted(zip(scores, documents), key=lambda x: x[0], reverse=True)
        
        # 4. 提取分数最高的top_n个文档
        reranked_docs = [doc for score, doc in scored_docs][:top_n]
        print(f" 重排后，筛选出 {len(reranked_docs)} 条最优记忆: {reranked_docs}")
        return reranked_docs

    def generate_prompt(self, query: str, reranked_chunks: List[str]) -> str:
        """
        【已实现】将最优的记忆片段和用户问题组合成最终的Prompt。
        """
        context = "\n".join(reranked_chunks)
        
        prompt = (
            "你是一个AI伴侣，请基于以下你回忆起的、可能相关的历史对话片段，来自然地回答用户当前的问题。\n"
            "---历史对话片段---\n"
            f"{context}\n"
            "---历史对话片段结束---\n\n"
            f"用户当前的问题是: {query}"
        )
        print(f" 生成的最终Prompt:\n{prompt}")
        return prompt

# 在模块加载时，创建MemoryManager的全局单例
print("正在创建MemoryManager单例...")
memory_manager_instance = MemoryManager()
print("MemoryManager单例创建完毕。")