from pathlib import Path


def load_prompt(prompts_dir: str | Path, filename: str) -> str:
    path = Path(prompts_dir) / filename
    if not path.is_file():
        raise FileNotFoundError(f"Prompt template not found: {path}")
    return path.read_text(encoding="utf-8")


def render_prompt(template: str, **variables: str) -> str:
    result = template
    for key, value in variables.items():
        result = result.replace(f"{{{{{key}}}}}", value)
    return result
