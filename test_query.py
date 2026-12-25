
from src.query_transformer import QueryTransformer

transformer = QueryTransformer()

questions = [
    "Can I WFH twice a week?",
    "Is MFA mandatory?",
    "How many vacation days do I get?",
    "When is my paycheck processed?",
    "How long is my trial period?",
    "What is the IT policy?"
]

for question in questions:

    transformed = transformer.transform(question)

    print("Original:", question)
    print("Transformed:", transformed)
    print("-" * 50)
