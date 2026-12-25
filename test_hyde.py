
from src.hyde import HyDEService


hyde_service = HyDEService()

question = "What happens when I join the company?"

document = hyde_service.generate_document(
    question
)

print("Original Question:", question)

print("\nHypothetical Document:")

print(document)
