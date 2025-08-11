# llm_services.py
import os
from dotenv import load_dotenv
from typing import List
import asyncio

# --- 导入我们自己的模块 ---
from prompt_loader import get_prompt_content
from sqlalchemy.ext.asyncio import AsyncSession
import database as db

load_dotenv()

# 大模型和嵌入/重排模型的客户端
import google.generativeai as genai
from sentence_transformers import SentenceTransformer, CrossEncoder
import chromadb
from openai import AsyncOpenAI

# --- 模块级变量 ---
_gemini_client = None
_deepseek_client = None

class MemoryManager:
    def __init__(self):
        print("正在初始化MemoryManager...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
        print("--> 嵌入模型加载完毕。")
        self.rerank_model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2', device='cpu')
        print("--> Cross-encoder模型加载完毕。")
        self.chroma_client = chromadb.PersistentClient(path=".chroma")
        print("--> 向量数据库客户端初始化完毕。")
        print("MemoryManager初始化完成！")

    def _get_user_collection(self, session_id: str):
        collection_name = f"user_memory_{session_id.replace('-', '_')}" 
        return self.chroma_client.get_or_create_collection(name=collection_name)

    def add_memory(self, session_id: str, text: str):
        collection = self._get_user_collection(session_id)
        vector = self.embedding_model.encode(text).tolist()
        doc_id = f"doc_{collection.count()}"
        collection.add(ids=[doc_id], embeddings=[vector], documents=[text])
        print(f"✅ 向用户【{session_id}】的记忆库中添加了: '{text}'")

    def retrieve(self, session_id: str, query: str, top_k: int = 5) -> List[str]:
        collection = self._get_user_collection(session_id)
        if collection.count() == 0: return []
        query_vector = self.embedding_model.encode(query).tolist()
        results = collection.query(query_embeddings=[query_vector], n_results=top_k)
        retrieved_documents = results['documents'][0]
        print(f"🔍 从用户【{session_id}】的记忆库中召回了 {len(retrieved_documents)} 条记忆: {retrieved_documents}")
        return retrieved_documents

    def rerank(self, query: str, documents: List[str], top_n: int = 3) -> List[str]:
        if not documents: return []
        pairs = [[query, doc] for doc in documents]
        scores = self.rerank_model.predict(pairs)
        scored_docs = sorted(zip(scores, documents), key=lambda x: x[0], reverse=True)
        reranked_docs = [doc for score, doc in scored_docs][:top_n]
        print(f"🔃 重排后，筛选出 {len(reranked_docs)} 条最优记忆: {reranked_docs}")
        return reranked_docs

memory_manager_instance = MemoryManager()

async def get_ai_reply(user_message: str, session_id: str, db_session: AsyncSession) -> str:
    loop = asyncio.get_running_loop()
    
    user_settings = await db.get_user_settings(db_session, session_id)
    persona_id = user_settings.selected_persona_id
    
    retrieved_chunks_task = loop.run_in_executor(
        None, memory_manager_instance.retrieve, session_id, user_message, 5
    )
    persona_task = get_prompt_content(persona_id, prompt_type="personas")
    template_task = get_prompt_content("template-main-integration-v1", prompt_type="templates")
    
    retrieved_chunks, persona_content, main_template = await asyncio.gather(
        retrieved_chunks_task,
        persona_task,
        template_task
    )
    
    if not main_template:
        return "抱歉，我的核心思考模块加载失败了，暂时无法回复您。"
    if not persona_content:
        print(f"警告：加载人格 {persona_id} 失败，使用默认后备人格。")
        persona_content = "你是一个耐心、友善的AI助手。"
        
    reranked_chunks = memory_manager_instance.rerank(user_message, retrieved_chunks, 3)
    
    context = "\n".join(reranked_chunks)
    final_prompt = main_template.replace("{{persona}}", persona_content) \
                                .replace("{{memories}}", context) \
                                .replace("{{query}}", user_message)

    print(f"📝 生成的最终Prompt:\n{final_prompt}")

    active_llm = os.getenv("ACTIVE_LLM", "gemini").lower()
    ai_reply = ""
    if active_llm == "gemini":
        ai_reply = await _get_gemini_reply(final_prompt)
    elif active_llm == "deepseek":
        ai_reply = await _get_deepseek_reply(final_prompt)
    else:
        raise ValueError(f"不支持的大模型: {active_llm}")

    await asyncio.gather(
        loop.run_in_executor(None, memory_manager_instance.add_memory, session_id, user_message),
        loop.run_in_executor(None, memory_manager_instance.add_memory, session_id, ai_reply)
    )

    return ai_reply

async def _get_gemini_reply(prompt: str) -> str:
    global _gemini_client
    if _gemini_client is None:
        print("首次调用，正在初始化Gemini客户端...")
        gemini_api_key = os.getenv("GEMINI_API_KEY")
        if not gemini_api_key: raise ValueError("未找到GEMINI_API_KEY")
        genai.configure(api_key=gemini_api_key)
        _gemini_client = genai.GenerativeModel('gemini-1.5-flash')
        print("Gemini客户端初始化完毕。")
    try:
        response = await _gemini_client.generate_content_async(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"调用Gemini API时发生错误: {e}")
        return "抱歉，我的大脑（Gemini）好像出了一点小问题。"

async def _get_deepseek_reply(prompt: str) -> str:
    global _deepseek_client
    if _deepseek_client is None:
        print("首次调用，正在初始化DeepSeek客户端...")
        deepseek_api_key = os.getenv("DEEPSEEK_API_KEY")
        if not deepseek_api_key: raise ValueError("未找到DEEPSEEK_API_KEY")
        _deepseek_client = AsyncOpenAI(api_key=deepseek_api_key, base_url="https://api.deepseek.com/v1")
        print("DeepSeek客户端初始化完毕。")
    try:
        response = await _deepseek_client.chat.completions.create(
            model="deepseek-chat", messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"调用DeepSeek API时发生错误: {e}")
        return "抱歉，我的大脑（DeepSeek）好像出了一点小问题。"