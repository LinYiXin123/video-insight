import re

from bili_server.generate_chain import create_generate_chain


class GraphNodes:
    def __init__(self, llm, retriever):
        self.llm = llm
        self.retriever = retriever
        self.generate_chain = create_generate_chain(llm)

    def is_ranking_question(self, question: str) -> bool:
        normalized = question.lower()
        ranking_signals = ["榜单", "排行", "排名", "top", "播放量", "热度"]
        return any(signal in normalized for signal in ranking_signals)

    def extract_rank_rows(self, documents):
        rows = []
        seen = set()

        for doc in documents:
            text = getattr(doc, "page_content", str(doc))
            title_match = re.search(r"标题:\s*(.+?)\n", text)
            link_match = re.search(r"视频链接:\s*(.+?)\n", text)
            plays_match = re.search(r"播放量:\s*([0-9,]+)", text)
            author_match = re.search(r"作者:\s*(.+?)\n", text)

            if not title_match or not link_match or not plays_match:
                continue

            title = title_match.group(1).strip()
            link = link_match.group(1).strip()
            author = author_match.group(1).strip() if author_match else "未知作者"
            plays_text = plays_match.group(1).replace(",", "").strip()

            try:
                plays_value = int(plays_text)
            except ValueError:
                continue

            dedupe_key = link or title
            if dedupe_key in seen:
                continue

            seen.add(dedupe_key)
            rows.append(
                {
                    "title": title,
                    "link": link,
                    "author": author,
                    "plays": plays_value,
                }
            )

        rows.sort(key=lambda item: item["plays"], reverse=True)
        return rows

    def build_context(self, documents, max_chars_per_doc: int = 900) -> str:
        context_parts = []
        for index, doc in enumerate(documents, start=1):
            text = getattr(doc, "page_content", str(doc)).strip()
            if not text:
                continue
            clipped = text[:max_chars_per_doc]
            context_parts.append(f"参考视频 {index}:\n{clipped}")
        return "\n\n".join(context_parts)

    def get_rank_limit(self, question: str, default_limit: int = 6) -> int:
        top_match = re.search(r"(?:top|前)\s*(\d+)", question, re.I)
        if top_match:
            return max(1, min(int(top_match.group(1)), 15))
        return default_limit

    def build_ranking_markdown(self, question: str, documents) -> str | None:
        rows = self.extract_rank_rows(documents)
        if not rows:
            return None

        limit = min(self.get_rank_limit(question), len(rows))
        selected_rows = rows[:limit]
        lines = [
            "以下是当前检索结果中的播放量榜单：",
            "",
            "| 排名 | 标题 | 作者 | 播放量 | 视频链接 |",
            "| --- | --- | --- | --- | --- |",
        ]

        for index, row in enumerate(selected_rows, start=1):
            safe_title = row["title"].replace("|", " ")
            safe_author = row["author"].replace("|", " ")
            lines.append(
                f"| {index} | {safe_title} | {safe_author} | {row['plays']} | {row['link']} |"
            )

        lines.extend(
            [
                "",
                "说明：榜单仅基于本次检索命中的视频结果整理，未命中的相关视频不会出现在表中。",
            ]
        )
        return "\n".join(lines)

    async def retrieve(self, state):
        """
        根据输入问题检索文档，并将它们添加到图状态中。
        Retrieve documents

        Args:
            state (dict): The current graph state

        Returns:
            state (dict): New key added to state, documents, that contains retrieved documents
        """
        print("---节点：开始检索---")
        question = state["input"]

        # 执行检索
        documents = await self.retriever.get_retriever(keywords=[question], page=1)
        print(f"检索完成，文档数：{len(documents)}")
        return {"documents": documents, "input": question}

    def generate(self, state):
        """
        使用输入问题和检索到的文档生成答案，并将生成添加到图形状态中。
        Generate answer

        Args:
            state (dict): The current graph state

        Returns:
            state (dict): New key added to state, generation, that contains LLM generation
        """
        print("---节点：生成响应---")

        question = state["input"]
        documents = state["documents"]

        # 对明显的榜单类问题直接本地整理结果，减少模型等待时间。
        if self.is_ranking_question(question):
            generation = self.build_ranking_markdown(question, documents)
        else:
            generation = None

        if not generation:
            context = self.build_context(documents)
            generation = self.generate_chain.invoke({"context": context, "input": question})

        print(f"生成响应成功，长度：{len(generation)}")
        return {"documents": documents, "input": question, "generation": generation}
