import re
from collections import Counter
from langchain_core.documents import Document
from bilibili_tools import get_bilibi
from typing import List
from langchain.text_splitter import RecursiveCharacterTextSplitter


class DocumentLoader:
    """
    This class uses the get_docs function to take a Keyword as input, and outputs a list of documents (including metadata).
    """

    def summarize_documents(self, docs: List[Document], limit: int = 2, preview_chars: int = 120) -> str:
        """Build a safe short summary for logs instead of dumping full content."""
        previews = []
        for doc in docs[:limit]:
            preview = doc.page_content.replace("\n", " ")[:preview_chars]
            previews.append(preview)
        return f"count={len(docs)}, previews={previews}"

    async def get_docs(self, keywords: List[str], page: int) -> List[Document]:
        """
        Asynchronously retrieves documents based on specific keywords from the BiliBili API.
        This function utilizes a pipeline to fetch and format video data, returning it as Document objects.

        Args:
        keywords (List[str]): A list of keywords used to query the BiliBili API.
        page (int): The page number in the API request, used for pagination.

        Returns:
            List[Document]: A list of Document objects containing the retrieved content.
        """

        raw_docs = await get_bilibi.bilibili_detail_pipiline(keywords=keywords, page=page)

        docs = [Document(page_content=doc["real_data"]) for doc in raw_docs]

        return docs

    def split_documents(self, docs: List[Document]) -> List[Document]:
        """Split long documents into smaller chunks for lightweight retrieval."""
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=300)
        return text_splitter.split_documents(docs)

    def tokenize(self, text: str) -> List[str]:
        """Tokenize English words and Chinese characters without external APIs."""
        lowered = text.lower()
        english_tokens = re.findall(r"[a-z0-9_]+", lowered)
        chinese_tokens = re.findall(r"[\u4e00-\u9fff]", text)
        return english_tokens + chinese_tokens

    def rank_documents(self, query: str, docs: List[Document], limit: int = 6) -> List[Document]:
        """
        Rank documents with a simple lexical score.
        """
        query_tokens = self.tokenize(query)
        if not query_tokens:
            return docs[:limit]

        query_counter = Counter(query_tokens)
        scored_docs = []
        for index, doc in enumerate(docs):
            content = doc.page_content.lower()
            matched_terms = 0
            weighted_hits = 0

            for token, weight in query_counter.items():
                if token in content:
                    matched_terms += 1
                    weighted_hits += content.count(token) * weight

            scored_docs.append(((matched_terms, weighted_hits, -index), doc))

        ranked_docs = [doc for score, doc in sorted(scored_docs, key=lambda item: item[0], reverse=True) if score[0] > 0]
        if ranked_docs:
            return ranked_docs[:limit]

        return docs[:limit]

    async def get_retriever(self, keywords: List[str], page: int):
        """
        Retrieves documents and returns a retriever based on the documents.

        Args:
            keywords (List[str]): Keywords to search documents.
            page (int): Page number for pagination of results.

        Returns:
            Retriever instance or FAISS vector store.
        """
        print(f"开始实时查询BiliBiliAPI获取数据")
        docs = await self.get_docs(keywords, page)
        print(f"接收到的BiliBili数据摘要：{self.summarize_documents(docs)}")
        print("-------------------------")
        print(f"开始进行文本检索")
        retriever_result = self.rank_documents(query=" ".join(keywords), docs=docs, limit=6)
        print(f"检索结果摘要：{self.summarize_documents(retriever_result)}")
        return retriever_result

