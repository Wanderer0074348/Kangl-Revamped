from dataclasses import dataclass, field


@dataclass
class FileExistsRule:
    filename: str  # exact name, relative path like "config/routes.rb", or "*.ext" glob
    score: int


@dataclass
class DirectoryExistsRule:
    path: str  # exact name matched anywhere in tree, or relative path from root
    score: int


@dataclass
class FileContentRule:
    filename: str  # same forms as FileExistsRule.filename
    regex_pattern: str
    score: int


@dataclass
class FrameworkSignature:
    name: str
    language: str
    category: str
    qualifying_files: list[str]  # at least one must exist; empty list = always evaluate
    required_files: list[str]    # all must exist; empty list = no constraint
    required_score: int
    file_exists: list[FileExistsRule] = field(default_factory=list)
    directories: list[DirectoryExistsRule] = field(default_factory=list)
    file_content: list[FileContentRule] = field(default_factory=list)
    package_manager: str | None = None


_PYTHON_QUALIFIERS = [
    "pyproject.toml", "requirements.txt", "setup.py",
    "Pipfile", "manage.py", "setup.cfg", "poetry.lock",
]

ALL_SIGNATURES: list[FrameworkSignature] = [

    # ── Python ──────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="FastAPI",
        language="Python",
        category="api-framework",
        qualifying_files=_PYTHON_QUALIFIERS,
        required_files=[],
        required_score=10,
        file_exists=[
            FileExistsRule("pyproject.toml", 3),
            FileExistsRule("requirements.txt", 2),
        ],
        file_content=[
            FileContentRule("pyproject.toml", r"fastapi", 15),
            FileContentRule("requirements.txt", r"(?i)^fastapi", 15),
            FileContentRule("requirements.txt", r"(?i)fastapi", 10),
            FileContentRule("pyproject.toml", r"uvicorn", 4),
            FileContentRule("requirements.txt", r"(?i)uvicorn", 4),
        ],
        package_manager="uv/pip",
    ),

    FrameworkSignature(
        name="Django",
        language="Python",
        category="web-framework",
        qualifying_files=_PYTHON_QUALIFIERS,
        required_files=[],
        required_score=10,
        file_exists=[
            FileExistsRule("manage.py", 15),
            FileExistsRule("requirements.txt", 2),
            FileExistsRule("pyproject.toml", 2),
        ],
        directories=[
            DirectoryExistsRule("templates", 3),
            DirectoryExistsRule("static", 2),
        ],
        file_content=[
            FileContentRule("manage.py", r"django", 15),
            FileContentRule("requirements.txt", r"(?i)^django[^-]", 15),
            FileContentRule("requirements.txt", r"(?i)django", 10),
            FileContentRule("pyproject.toml", r"(?i)django", 12),
        ],
        package_manager="pip",
    ),

    FrameworkSignature(
        name="Flask",
        language="Python",
        category="web-framework",
        qualifying_files=_PYTHON_QUALIFIERS,
        required_files=[],
        required_score=10,
        file_exists=[
            FileExistsRule("requirements.txt", 2),
            FileExistsRule("pyproject.toml", 2),
            FileExistsRule("app.py", 4),
            FileExistsRule("wsgi.py", 4),
        ],
        file_content=[
            FileContentRule("requirements.txt", r"(?i)^flask[^-]", 15),
            FileContentRule("requirements.txt", r"(?i)flask", 10),
            FileContentRule("pyproject.toml", r'(?i)"flask"', 15),
            FileContentRule("pyproject.toml", r"(?i)\bflask\b", 10),
            FileContentRule("app.py", r"from flask import|import flask", 12),
        ],
        package_manager="pip",
    ),

    FrameworkSignature(
        name="Litestar",
        language="Python",
        category="api-framework",
        qualifying_files=_PYTHON_QUALIFIERS,
        required_files=[],
        required_score=10,
        file_content=[
            FileContentRule("requirements.txt", r"(?i)litestar", 15),
            FileContentRule("pyproject.toml", r"(?i)litestar", 15),
        ],
        package_manager="uv/pip",
    ),

    FrameworkSignature(
        name="Starlette",
        language="Python",
        category="api-framework",
        qualifying_files=_PYTHON_QUALIFIERS,
        required_files=[],
        required_score=10,
        file_content=[
            FileContentRule("requirements.txt", r"(?i)^starlette", 15),
            FileContentRule("pyproject.toml", r'(?i)"starlette"', 15),
        ],
        package_manager="uv/pip",
    ),

    FrameworkSignature(
        name="Data Science (Python)",
        language="Python",
        category="data-science",
        qualifying_files=_PYTHON_QUALIFIERS,
        required_files=[],
        required_score=8,
        file_exists=[
            FileExistsRule("requirements.txt", 2),
            FileExistsRule("pyproject.toml", 2),
        ],
        file_content=[
            FileContentRule("requirements.txt", r"(?i)pandas|numpy|scikit.learn|torch|tensorflow|jupyter", 8),
            FileContentRule("pyproject.toml", r"(?i)pandas|numpy|scikit.learn|torch|tensorflow|jupyter", 8),
        ],
        package_manager="pip/conda",
    ),

    FrameworkSignature(
        name="Python",
        language="Python",
        category="library-or-cli",
        qualifying_files=_PYTHON_QUALIFIERS,
        required_files=[],
        required_score=3,
        file_exists=[
            FileExistsRule("pyproject.toml", 5),
            FileExistsRule("setup.py", 5),
            FileExistsRule("setup.cfg", 3),
            FileExistsRule("requirements.txt", 3),
            FileExistsRule("Pipfile", 4),
            FileExistsRule("poetry.lock", 4),
        ],
        package_manager="pip",
    ),

    # ── JavaScript / TypeScript ──────────────────────────────────────────────

    FrameworkSignature(
        name="Next.js",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("next.config.js", 15),
            FileExistsRule("next.config.ts", 15),
            FileExistsRule("next.config.mjs", 15),
            FileExistsRule("next.config.cjs", 12),
            FileExistsRule("tsconfig.json", 2),
        ],
        directories=[
            DirectoryExistsRule("pages", 5),
            DirectoryExistsRule("app", 4),
        ],
        file_content=[
            FileContentRule("package.json", r'"next"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm/bun",
    ),

    FrameworkSignature(
        name="Nuxt",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("nuxt.config.ts", 15),
            FileExistsRule("nuxt.config.js", 15),
        ],
        directories=[
            DirectoryExistsRule("pages", 4),
            DirectoryExistsRule("composables", 6),
        ],
        file_content=[
            FileContentRule("package.json", r'"nuxt"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm/bun",
    ),

    FrameworkSignature(
        name="SvelteKit",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("svelte.config.js", 10),
            FileExistsRule("svelte.config.ts", 10),
        ],
        directories=[
            DirectoryExistsRule("src/routes", 8),
        ],
        file_content=[
            FileContentRule("package.json", r'"@sveltejs/kit"\s*:', 15),
            FileContentRule("svelte.config.js", r"@sveltejs/kit", 10),
            FileContentRule("svelte.config.ts", r"@sveltejs/kit", 10),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Svelte",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("svelte.config.js", 10),
        ],
        file_content=[
            FileContentRule("package.json", r'"svelte"\s*:', 12),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Remix",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("remix.config.js", 12),
            FileExistsRule("remix.config.ts", 12),
        ],
        directories=[
            DirectoryExistsRule("app/routes", 8),
        ],
        file_content=[
            FileContentRule("package.json", r'"@remix-run', 15),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Astro",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("astro.config.mjs", 15),
            FileExistsRule("astro.config.ts", 15),
            FileExistsRule("astro.config.js", 15),
        ],
        directories=[
            DirectoryExistsRule("src/pages", 5),
        ],
        file_content=[
            FileContentRule("package.json", r'"astro"\s*:', 12),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Gatsby",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("gatsby-config.js", 15),
            FileExistsRule("gatsby-config.ts", 15),
        ],
        file_content=[
            FileContentRule("package.json", r'"gatsby"\s*:', 12),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Docusaurus",
        language="TypeScript/JavaScript",
        category="documentation",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("docusaurus.config.js", 15),
            FileExistsRule("docusaurus.config.ts", 15),
        ],
        file_content=[
            FileContentRule("package.json", r'"@docusaurus', 15),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Angular",
        language="TypeScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("angular.json", 15),
            FileExistsRule("tsconfig.app.json", 6),
        ],
        file_content=[
            FileContentRule("package.json", r'"@angular/core"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Vue.js",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("vue.config.js", 12),
            FileExistsRule("vue.config.ts", 12),
        ],
        file_content=[
            FileContentRule("package.json", r'"vue"\s*:', 12),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="React (SPA)",
        language="TypeScript/JavaScript",
        category="web-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("vite.config.ts", 5),
            FileExistsRule("vite.config.js", 5),
            FileExistsRule("tsconfig.json", 2),
        ],
        file_content=[
            FileContentRule("package.json", r'"react"\s*:', 8),
            FileContentRule("package.json", r'"react-dom"\s*:', 8),
            FileContentRule("package.json", r'"@vitejs/plugin-react', 5),
            FileContentRule("package.json", r'"react-scripts"\s*:', 5),
        ],
        package_manager="npm/yarn/pnpm/bun",
    ),

    FrameworkSignature(
        name="Electron",
        language="TypeScript/JavaScript",
        category="desktop-app",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_content=[
            FileContentRule("package.json", r'"electron"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Expo (React Native)",
        language="TypeScript/JavaScript",
        category="mobile",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("app.json", 4),
            FileExistsRule("expo-env.d.ts", 8),
        ],
        file_content=[
            FileContentRule("package.json", r'"expo"\s*:', 15),
            FileContentRule("app.json", r'"expo"', 6),
        ],
        package_manager="npm/yarn/bun",
    ),

    FrameworkSignature(
        name="React Native",
        language="TypeScript/JavaScript",
        category="mobile",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("metro.config.js", 12),
            FileExistsRule("app.json", 4),
        ],
        file_content=[
            FileContentRule("package.json", r'"react-native"\s*:', 15),
        ],
        package_manager="npm/yarn",
    ),

    FrameworkSignature(
        name="NestJS",
        language="TypeScript",
        category="api-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=12,
        file_exists=[
            FileExistsRule("nest-cli.json", 15),
        ],
        file_content=[
            FileContentRule("package.json", r'"@nestjs/core"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Express",
        language="JavaScript/TypeScript",
        category="api-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=10,
        file_content=[
            FileContentRule("package.json", r'"express"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Fastify",
        language="JavaScript/TypeScript",
        category="api-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=10,
        file_content=[
            FileContentRule("package.json", r'"fastify"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Hono",
        language="TypeScript/JavaScript",
        category="api-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=10,
        file_content=[
            FileContentRule("package.json", r'"hono"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm/bun",
    ),

    FrameworkSignature(
        name="tRPC",
        language="TypeScript",
        category="api-framework",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=10,
        file_content=[
            FileContentRule("package.json", r'"@trpc/server"\s*:', 15),
        ],
        package_manager="npm/yarn/pnpm",
    ),

    FrameworkSignature(
        name="Node.js",
        language="JavaScript/TypeScript",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["package.json"],
        required_score=3,
        file_exists=[
            FileExistsRule("package.json", 5),
            FileExistsRule("tsconfig.json", 2),
        ],
        package_manager="npm",
    ),

    # ── Go ──────────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Gin",
        language="Go",
        category="api-framework",
        qualifying_files=[],
        required_files=["go.mod"],
        required_score=10,
        file_content=[
            FileContentRule("go.mod", r"github\.com/gin-gonic/gin", 15),
        ],
        package_manager="go mod",
    ),

    FrameworkSignature(
        name="Echo",
        language="Go",
        category="api-framework",
        qualifying_files=[],
        required_files=["go.mod"],
        required_score=10,
        file_content=[
            FileContentRule("go.mod", r"github\.com/labstack/echo", 15),
        ],
        package_manager="go mod",
    ),

    FrameworkSignature(
        name="Fiber",
        language="Go",
        category="api-framework",
        qualifying_files=[],
        required_files=["go.mod"],
        required_score=10,
        file_content=[
            FileContentRule("go.mod", r"github\.com/gofiber/fiber", 15),
        ],
        package_manager="go mod",
    ),

    FrameworkSignature(
        name="Chi",
        language="Go",
        category="api-framework",
        qualifying_files=[],
        required_files=["go.mod"],
        required_score=10,
        file_content=[
            FileContentRule("go.mod", r"github\.com/go-chi/chi", 15),
        ],
        package_manager="go mod",
    ),

    FrameworkSignature(
        name="Go",
        language="Go",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["go.mod"],
        required_score=3,
        file_exists=[
            FileExistsRule("go.mod", 10),
            FileExistsRule("go.sum", 2),
        ],
        package_manager="go mod",
    ),

    # ── Rust ─────────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Actix-web",
        language="Rust",
        category="api-framework",
        qualifying_files=[],
        required_files=["Cargo.toml"],
        required_score=10,
        file_content=[
            FileContentRule("Cargo.toml", r"actix-web", 15),
        ],
        package_manager="cargo",
    ),

    FrameworkSignature(
        name="Axum",
        language="Rust",
        category="api-framework",
        qualifying_files=[],
        required_files=["Cargo.toml"],
        required_score=10,
        file_content=[
            FileContentRule("Cargo.toml", r"\baxum\b", 15),
        ],
        package_manager="cargo",
    ),

    FrameworkSignature(
        name="Rocket",
        language="Rust",
        category="api-framework",
        qualifying_files=[],
        required_files=["Cargo.toml"],
        required_score=10,
        file_content=[
            FileContentRule("Cargo.toml", r"\brocket\b", 15),
        ],
        package_manager="cargo",
    ),

    FrameworkSignature(
        name="Rust",
        language="Rust",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["Cargo.toml"],
        required_score=3,
        file_exists=[
            FileExistsRule("Cargo.toml", 10),
        ],
        package_manager="cargo",
    ),

    # ── Java / JVM ────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Spring Boot",
        language="Java",
        category="api-framework",
        qualifying_files=[],
        required_files=["pom.xml"],
        required_score=10,
        directories=[
            DirectoryExistsRule("src/main/java", 4),
        ],
        file_content=[
            FileContentRule("pom.xml", r"spring-boot", 15),
            FileContentRule("pom.xml", r"spring-boot-starter-web", 8),
        ],
        package_manager="maven",
    ),

    FrameworkSignature(
        name="Spring Boot (Gradle)",
        language="Java/Kotlin",
        category="api-framework",
        qualifying_files=[],
        required_files=["build.gradle"],
        required_score=10,
        file_content=[
            FileContentRule("build.gradle", r"spring-boot", 15),
        ],
        package_manager="gradle",
    ),

    FrameworkSignature(
        name="Spring Boot (Kotlin)",
        language="Kotlin",
        category="api-framework",
        qualifying_files=[],
        required_files=["build.gradle.kts"],
        required_score=10,
        file_content=[
            FileContentRule("build.gradle.kts", r"spring-boot", 15),
        ],
        package_manager="gradle",
    ),

    FrameworkSignature(
        name="Quarkus",
        language="Java",
        category="api-framework",
        qualifying_files=[],
        required_files=["pom.xml"],
        required_score=10,
        file_content=[
            FileContentRule("pom.xml", r"quarkus", 15),
        ],
        package_manager="maven",
    ),

    FrameworkSignature(
        name="Ktor",
        language="Kotlin",
        category="api-framework",
        qualifying_files=[],
        required_files=["build.gradle.kts"],
        required_score=10,
        file_content=[
            FileContentRule("build.gradle.kts", r"\bktor\b", 15),
        ],
        package_manager="gradle",
    ),

    FrameworkSignature(
        name="Maven (Java)",
        language="Java",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["pom.xml"],
        required_score=3,
        file_exists=[
            FileExistsRule("pom.xml", 10),
        ],
        package_manager="maven",
    ),

    FrameworkSignature(
        name="Gradle (Java/Kotlin)",
        language="Java/Kotlin",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["build.gradle"],
        required_score=3,
        file_exists=[
            FileExistsRule("build.gradle", 10),
        ],
        package_manager="gradle",
    ),

    FrameworkSignature(
        name="Scala (sbt)",
        language="Scala",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["build.sbt"],
        required_score=3,
        file_exists=[
            FileExistsRule("build.sbt", 10),
        ],
        package_manager="sbt",
    ),

    # ── Ruby ──────────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Ruby on Rails",
        language="Ruby",
        category="web-framework",
        qualifying_files=[],
        required_files=["Gemfile"],
        required_score=10,
        file_exists=[
            FileExistsRule("config/routes.rb", 10),
            FileExistsRule("app/controllers/application_controller.rb", 10),
        ],
        file_content=[
            FileContentRule("Gemfile", r"""gem ['"]rails['"]""", 15),
        ],
        package_manager="bundler",
    ),

    FrameworkSignature(
        name="Sinatra",
        language="Ruby",
        category="api-framework",
        qualifying_files=[],
        required_files=["Gemfile"],
        required_score=10,
        file_content=[
            FileContentRule("Gemfile", r"""gem ['"]sinatra['"]""", 15),
        ],
        package_manager="bundler",
    ),

    FrameworkSignature(
        name="Ruby",
        language="Ruby",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["Gemfile"],
        required_score=3,
        file_exists=[
            FileExistsRule("Gemfile", 10),
        ],
        package_manager="bundler",
    ),

    # ── PHP ───────────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Laravel",
        language="PHP",
        category="web-framework",
        qualifying_files=[],
        required_files=["composer.json"],
        required_score=10,
        file_exists=[
            FileExistsRule("artisan", 10),
        ],
        file_content=[
            FileContentRule("composer.json", r"laravel/framework", 15),
        ],
        package_manager="composer",
    ),

    FrameworkSignature(
        name="Symfony",
        language="PHP",
        category="web-framework",
        qualifying_files=[],
        required_files=["composer.json"],
        required_score=10,
        file_content=[
            FileContentRule("composer.json", r"symfony/framework-bundle", 15),
        ],
        package_manager="composer",
    ),

    FrameworkSignature(
        name="WordPress",
        language="PHP",
        category="cms",
        qualifying_files=["wp-config.php", "wp-login.php"],
        required_files=[],
        required_score=10,
        file_exists=[
            FileExistsRule("wp-config.php", 15),
            FileExistsRule("wp-login.php", 12),
        ],
        directories=[
            DirectoryExistsRule("wp-content", 12),
            DirectoryExistsRule("wp-includes", 12),
        ],
        package_manager="composer",
    ),

    FrameworkSignature(
        name="PHP",
        language="PHP",
        category="web-framework",
        qualifying_files=[],
        required_files=["composer.json"],
        required_score=3,
        file_exists=[
            FileExistsRule("composer.json", 10),
        ],
        package_manager="composer",
    ),

    # ── .NET ──────────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="ASP.NET Core",
        language="C#",
        category="api-framework",
        qualifying_files=["*.csproj", "*.sln", "Program.cs"],
        required_files=[],
        required_score=10,
        file_exists=[
            FileExistsRule("Program.cs", 5),
            FileExistsRule("*.csproj", 6),
        ],
        file_content=[
            FileContentRule("Program.cs", r"WebApplication|AddControllers|MapControllers", 12),
            FileContentRule("*.csproj", r"Microsoft\.AspNetCore", 15),
        ],
        package_manager="dotnet",
    ),

    FrameworkSignature(
        name="Blazor",
        language="C#",
        category="web-framework",
        qualifying_files=["*.csproj"],
        required_files=[],
        required_score=10,
        file_content=[
            FileContentRule("*.csproj", r"Microsoft\.AspNetCore\.Components", 15),
        ],
        directories=[
            DirectoryExistsRule("Components", 6),
        ],
        package_manager="dotnet",
    ),

    FrameworkSignature(
        name=".NET",
        language="C#",
        category="library-or-cli",
        qualifying_files=["*.csproj", "*.sln"],
        required_files=[],
        required_score=5,
        file_exists=[
            FileExistsRule("*.csproj", 10),
            FileExistsRule("*.sln", 8),
        ],
        package_manager="dotnet",
    ),

    # ── Flutter / Dart ────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Flutter",
        language="Dart",
        category="mobile",
        qualifying_files=[],
        required_files=["pubspec.yaml"],
        required_score=10,
        directories=[
            DirectoryExistsRule("lib", 4),
            DirectoryExistsRule("android", 4),
            DirectoryExistsRule("ios", 4),
        ],
        file_content=[
            FileContentRule("pubspec.yaml", r"flutter:", 15),
            FileContentRule("pubspec.yaml", r"sdk:\s*flutter", 12),
        ],
        package_manager="pub",
    ),

    FrameworkSignature(
        name="Dart",
        language="Dart",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["pubspec.yaml"],
        required_score=3,
        file_exists=[
            FileExistsRule("pubspec.yaml", 10),
        ],
        package_manager="pub",
    ),

    # ── Elixir ────────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Phoenix",
        language="Elixir",
        category="web-framework",
        qualifying_files=[],
        required_files=["mix.exs"],
        required_score=10,
        directories=[
            DirectoryExistsRule("priv/static", 8),
            DirectoryExistsRule("lib", 2),
        ],
        file_content=[
            FileContentRule("mix.exs", r":phoenix", 15),
        ],
        package_manager="mix",
    ),

    FrameworkSignature(
        name="Elixir",
        language="Elixir",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["mix.exs"],
        required_score=3,
        file_exists=[
            FileExistsRule("mix.exs", 10),
        ],
        package_manager="mix",
    ),

    # ── Haskell ───────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Haskell (Stack)",
        language="Haskell",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["stack.yaml"],
        required_score=3,
        file_exists=[
            FileExistsRule("stack.yaml", 10),
        ],
        package_manager="stack",
    ),

    FrameworkSignature(
        name="Haskell (Cabal)",
        language="Haskell",
        category="library-or-cli",
        qualifying_files=["cabal.project", "*.cabal"],
        required_files=[],
        required_score=5,
        file_exists=[
            FileExistsRule("cabal.project", 10),
            FileExistsRule("*.cabal", 8),
        ],
        package_manager="cabal",
    ),

    # ── Swift ─────────────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Swift Package",
        language="Swift",
        category="library-or-cli",
        qualifying_files=[],
        required_files=["Package.swift"],
        required_score=5,
        file_exists=[
            FileExistsRule("Package.swift", 10),
        ],
        package_manager="swift package manager",
    ),

    # ── Static Site Generators ────────────────────────────────────────────────

    FrameworkSignature(
        name="Hugo",
        language="None",
        category="static-site",
        qualifying_files=["hugo.toml", "hugo.yaml", "hugo.json"],
        required_files=[],
        required_score=10,
        file_exists=[
            FileExistsRule("hugo.toml", 15),
            FileExistsRule("hugo.yaml", 15),
            FileExistsRule("hugo.json", 15),
        ],
        directories=[
            DirectoryExistsRule("archetypes", 8),
            DirectoryExistsRule("content", 4),
            DirectoryExistsRule("themes", 4),
        ],
        package_manager="hugo",
    ),

    FrameworkSignature(
        name="Jekyll",
        language="Ruby",
        category="static-site",
        qualifying_files=["_config.yml"],
        required_files=["_config.yml"],
        required_score=10,
        file_exists=[
            FileExistsRule("_config.yml", 8),
            FileExistsRule("Gemfile", 2),
        ],
        directories=[
            DirectoryExistsRule("_posts", 12),
            DirectoryExistsRule("_layouts", 12),
        ],
        file_content=[
            FileContentRule("_config.yml", r"theme:|baseurl:|permalink:", 8),
        ],
        package_manager="bundler",
    ),

    # ── Infrastructure ────────────────────────────────────────────────────────

    FrameworkSignature(
        name="Terraform",
        language="HCL",
        category="infrastructure",
        qualifying_files=["main.tf", "variables.tf", "outputs.tf"],
        required_files=[],
        required_score=10,
        file_exists=[
            FileExistsRule("main.tf", 15),
            FileExistsRule("variables.tf", 8),
            FileExistsRule("outputs.tf", 8),
            FileExistsRule("terraform.tfvars", 6),
        ],
        file_content=[
            FileContentRule("main.tf", r'terraform\s*\{|resource\s+"', 10),
        ],
        package_manager="terraform",
    ),

    FrameworkSignature(
        name="Pulumi",
        language="TypeScript/Python/Go",
        category="infrastructure",
        qualifying_files=[],
        required_files=["Pulumi.yaml"],
        required_score=5,
        file_exists=[
            FileExistsRule("Pulumi.yaml", 15),
        ],
        package_manager="pulumi",
    ),

    FrameworkSignature(
        name="Ansible",
        language="YAML",
        category="infrastructure",
        qualifying_files=["ansible.cfg", "playbook.yml", "site.yml"],
        required_files=[],
        required_score=10,
        file_exists=[
            FileExistsRule("ansible.cfg", 12),
            FileExistsRule("playbook.yml", 10),
            FileExistsRule("site.yml", 6),
            FileExistsRule("inventory", 6),
        ],
        directories=[
            DirectoryExistsRule("roles", 8),
            DirectoryExistsRule("group_vars", 8),
            DirectoryExistsRule("host_vars", 6),
        ],
        package_manager="ansible",
    ),

    FrameworkSignature(
        name="Helm Chart",
        language="YAML",
        category="infrastructure",
        qualifying_files=[],
        required_files=["Chart.yaml"],
        required_score=10,
        file_exists=[
            FileExistsRule("Chart.yaml", 15),
            FileExistsRule("values.yaml", 6),
        ],
        directories=[
            DirectoryExistsRule("templates", 8),
        ],
        package_manager="helm",
    ),
]
