from pathlib import Path
import typer
from dotenv import load_dotenv

load_dotenv()

from .graph import run_pipeline
from .library.manager import ComponentLibrary

app = typer.Typer(help="tohtml — convert data to interactive HTML charts")
library_app = typer.Typer(help="Manage the component library")
app.add_typer(library_app, name="library")


@app.command()
def run(
    source: str = typer.Argument(..., help="Path to JSON/text file, or inline data string"),
    output: Path = typer.Option(Path("output.html"), "--output", "-o", help="Output HTML file path"),
):
    """Analyze data and generate an ECharts HTML visualization."""
    src_path = Path(source)
    if src_path.exists():
        raw_input = src_path.read_text(encoding="utf-8")
    else:
        raw_input = source

    typer.echo("Running pipeline...")
    result = run_pipeline(raw_input)

    output.write_text(result["final_html"], encoding="utf-8")
    used = len(result.get("components_used", []))
    created = len(result.get("components_created", []))
    typer.echo(f"Done! Output: {output}")
    typer.echo(f"Components reused: {used}, newly created: {created}")


@library_app.command("list")
def library_list():
    """List all components in the library."""
    lib = ComponentLibrary()
    components = lib.list_components()
    if not components:
        typer.echo("Component library is empty.")
        return
    typer.echo(f"{'ID':<40} {'Type':<12} {'Uses':<6} Description")
    typer.echo("-" * 80)
    for c in components:
        typer.echo(
            f"{c['id']:<40} {c.get('chart_type','?'):<12} "
            f"{c.get('use_count', 0):<6} {c.get('description', '')}"
        )


@library_app.command("show")
def library_show(component_id: str = typer.Argument(..., help="Component ID to display")):
    """Show the source code of a component."""
    lib = ComponentLibrary()
    meta = lib.get_component_meta(component_id)
    if meta is None:
        typer.echo(f"Component '{component_id}' not found.", err=True)
        raise typer.Exit(code=1)
    import json
    typer.echo(json.dumps(meta, indent=2, ensure_ascii=False))
    typer.echo("\n--- Source ---")
    typer.echo(lib.load_component(component_id))


if __name__ == "__main__":
    app()
