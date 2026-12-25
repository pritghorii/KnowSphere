
import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


class DecomposedQueries(BaseModel):

    sub_questions: list[str] = Field(
        description="Independent search questions"
    )


class QueryDecomposer:

    def __init__(self):

        self.llm = ChatGoogleGenerativeAI(
            model=os.environ["GEMINI_MODEL"],
            temperature=0
        )

        self.structured_llm = (
            self.llm.with_structured_output(
                DecomposedQueries
            )
        )

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """
You are an enterprise query decomposition system.

Break complex questions into independent
searchable subquestions.

Rules:
1. Generate at most 4 subquestions.
2. Preserve every important part of the question.
3. Each subquestion must be understandable alone.
4. Do not answer the questions.
5. Do not invent company-specific information.
6. If the question is simple, return it unchanged.
"""
            ),
            (
                "human",
                "Question: {question}"
            )
        ])

        self.chain = (
            self.prompt | self.structured_llm
        )

    def decompose(
        self,
        question: str
    ) -> list[str]:

        try:

            response = self.chain.invoke({
                "question": question
            })

            questions = [
                q.strip()
                for q in response.sub_questions[:4]
                if q.strip()
            ]

            questions = list(
                dict.fromkeys(questions)
            )

            return questions or [question]

        except Exception as error:

            print(
                f"Decomposition failed: {error}"
            )

            return [question]

