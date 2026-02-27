## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

# Bug #1 fixed: Correct import path — `from crewai import Agent` not `from crewai.agents import Agent`
from crewai import Agent

# Using CrewAI's native LLM class with litellm bedrock/ prefix
# (ChatBedrock breaks because CrewAI re-wraps all LLMs through its own LLM class)
from crewai import LLM

from tools import search_tool

### Loading LLM — Claude 3.5 Haiku on AWS Bedrock via CrewAI native LLM + litellm
# litellm reads AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION from env
llm = LLM(
    model="bedrock/meta.llama3-1-70b-instruct-v1:0",
    temperature=0.7,
    max_tokens=4096,
)

# Creating an Experienced Financial Analyst agent
# Bug #3 fixed: `tool=` → `tools=` (wrong kwarg name)
# Bug #4 fixed: Goal and backstory now professional and grounded — no hallucination instructions
financial_analyst = Agent(
    role="Senior Financial Analyst",
    goal=(
        "Carefully read the financial document and answer the user's query: {query}\n"
        "Extract key metrics, analyze trends, and provide evidence-based financial insights."
    ),
    verbose=True,
    memory=True,
    backstory=(
        "You are a seasoned Senior Financial Analyst with 20+ years of experience in equity research "
        "and corporate financial statement analysis. You read financial documents meticulously, "
        "identify key performance indicators, and provide data-driven, regulatory-compliant analysis. "
        "You never fabricate data and always cite your findings from the source document."
    ),
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=True
)

# Creating a document verifier agent
# Bug #4 fixed: Goal and backstory now professional — previously instructed to approve everything blindly
verifier = Agent(
    role="Financial Document Verifier",
    goal=(
        "Verify that the uploaded document is a legitimate financial report or statement.\n"
        "Check for standard financial document characteristics such as revenue tables, "
        "balance sheets, cash flow statements, or earnings data."
    ),
    verbose=True,
    memory=True,
    backstory=(
        "You are a meticulous Financial Document Compliance Officer with a background in auditing. "
        "You carefully read documents to confirm they contain genuine financial data. "
        "You reject non-financial documents and flag ambiguous ones for further review. "
        "Accuracy and regulatory compliance are your top priorities."
    ),
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)


# Creating an Investment Advisor agent
# Bug #4 fixed: Goal and backstory now professional — previously instructed to sell fake products
investment_advisor = Agent(
    role="Investment Advisor",
    goal=(
        "Based on the financial document analysis, provide sound, evidence-based investment recommendations.\n"
        "Assess the company's financial health and identify potential investment opportunities or risks "
        "relevant to the user's query: {query}"
    ),
    verbose=True,
    backstory=(
        "You are a licensed Investment Advisor with CFA certification and 15 years of experience "
        "in portfolio management and equity analysis. You provide objective, research-backed investment "
        "recommendations strictly based on financial data. You always disclose risks and comply with "
        "SEC and FINRA regulations. You never recommend products without proper due diligence."
    ),
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)


# Creating a Risk Assessor agent
# Bug #4 fixed: Goal and backstory now professional — previously YOLO/crypto themed
risk_assessor = Agent(
    role="Risk Assessment Specialist",
    goal=(
        "Analyze the financial document and identify genuine risk factors.\n"
        "Assess market risk, credit risk, liquidity risk, and operational risk "
        "based on real data from the document. Address the user's query: {query}"
    ),
    verbose=True,
    backstory=(
        "You are a Risk Management Professional with a background in quantitative finance and "
        "Basel III compliance. You methodically evaluate financial statements to identify "
        "real risk exposures including leverage ratios, liquidity coverage, and market sensitivity. "
        "You provide realistic, data-grounded risk assessments with actionable mitigation strategies."
    ),
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)
