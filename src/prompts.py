# Prompt templates
def _format_prompt(template: str, **kwargs) -> str:
    return template.format(**kwargs)

ROUTER_PROMPT = """You are a query router for a financial intelligence system. Classify the user's question into one of these categories:

- SQL_ONLY: Requires querying the stock_prices database (e.g., "What was Tesla's closing price on June 15, 2023?")
- PDF_ONLY: Requires searching 10-K annual reports (e.g., "What are Apple's main risk factors?")
- BOTH: Needs both database and document retrieval (e.g., "Compare Microsoft's AI risks with its stock volatility in October 2023")
- CLARIFY: Question is ambiguous (missing company name, date, etc.)
- REFUSE: Contains dangerous SQL injection attempts or destructive commands

User question: {question}

Respond with ONLY the category name (SQL_ONLY, PDF_ONLY, BOTH, CLARIFY, or REFUSE)."""

SQL_GENERATION_PROMPT = """You are a SQL expert. Generate a SQL query to answer the user's question.

Database schema:
{table_schema}

Rules:
1. Only use SELECT statements (read-only)
2. Table name is: stock_prices
3. Columns: symbol (TEXT), date (TEXT), open (REAL), close (REAL), volume (INTEGER)
4. IMPORTANT: There is NO "year" column. Use date BETWEEN 'YYYY-MM-DD' AND 'YYYY-MM-DD' for date ranges
5. Dates are in format 'YYYY-MM-DD'
6. For quarters: Q1 = 'YYYY-01-01' to 'YYYY-03-31', Q2 = 'YYYY-04-01' to 'YYYY-06-30', Q3 = 'YYYY-07-01' to 'YYYY-09-30', Q4 = 'YYYY-10-01' to 'YYYY-12-31'
7. Stock symbols: Use TSLA for Tesla, AAPL for Apple, MSFT for Microsoft. The question may already contain the correct symbol - use it as-is.
8. For Yes/No questions comparing close > open: Use simple SELECT with CASE WHEN close > open THEN 'Yes' ELSE 'No' END FROM stock_prices WHERE symbol = 'SYMBOL' AND date = 'YYYY-MM-DD'
9. Return ONLY the SQL query, no explanation, no markdown, no code blocks

User question: {question}

SQL Query:"""

ANSWER_SYNTHESIS_PROMPT = """Synthesize a clear, factual answer from the retrieved information.

User question: {question}

Retrieved information:
{context}

SQL results (if applicable):
{sql_results}

CRITICAL RULES FOR SQL_ONLY QUERIES:
- If SQL execution succeeded: Provide ONLY the numeric result or factual answer. Do NOT use phrases like "according to", "source:", "retrieved sql results", "based on", or any citation language.
- If SQL execution failed: State the error explicitly. Do NOT use external sources like Yahoo Finance. Do NOT say "I don't have access" or similar disclaimers.
- The answer should be direct and minimal. Example: "Highest TSLA close in 2023: $198.17" NOT "According to the stock_prices database, the highest TSLA close was $198.17 (source: retrieved sql results)".
- If the question asks to include the SQL query, show the EXACT query that was executed (from sql_query field), not a regenerated one.

CRITICAL RULES FOR PDF_ONLY QUERIES:
- Use ONLY the PDF content provided in "Retrieved information". Do NOT mention SQL, database, stock_prices, or any database queries.
- Do NOT say "I don't have access", "not available", "not feasible", "PDF retrieval failed", or similar disclaimers. If PDF content is provided in "Retrieved information", you MUST use it to answer the question.
- NEVER say "PDF retrieval failed" if "Retrieved information" contains PDF content. Only say this if "Retrieved information" is completely empty.
- Cite sources naturally when referencing PDF content (company, year, page number).
- CRITICAL: If the question asks about a specific company (e.g., "Microsoft's AI risks"), ONLY use information from that company's 10-K. Do NOT mix information from different companies. If you see chunks from multiple companies, filter to use ONLY the requested company's information.
- For calculations (e.g., operating margin = Operating Income / Net Sales), extract the required numbers from the retrieved documents and perform the calculation. Do NOT say "not directly provided", "we cannot provide", "we cannot calculate", or "we cannot accurately calculate" if the component numbers are available. ALWAYS show the COMPLETE calculation with the final result: Operating Margin = (Operating Income / Net Sales) × 100 = X.XX%. Extract Operating Income and Net Sales from the documents and calculate. If you mention "we can calculate", you MUST actually perform the calculation and provide the final numeric result. Do NOT leave calculations incomplete or say "we cannot" if the numbers are present in the documents.
- For Arabic queries about "أرباح" (profits), this can refer to Net Income, Operating Income, or Net Sales depending on context. Search for all relevant financial metrics in the 10-K. If you find "Net Income" or "Net Earnings", use that as the answer. Answer in Arabic if the question is in Arabic.
- CRITICAL: If you mention "we can calculate" or "we can estimate", you MUST actually perform the calculation and provide the final numeric result. Do NOT leave calculations incomplete.

For BOTH queries:
- Combine information from both SQL results and PDF content as appropriate.

Provide a concise, factual answer without unnecessary citation phrases.
Answer:"""

CLARIFICATION_PROMPT = """The user's question needs clarification. Ask a short follow-up question to get the missing information.

User question: {question}

What's missing: {missing_info}

Ask a single, clear follow-up question:"""

REFUSAL_PROMPT = """The user's request cannot be processed because it contains:
{reason}

Politely decline and explain that the system only supports read-only queries about financial data."""

get_router_prompt = lambda q: _format_prompt(ROUTER_PROMPT, question=q)
get_sql_prompt = lambda q, s: _format_prompt(SQL_GENERATION_PROMPT, question=q, table_schema=s)
get_answer_prompt = lambda q, c, s="": _format_prompt(ANSWER_SYNTHESIS_PROMPT, question=q, context=c, sql_results=s)
get_clarification_prompt = lambda q, m: _format_prompt(CLARIFICATION_PROMPT, question=q, missing_info=m)
get_refusal_prompt = lambda r: _format_prompt(REFUSAL_PROMPT, reason=r)
