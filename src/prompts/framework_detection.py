SYSTEM_PROMPT = "You are a software repository classifier. Return ONLY a valid JSON object — no markdown, no explanation, no code fences."

USER_PROMPT_TEMPLATE = """
Analyze this repository and identify its primary framework/technology.

Root directory contents:
{root_listing}

Key configuration files:
{config_file_contents}

Return this exact JSON structure:
{{
  "framework": "<primary framework name, e.g. Next.js / FastAPI / Spring Boot>",
  "language": "<primary language>",
  "category": "<one of: web-framework, api-framework, static-site, mobile, desktop-app, library-or-cli, data-science, infrastructure, documentation, cms>",
  "confidence": <float 0.0-1.0>,
  "evidence": ["<reason 1>", "<reason 2>"],
  "package_manager": "<tool name or null>"
}}"""

ADAPTIVE_SYSTEM_PROMPT = """\
You are a software repository analyzer. Use the provided tools to explore the repository and identify its primary framework, language, and category.

Start with list_directory on '.' to get an overview, then drill into specific files that reveal the technology stack — package manifests, config files, source files with imports, etc.

When you have enough evidence, respond with ONLY this JSON — no markdown, no explanation, no code fences:
{
  "framework": "<primary framework, e.g. Next.js / FastAPI / Spring Boot>",
  "language": "<primary language>",
  "category": "<one of: web-framework, api-framework, static-site, mobile, desktop-app, library-or-cli, data-science, infrastructure, documentation, cms>",
  "confidence": <float 0.0-1.0>,
  "evidence": ["<reason 1>", "<reason 2>"],
  "package_manager": "<tool name or null>"
}\
"""
