
from src.pipeline import RAGPipeline
from src.memory import ConversationMemory


def main():

    pipeline = RAGPipeline()

    try:

        memory = ConversationMemory(max_turns=5)

        print("\nKnowSphere Enterprise Assistant")

        print("\nAvailable commands:")
        print("/deep       - Multi-query retrieval")
        print("/decompose  - Query decomposition")
        print("/hyde       - HyDE retrieval")
        print("/followup   - Force history rewriting")
        print("/history    - Show conversation")
        print("/clear      - Clear conversation")
        print("exit        - Exit application")


        while True:

            question = input(
                "\nAsk KnowSphere: "
            ).strip()

            if question.lower() == "exit":
                break

            if not question:
                continue


            if question == "/history":

                print(
                    memory.format_history()
                    or "No conversation history."
                )

                continue


            if question == "/clear":

                memory.clear()

                print("Conversation memory cleared.")

                continue


            mode = "normal"
            force_rewrite = False

            commands = [
                "/deep",
                "/decompose",
                "/hyde",
                "/followup"
            ]

            for command in commands:

                if (
                    question == command
                    or question.startswith(command + " ")
                ):

                    question = question[
                        len(command):
                    ].strip()

                    if command == "/followup":

                        force_rewrite = True

                    else:

                        mode = command[1:]

                    break


            if not question:

                print("Please enter a question.")

                continue


            try:

                response = pipeline.ask(

                    question=question,

                    mode=mode,

                    memory=memory,

                    force_rewrite=force_rewrite
                )

            except Exception as error:

                print(f"Request failed: {error}")

                continue


            print("\nStandalone Question:")
            print(response.standalone_question)

            print("\nTransformed Query:")
            print(response.transformed_query)

            print("\nMode:", response.mode)

            print("\nAnswer:")
            print(response.answer)

            print("\nRetrieved Sources:")

            for source in response.sources:

                print(
                    f"[{source.reference}] "
                    f"{source.file_name}"
                )

                print(
                    f"Retrieval score: "
                    f"{source.retrieval_score:.5f}"
                )

                if source.rerank_score is not None:

                    print(
                        f"Rerank score: "
                        f"{source.rerank_score:.4f}"
                    )

                for matched in source.matched_questions:

                    print(f"Matched: {matched}")

            print(
                f"\nLatency: {response.latency} seconds"
            )


    finally:

        pipeline.close()


if __name__ == "__main__":

    main()
