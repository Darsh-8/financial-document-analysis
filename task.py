## Importing libraries and files
from crewai import Task

# Import all 4 agents assigned to their correct tasks
from agents import financial_analyst, verifier, investment_advisor, risk_assessor

## Document Verification Task
verification = Task(
    description=(
        "Review the following financial document content and verify it is a legitimate financial report.\n"
        "Look for standard financial markers: revenue figures, balance sheet entries, "
        "earnings per share, cash flow statements, or SEC filing indicators.\n\n"
        "Document Content:\n{document_content}"
    ),
    expected_output=(
        "A concise verification report containing:\n"
        "- Document type confirmed (e.g., Annual Report, Earnings Release, 10-K)\n"
        "- Key identifiers found (company name, fiscal period, reporting currency)\n"
        "- Confirmation the document contains genuine financial data\n"
        "- Any flags or anomalies detected"
    ),
    agent=verifier,
    async_execution=False,
)

## Financial Analysis Task
analyze_financial_document = Task(
    description=(
        "Analyze the following financial document and answer the user's query: {query}\n"
        "Extract and analyze key financial metrics including:\n"
        "  - Revenue, gross profit, operating income, and net income\n"
        "  - Earnings per share (EPS) and year-over-year growth rates\n"
        "  - Debt-to-equity ratio, current ratio, and liquidity position\n"
        "  - Cash flow from operations and capital expenditure\n"
        "Base your analysis strictly on the data provided. Do not fabricate figures.\n\n"
        "Document Content:\n{document_content}"
    ),
    expected_output=(
        "A structured financial analysis report with:\n"
        "- Executive summary (2-3 sentences)\n"
        "- Key financial metrics with actual figures from the document\n"
        "- Year-over-year trend analysis\n"
        "- Profitability and liquidity assessment\n"
        "- Evidence-based conclusions cited from the document"
    ),
    agent=financial_analyst,
    async_execution=False,
)

## Investment Analysis Task
investment_analysis = Task(
    description=(
        "Based on the financial analysis of the document below, provide sound investment insights "
        "relevant to the user's query: {query}\n"
        "Assess the company's financial health, growth trajectory, and competitive position.\n"
        "Identify genuine investment opportunities and risks based strictly on the financial data.\n\n"
        "Document Content:\n{document_content}"
    ),
    expected_output=(
        "A data-driven investment assessment containing:\n"
        "- Company financial health score with rationale\n"
        "- Key investment opportunities identified from the data\n"
        "- Key investment risks identified from the data\n"
        "- Suggested investment considerations\n"
        "- Summary of supporting evidence from the financial document"
    ),
    agent=investment_advisor,
    async_execution=False,
)

## Risk Assessment Task
risk_assessment = Task(
    description=(
        "Perform a comprehensive risk assessment based on the financial document below "
        "and the user's query: {query}\n"
        "Identify and quantify real risk factors including:\n"
        "  - Market risk (revenue concentration, geographic exposure)\n"
        "  - Credit/debt risk (leverage ratios, debt maturity profile)\n"
        "  - Liquidity risk (current ratio, cash burn)\n"
        "  - Operational risk (cost structure, margin trends)\n"
        "Base risk ratings strictly on data in the document.\n\n"
        "Document Content:\n{document_content}"
    ),
    expected_output=(
        "A structured risk assessment report containing:\n"
        "- Overall risk rating (Low/Medium/High) with justification\n"
        "- Risk breakdown by category (market, credit, liquidity, operational)\n"
        "- Key risk drivers with supporting data from the document\n"
        "- Mitigation strategies relevant to each identified risk\n"
        "- Summary risk matrix"
    ),
    agent=risk_assessor,
    async_execution=False,
)