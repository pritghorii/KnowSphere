
from src.query_decomposer import QueryDecomposer


decomposer = QueryDecomposer()

question = (
    "How many annual leave days do employees get, "
    "when are salaries processed, "
    "and how often should passwords be changed?"
)

sub_questions = decomposer.decompose(question)

print("Original Question:", question)

print("\nSubquestions:")

for index, query in enumerate(
    sub_questions, start=1
):

    print(f"{index}. {query}")
