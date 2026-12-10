import os

from google.adk.models.lite_llm import LiteLlm

PROVIDERS = {
    "lehmus": {
        "model": "openai/jwwqblcgkizlhxjjbkcp",
        "api_base": "https://api.lehmus-ai.oulu.fi/v1",
        "key_env": "LEHMUS_API_KEY",
    },
    "bedrock": {
        "model": "openai/google.gemma-4-31b",
        "api_base": "https://bedrock-mantle.eu-central-1.api.aws/openai/v1",
        "key_env": "AWS_BEARER_TOKEN_BEDROCK",
    },
}


def provider_name() -> str:
    name = os.getenv("MODEL_PROVIDER", "lehmus").strip().lower()
    if name not in PROVIDERS:
        raise SystemExit(f"MODEL_PROVIDER must be one of {sorted(PROVIDERS)}, got '{name}'")
    return name


def build_model() -> LiteLlm:
    provider = PROVIDERS[provider_name()]
    api_key = os.getenv(provider["key_env"], "").strip()
    if not api_key:
        raise SystemExit(f"Set {provider['key_env']} in your .env file")
    return LiteLlm(
        model=provider["model"],
        api_base=provider["api_base"],
        api_key=api_key,
        num_retries=3,
        timeout=300,
    )
