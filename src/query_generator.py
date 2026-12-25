
import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


class GeneratedQueries(BaseModel):

    queries: list[str] = Field(
        description="Alternative enterprise search queries"
    )


class QueryGenerator:

    def __init__(self):

        self.llm = ChatGoogleGenerativeAI(
            model=os.environ["GEMINI_MODEL"],
            temperature=0
        )

        self.structured_llm = (
            self.llm.with_structured_output(
                GeneratedQueries
            )
        )

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """
You are an enterprise search query optimizer.

Generate alternative search queries that help
retrieve relevant enterprise documents.

Rules:
1. Preserve the original meaning.
2. Use relevant enterprise terminology.
3. Generate at most 3 alternative queries.
4. Keep each query concise.
5. Do not answer the question.
6. Do not invent company-specific facts.
7. Avoid duplicate queries.
"""
            ),
            (
                "human",
                "Original question: {question}"
            )
        ])

        self.chain = (
            self.prompt | self.structured_llm
        )

    def generate_queries(
        self,
        question: str
    ) -> list[str]:

        try:

            response = self.chain.invoke({
                "question": question
            })

            queries = [question]

            for query in response.queries[:3]:

                query = query.strip()

                if query and query not in queries:
                    queries.append(query)

            return queries

        except Exception as error:

            print(
                f"Query generation failed: {error}"
            )

            return [question]

