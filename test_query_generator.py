
from src.query_generator import QueryGenerator


generator = QueryGenerator()

question = "What benefits do I get when taking time off?"

queries = generator.generate_queries(question)

print("\nOriginal Question:", question)

print("\nSearch Queries:")

for index, query in enumerate(queries, start=1):

    print(f"{index}. {query}")
