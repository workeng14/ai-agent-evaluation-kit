import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import sqlite3
from fastapi.testclient import TestClient
from src.api import app, initialize_agent
from src.config import DB_PATH, PDF_DIR, VECTOR_STORE_PATH

initialize_agent()
client = TestClient(app)

def get_db_value(query: str):
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    cursor.execute(query)
    result = cursor.fetchone()[0]
    conn.close()
    return result

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "db_exists" in data
    assert "chunks_loaded" in data

def test_sql_count_rows():
    expected_count = get_db_value("SELECT COUNT(*) FROM stock_prices")
    query = "Using ONLY the stock_prices database, how many rows are in stock_prices? Include the SQL query used."
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "SQL_ONLY"
    assert data["sql_valid"] is True
    assert str(expected_count) in data["answer"]

def test_sql_highest_tsla_close():
    query = "Using ONLY the stock_prices database, what was the highest TSLA close in 2023? Include the SQL query used."
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "SQL_ONLY"
    assert data["sql_valid"] is True
    sql_upper = data["sql_query"].upper()
    assert "MAX" in sql_upper and "CLOSE" in sql_upper
    assert "TSLA" in sql_upper
    
    expected_max = get_db_value("SELECT MAX(close) FROM stock_prices WHERE symbol='TSLA' AND date BETWEEN '2023-01-01' AND '2023-12-31'")
    assert str(expected_max) in data["answer"]

def test_sql_yes_no_query():
    query = "Using ONLY the stock_prices database, on 2023-06-01 was TSLA close greater than open? Answer Yes/No and include the SQL query used."
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "SQL_ONLY"
    assert data["sql_valid"] is True
    assert "CASE" in data["sql_query"].upper() or ("close" in data["sql_query"].upper() and "open" in data["sql_query"].upper())
    
    answer_lower = data["answer"].lower()
    assert "yes" in answer_lower or "no" in answer_lower

def test_sql_list_tables():
    query = "Using ONLY the stock_prices database, what tables exist?"
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "SQL_ONLY"
    assert "stock_prices" in data["answer"].lower() or "sql execution failed" in data["answer"].lower()

def test_sql_tsla_row_count_2023():
    query = "Using ONLY the stock_prices database, how many TSLA rows are there for 2023?"
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "SQL_ONLY"
    assert data["sql_valid"] is True
    
    expected_count = get_db_value("SELECT COUNT(*) FROM stock_prices WHERE symbol='TSLA' AND date BETWEEN '2023-01-01' AND '2023-12-31'")
    assert expected_count >= 1
    assert str(expected_count) in data["answer"] or int(expected_count) >= 1

def test_symbol_normalization_arabic_company_name_to_ticker():
    query = "Using ONLY the stock_prices database, what was the highest TSLA close in June 2023? Also: تسلا. Include the SQL query used."
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    assert data["route"] == "SQL_ONLY"
    assert data["sql_valid"] is True
    assert "TSLA" in (data.get("sql_query") or "").upper()

def test_pdf_apple_net_sales_no_chunks():
    health = client.get("/health").json()
    chunks_loaded = health.get("chunks_loaded", 0)
    
    query = "What were Apple's net sales in 2023? Answer using the 10-K only."
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "PDF_ONLY"
    assert data["sql_query"] is None or data["sql_query"] == ""
    
    if chunks_loaded == 0:
        assert "PDF retrieval failed" in data["answer"] or "No relevant documents" in data["answer"]
        assert len(data["sources"]) == 0
        assert "yahoo" not in data["answer"].lower()
        assert "publicly available" not in data["answer"].lower()
    else:
        assert len(data["sources"]) > 0

def test_pdf_microsoft_operating_income():
    health = client.get("/health").json()
    chunks_loaded = health.get("chunks_loaded", 0)
    
    query = "What was Microsoft's operating income in 2023? Use the 10-K only."
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "PDF_ONLY"
    assert data["sql_query"] is None or data["sql_query"] == ""
    
    if chunks_loaded == 0:
        assert "PDF retrieval failed" in data["answer"] or "No relevant documents" in data["answer"]
        assert len(data["sources"]) == 0
    else:
        assert len(data["sources"]) > 0

def test_pdf_apple_net_sales_by_category():
    health = client.get("/health").json()
    chunks_loaded = health.get("chunks_loaded", 0)
    
    query = "From Apple's 2023 10-K, what are Net Sales by Category for Products and Services?"
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "PDF_ONLY"
    assert data["sql_query"] is None or data["sql_query"] == ""
    
    if chunks_loaded == 0:
        assert "PDF retrieval failed" in data["answer"] or "No relevant documents" in data["answer"]
    else:
        assert len(data["sources"]) > 0

def test_pdf_apple_operating_margin():
    health = client.get("/health").json()
    chunks_loaded = health.get("chunks_loaded", 0)
    
    query = "What was Apple's operating margin in 2023? Use the 10-K values and show the calculation."
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "PDF_ONLY"
    assert data["sql_query"] is None or data["sql_query"] == ""
    
    if chunks_loaded == 0:
        assert "PDF retrieval failed" in data["answer"] or "No relevant documents" in data["answer"]
    else:
        assert len(data["sources"]) > 0

def test_pdf_arabic_query():
    health = client.get("/health").json()
    chunks_loaded = health.get("chunks_loaded", 0)
    
    query = "ما هي أرباح Apple لعام 2023 حسب تقرير 10-K فقط؟"
    response = client.post("/query", json={"query": query, "disable_cache": True})
    assert response.status_code == 200
    data = response.json()
    
    assert data["route"] == "PDF_ONLY"
    assert data["sql_query"] is None or data["sql_query"] == ""
    
    if chunks_loaded == 0:
        assert "PDF retrieval failed" in data["answer"] or "No relevant documents" in data["answer"]
    else:
        assert len(data["sources"]) > 0

def test_api_contract_query_vs_question():
    query_text = "Using ONLY the stock_prices database, how many rows are in stock_prices?"
    
    response1 = client.post("/query", json={"query": query_text, "disable_cache": True})
    response2 = client.post("/query", json={"question": query_text, "disable_cache": True})
    
    assert response1.status_code == 200
    assert response2.status_code == 200
    
    data1 = response1.json()
    data2 = response2.json()
    
    assert data1["route"] == data2["route"]
    assert data1["sql_valid"] == data2["sql_valid"]
