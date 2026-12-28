import os


def read_environment_value(primary: str, legacy: str):
    return os.getenv(primary) or os.getenv(legacy)


def get_langsmith_config():
    tracing_value = read_environment_value(
        "LANGSMITH_TRACING",
        "LANGCHAIN_TRACING_V2",
    )
    return {
        "tracing": tracing_value == "true",
        "api_key": read_environment_value("LANGSMITH_API_KEY", "LANGCHAIN_API_KEY"),
        "project": read_environment_value("LANGSMITH_PROJECT", "LANGCHAIN_PROJECT")
        or "voice-ai-agent-demo",
        "endpoint": read_environment_value("LANGSMITH_ENDPOINT", "LANGCHAIN_ENDPOINT")
        or "https://api.smith.langchain.com",
    }


def configure_langsmith():
    config = get_langsmith_config()
    os.environ["LANGCHAIN_TRACING_V2"] = str(config["tracing"]).lower()
    os.environ["LANGCHAIN_PROJECT"] = config["project"]
    os.environ["LANGCHAIN_ENDPOINT"] = config["endpoint"]
    if config["api_key"]:
        os.environ["LANGCHAIN_API_KEY"] = config["api_key"]
    return config


def create_trace_metadata(agent_name: str, run_name: str):
    config = get_langsmith_config()
    return {
        "agentName": agent_name,
        "runName": run_name,
        "project": config["project"],
        "tracingEnabled": config["tracing"],
    }

