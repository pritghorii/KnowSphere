
from src.memory import ConversationMemory


memory = ConversationMemory(max_turns=3)

memory.add_turn(
    "How many annual leave days?",
    "18 annual leave days."
)

memory.add_turn(
    "What about sick leave?",
    "10 sick leave days."
)

memory.add_turn(
    "What are office hours?",
    "9 AM to 6 PM."
)

print("Current History:")
print(memory.format_history())

memory.add_turn(
    "What is the probation period?",
    "6 months."
)

print("\nUpdated History:")
print(memory.format_history())

print("\nTotal Turns:", memory.count())
