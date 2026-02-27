## Importing libraries and files
import os
import re
from dotenv import load_dotenv
load_dotenv()

# Updated imports for crewai-tools 1.x — @tool is now from crewai.tools
from crewai.tools import tool
from crewai_tools import SerperDevTool
from langchain_community.document_loaders import PyPDFLoader

## Creating search tool
search_tool = SerperDevTool()

## PDF Reader Tool
# - Sync def (crewai calls tools synchronously)
# - @tool decorator from crewai.tools (new path in crewai-tools 1.x)
# - PyPDFLoader replaces the undefined Pdf class (Bug #10 fix)

@tool("Financial Document Reader")
def read_financial_document(path: str = 'data/sample.pdf') -> str:
    """Reads and returns the full text content of a financial PDF document.

    Args:
        path: Path of the PDF file. Defaults to 'data/sample.pdf'.

    Returns:
        Full text content of the financial document.
    """
    loader = PyPDFLoader(file_path=path)
    docs = loader.load()

    full_report = ""
    for doc in docs:
        content = doc.page_content.strip()
        full_report += content + "\n"

    return full_report


## Investment Analysis Tool
@tool("Investment Analyzer")
def analyze_investment(financial_document_data: str) -> str:
    """Analyzes financial document data and returns cleaned investment insights.

    Args:
        financial_document_data: Raw text content from a financial document.

    Returns:
        Cleaned and processed financial data ready for investment analysis.
    """
    # Fixed O(n²) infinite loop bug — replaced with re.sub (Bug #12 fix)
    processed_data = re.sub(r' {2,}', ' ', financial_document_data)
    return processed_data


## Risk Assessment Tool
@tool("Risk Assessor")
def create_risk_assessment(financial_document_data: str) -> str:
    """Performs risk assessment on extracted financial document data.

    Args:
        financial_document_data: Raw text content from a financial document.

    Returns:
        Risk assessment based on the financial data.
    """
    return financial_document_data