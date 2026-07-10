import os, asyncio, json
import requests
from ragas import evaluate, SingleTurnSample, EvaluationDataset
from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall
from ragas.run_config import RunConfig
from langchain_openai import ChatOpenAI

ak = os.getenv("OPENAI_API_KEY")
oai_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=ak)


def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def print_eval_res(eval_result):
    scores = eval_result.scores
    header = " | Q | " + " | ".join(scores[0].keys()) + " | "
    print(header)
    for i, score in enumerate(scores):
        vals = " | ".join(f"{v:.3f}" for v in score.values())
        print(f" | {i+1} | {vals} | ")
    res = eval_result.to_pandas()
    means = res.mean(numeric_only=True).to_dict()
    print("\nAverages:")
    for k, v in means.items():
        print(f"  {k}: {v:.3f}")


async def evaluate_rag_system(test_path="seed/qna_test.json"):
    test_data = load_jsonl(test_path)
    results = []

    for item in test_data:
        q = item["question"]
        ref = item["answer"]
        res = requests.post("http://localhost:8000/search", json={"query": q}).json()
        answer, contexts = res["answer"], res["contexts"]
        results.append(SingleTurnSample(user_input=q, response=answer, retrieved_contexts=contexts, reference=ref))

    ds = EvaluationDataset(results)
    metrics = [faithfulness, answer_relevancy, context_precision, context_recall]
    eval_result = evaluate(ds, metrics=metrics, llm=oai_llm, run_config=RunConfig(max_workers=16, timeout=75))

    print("RAGAS Evaluation:")
    print_eval_res(eval_result)

if __name__ == "__main__":
    asyncio.run(evaluate_rag_system())
