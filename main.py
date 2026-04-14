import typer
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

from src.terminal.repl import run_repl

app = typer.Typer(add_completion=False)


@app.command()
def main(
    repo_path: Path = typer.Argument(
        ...,
        help="Path to the repository to analyze",
        exists=True,
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    ),
):
    run_repl(repo_path)


if __name__ == "__main__":
    app()
