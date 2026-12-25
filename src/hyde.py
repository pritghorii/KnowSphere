
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()


class HyDEService:

    def __init__(self):

        self.llm = ChatGoogleGenerativeAI(
            model=os.environ["GEMINI_MODEL"],
            temperature=0
        )

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """
Generate a short hypothetical enterprise
document passage relevant to the question.

Rules:
1. Write in the style of an enterprise policy.
2. Use relevant technical terminology.
3. Keep the passage under 100 words.
4. Do not invent specific numbers, dates,
   employee names or company facts.
5. Return only the hypothetical passage.
6. The passage is for retrieval, not factual evidence.
"""
            ),
            (
                "human",
                "Question: {question}"
            )
        ])

        self.chain = (
            self.prompt
            | self.llm
            | StrOutputParser()
        )

    def generate_document(
        self,
        question: str
    ) -> str:

        try:

            document = self.chain.invoke({
                "question": question
            }).strip()

            return document or question

        except Exception as error:

            print(f"HyDE failed: {error}")

            return question
