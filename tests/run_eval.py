import json
import time

from rag.pipeline import build_index, answer

K = 3


def normalize(text):
    return text.lower().replace("\u2019", "'")


def main():
    build_index()
    questions = json.load(open("tests/eval_questions.json"))

    retrieval_hits = retrieval_total = 0
    answer_hits = answer_total = 0
    guard_hits = guard_total = 0
    times = []

    for q in questions:
        start = time.time()
        reply, sources = answer(q["question"], k=K)
        times.append(time.time() - start)

        found = normalize(q["must_contain"]) in normalize(reply)

        if q["expected_source"] is None:
            guard_total += 1
            guard_hits += found
            label = "GUARD"
        else:
            retrieval_total += 1
            answer_total += 1
            retrieval_hits += q["expected_source"] in sources
            answer_hits += found
            label = "RAG  "

        status = "PASS" if found else "FAIL"
        print(f"[{status}] {label} | {q['question']}")
        if not found:
            print(f"        got: {reply[:150]}")

    print()
    print(f"Recall@{K}:         {retrieval_hits}/{retrieval_total}")
    print(f"Answer accuracy:  {answer_hits}/{answer_total}")
    print(f"Guardrail:        {guard_hits}/{guard_total}")
    print(f"Avg time:         {sum(times) / len(times):.1f}s per question")


if __name__ == "__main__":
    main()