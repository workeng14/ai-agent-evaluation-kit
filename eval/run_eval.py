# Evaluation script
import json
import sys
import time
import logging
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent_graph import create_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def llm_judge_evaluate(question: str, answer: str, sources: list, sql_query: str = "", sql_valid: bool = None, llm_client=None) -> dict:
    if llm_client is None:
        from src.agent_graph import create_agent
        agent, _ = create_agent()
        llm_client = agent.llm_client
    
    judge_prompt = f"""You are an evaluation judge for a financial RAG system. Evaluate the answer quality.

Question: {question}

Answer: {answer}

Sources: {len(sources)} source(s) retrieved
SQL Query: {sql_query if sql_query else 'N/A'}
SQL Valid: {sql_valid if sql_valid is not None else 'N/A'}

Evaluate and provide scores (0.0 to 1.0) for:
1. Context Precision: Did the retrieved sources contain relevant information for the question? (0.0 = no relevant sources, 1.0 = highly relevant)
2. Faithfulness: Does the answer only use information from the provided sources/SQL results? (0.0 = hallucinated, 1.0 = fully grounded)

Respond in JSON format:
{{"context_precision": 0.0-1.0, "faithfulness": 0.0-1.0, "reasoning": "brief explanation"}}
"""
    
    try:
        response = llm_client.generate(judge_prompt, max_tokens=200)
        import json
        import re
        
        json_match = re.search(r'\{[^}]+\}', response, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group(0))
            return {
                "context_precision": float(result.get("context_precision", 0.5)),
                "faithfulness": float(result.get("faithfulness", 0.5)),
                "reasoning": result.get("reasoning", "")
            }
    except Exception as e:
        logger.warning(f"LLM judge evaluation failed: {e}, using fallback")
    
    if not sources:
        return {"context_precision": 0.0, "faithfulness": 0.3, "reasoning": "No sources provided"}
    
    answer_lower = answer.lower()
    if any(flag in answer_lower for flag in ["i don't know", "i cannot", "error", "failed"]):
        return {"context_precision": 0.3, "faithfulness": 0.3, "reasoning": "Answer contains error indicators"}
    
    source_companies = {s.get("company", "") for s in sources if s.get("type") == "pdf"}
    context_score = 0.5
    for company in source_companies:
        if company.lower() in answer_lower:
            context_score += 0.3
            break
    
    faithfulness_score = 0.5
    if sources and len(answer) > 50:
        faithfulness_score = 0.8
    
    return {
        "context_precision": min(1.0, context_score),
        "faithfulness": faithfulness_score,
        "reasoning": "Fallback rule-based evaluation"
    }


def run_evaluation():
    print("Starting Evaluation Run...")
    
    dataset_path = Path(__file__).parent.parent / "golden_dataset.json"
    with open(dataset_path, 'r', encoding='utf-8') as f:
        dataset = json.load(f)
    
    print("Initializing agent...")
    agent, _ = create_agent()
    llm_client = agent.llm_client
    
    results = []
    for item in dataset:
        q_id = item['id']
        question = item['question']
        category = item['category']
        
        print(f"\nProcessing Q{q_id}: {question[:60]}...")
        
        start_time = time.time()
        try:
            response = agent.invoke(question, stream=False)
            success = True
            answer = response.get("answer", "")
            route = response.get("route", "")
            sources = response.get("sources", [])
            sql_query = response.get("sql_query", "")
            sql_valid = response.get("sql_valid", None)
        except Exception as e:
            logger.error(f"Error processing Q{q_id}: {e}")
            answer = f"ERROR: {str(e)}"
            route = "ERROR"
            sources = []
            sql_query = ""
            sql_valid = False
            success = False
        
        duration = time.time() - start_time
        
        judge_result = llm_judge_evaluate(question, answer, sources, sql_query, sql_valid, llm_client)
        context_precision = judge_result.get("context_precision", 0.5)
        faithfulness = judge_result.get("faithfulness", 0.5)
        judge_reasoning = judge_result.get("reasoning", "")
        
        results.append({
            "id": q_id,
            "category": category,
            "question": question,
            "route": route,
            "answer": answer,
            "sources": json.dumps(sources),
            "sql_query": sql_query if sql_query else "",
            "sql_valid": sql_valid if sql_valid is not None else "",
            "context_precision": round(context_precision, 2),
            "faithfulness": round(faithfulness, 2),
            "judge_reasoning": judge_reasoning,
            "duration_sec": round(duration, 2),
            "error": not success
        })
    
    df = pd.DataFrame(results)
    output_path = Path(__file__).parent.parent / "eval_results.csv"
    df.to_csv(output_path, index=False)
    
    print(f"\nEvaluation Complete. Results saved to {output_path}")
    print("\nSummary:")
    print(df[['id', 'category', 'route', 'sql_valid', 'context_precision', 'faithfulness', 'duration_sec']].to_string())
    print(f"\nAverage Context Precision: {df['context_precision'].mean():.2f}")
    print(f"Average Faithfulness: {df['faithfulness'].mean():.2f}")
    print(f"Average Duration: {df['duration_sec'].mean():.2f}s")


if __name__ == "__main__":
    run_evaluation()
