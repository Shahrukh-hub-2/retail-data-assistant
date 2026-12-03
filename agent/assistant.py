import ollama

from agent.sql_tool import CHAT_MODEL, ask_sales, is_write_request
from rag.pipeline import answer as policy_answer, build_index


def route(question):
    prompt = (
        "Classify the customer question with ONE word.\n"
        "policy = store rules: returns, refunds, delivery, loyalty points, "
        "damaged items, store hours.\n"
        "sales = numbers from the sales database: revenue, quantity sold, "
        "best products, stores, categories, dates.\n"
        "Reply with only one word: policy or sales.\n\n"
        f"Question: {question}"
    )
    reply = ollama.chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0},
    )
    word = reply["message"]["content"].strip().lower()
    return "sales" if "sales" in word else "policy"


def main():
    build_index()
    question = input("Ask the Desert Mart assistant: ")

    if is_write_request(question):
        print("\nRefused: I can only read data, not change it.")
        return

    tool = route(question)
    print(f"\n[Agent chose: {tool.upper()} tool]")

    if tool == "policy":
        text, sources = policy_answer(question)
        print("\n" + text)
        print("Sources:", sources)
    else:
        ask_sales(question)


if __name__ == "__main__":
    main()