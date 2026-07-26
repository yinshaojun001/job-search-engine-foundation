from pathlib import Path

BEIJING_CITY_NAME = "北京"
BEIJING_CITY_CODE = "101010100"
SHANGHAI_CITY_NAME = "上海"
SHANGHAI_CITY_CODE = "101020100"
DEFAULT_BASE_URL = "https://www.zhipin.com"
DEFAULT_MAX_PAGES = 3
DEFAULT_MAX_JOBS_PER_KEYWORD = 50
DEFAULT_WAIT_SECONDS = 1.0
DEFAULT_USER_DATA_DIR = Path(".boss_profile")

DEFAULT_KEYWORDS = [
    # AI Agent / 工程类
    "AI Agent",
    "agent",
    "智能体",
    "大模型应用",
    "LLM",
    "RAG",
    "Workflow",
    "LangChain",
    "LangGraph",
    "AutoGen",
    "Dify",
    "Coze",
    "MCP",
    # AI 产品经理 / 产品方向
    "AI产品经理",
    "AI产品",
    "大模型产品经理",
    "智能体产品",
    "AIGC产品",
    # 基模 / 模型公司
    "MiniMax",
    "Kimi",
    "豆包",
    "通义",
    "DeepSeek",
    "文心",
    # AI 平台 / 开发工具
    "扣子",
    "百炼",
    "ModelScope",
    "AI平台",
    # 垂类应用
    "AI客服",
    "AI销售",
    "AI助手",
    "AI写作",
    "AI编程",
    "AI教育",
    "AI医疗",
    "AI金融",
    "数字人",
    "AI营销",
]

FOCUS_KEYWORDS = [
    "AI Agent",
    "agent",
    "智能体",
    "LLM",
    "大模型",
    "RAG",
    "Workflow",
    "LangChain",
    "LangGraph",
    "AutoGen",
    "Dify",
    "Coze",
    "MCP",
    "AI产品经理",
    "AI产品",
    "大模型产品经理",
]

# 市场分析专用关键词（用于 AI 市场全景报表）
MARKET_ANALYSIS_KEYWORDS = [
    # 工程类
    "AI Agent", "agent开发", "智能体开发", "LLM工程师", "大模型应用开发",
    "RAG工程师", "LangChain", "LangGraph", "AutoGen", "Dify", "Coze", "MCP",
    # 产品类
    "AI产品经理", "AI产品", "大模型产品经理", "智能体产品经理", "AIGC产品经理",
    # 基模公司
    "MiniMax", "Kimi", "豆包", "通义千问", "DeepSeek", "文心一言",
    "零一万物", "月之暗面", "阶跃星辰", "百川智能", "Mistral",
    # 平台工具
    "Dify", "Coze", "扣子", "百炼", "ModelScope", "字节AI",
    # 垂类应用
    "AI客服", "AI营销", "AI编程助手", "AI教育", "AI医疗", "数字人",
    "AI写作", "AI搜索", "AI助手", "Voice Agent", "情感陪伴",
]

DATA_RAW_DIR = Path("data/raw")
DATA_PROCESSED_DIR = Path("data/processed")
REPORTS_DIR = Path("reports")
DAILY_REPORTS_DIR = REPORTS_DIR / "daily"

RAW_JOBS_PATH = DATA_RAW_DIR / "jobs.jsonl"
ERRORS_PATH = DATA_RAW_DIR / "errors.jsonl"
PROCESSED_CSV_PATH = DATA_PROCESSED_DIR / "jobs.csv"
REPORT_PATH = REPORTS_DIR / "aiagent_shanghai_learning_report.md"
