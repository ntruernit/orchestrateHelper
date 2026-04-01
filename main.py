#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import questionary
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Helper CLI for IBM watsonx Orchestrate")
console = Console()

EXPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)


def _get_agent_client():
    from ibm_watsonx_orchestrate_clients.agents.agent_client import AgentClient
    from ibm_watsonx_orchestrate_clients.common.utils import instantiate_client

    try:
        return instantiate_client(AgentClient)
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


def _fetch_agents():
    client = _get_agent_client()
    try:
        return client.get()
    except Exception as e:
        console.print(f"[red]Failed to fetch agents:[/red] {e}")
        raise typer.Exit(1)


def _print_agents_table(agents):
    table = Table(show_header=True, header_style="bold white", show_lines=True, title="Agents")
    table.add_column("Name", overflow="fold")
    table.add_column("Kind")
    table.add_column("Description", overflow="fold")
    table.add_column("ID", overflow="fold", style="dim")

    for agent in agents:
        table.add_row(
            agent.get("name", ""),
            agent.get("agent_kind", agent.get("kind", "")),
            agent.get("description", ""),
            agent.get("id", ""),
        )

    console.print(table)


def _run_export(name: str, kind: str, output: str):
    from ibm_watsonx_orchestrate.agent_builder.agents import AgentKind
    from ibm_watsonx_orchestrate.cli.commands.agents.agents_controller import AgentsController
    import ibm_watsonx_orchestrate.cli.commands.agents.agents_controller as _ac
    import ibm_watsonx_orchestrate.cli.commands.tools.tools_controller as _tc
    import ibm_watsonx_orchestrate.cli.commands.toolkit.toolkit_controller as _tkc

    _noop = lambda *a, **kw: None
    _ac.export_connection = _noop
    _tc.export_connection = _noop
    _tkc.export_connection = _noop

    try:
        AgentsController().export_agent(
            name=name,
            kind=AgentKind(kind),
            output_path=output,
        )
        return 0
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 1
    except Exception as e:
        console.print(f"[red]Export failed:[/red] {e}")
        return 1


@app.command("list-agents")
def list_agents(
    output: str = typer.Option("table", "--output", "-o", help="Output format: table or json"),
):
    """List all agents in the active Orchestrate environment."""
    agents = _fetch_agents()

    if not agents:
        console.print("No agents found.")
        return

    if output == "json":
        console.print_json(json.dumps(agents, indent=2))
        return

    _print_agents_table(agents)


@app.command("export-agent")
def export_agent(
    name: str = typer.Option(..., "--name", "-n", help="Name of the agent to export"),
    kind: str = typer.Option("native", "--kind", "-k", help="Kind of agent: native, external, assistant"),
    output: str = typer.Option(None, "--output", "-o", help="Output file path (.zip). Defaults to exports/<name>.zip"),
):
    """Export an agent and its dependencies as a zip using the native orchestrate CLI."""
    out_path = output or os.path.join(EXPORT_DIR, f"{name}.zip")
    raise typer.Exit(_run_export(name, kind, out_path))


def _find_local_zips():
    return sorted(
        os.path.join(EXPORT_DIR, f)
        for f in os.listdir(EXPORT_DIR)
        if f.endswith(".zip") and os.path.isfile(os.path.join(EXPORT_DIR, f))
    )


def _run_import(zip_path: str):
    orchestrate = os.path.join(os.path.dirname(sys.executable), "orchestrate")
    result = subprocess.run([orchestrate, "agents", "import", "--file", zip_path])
    return result.returncode


@app.command("import-agent")
def import_agent(
    file: str = typer.Option(None, "--file", "-f", help="Path to the zip file to import. Prompts if omitted."),
):
    """List downloaded agent zips and import one into the active environment."""
    if file:
        zip_path = file
    else:
        zips = _find_local_zips()
        if not zips:
            console.print("[yellow]No .zip files found in the current directory.[/yellow]")
            raise typer.Exit(1)

        zip_path = questionary.select(
            "Select a zip to import:",
            choices=zips,
        ).ask()

        if zip_path is None:
            raise typer.Exit(0)

    raise typer.Exit(_run_import(zip_path))


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """List agents and interactively select one to export."""
    if ctx.invoked_subcommand is not None:
        return

    action = questionary.select(
        "What would you like to do?",
        choices=["Export an agent", "Import an agent"],
    ).ask()

    if action is None:
        raise typer.Exit(0)

    if action == "Import an agent":
        zips = _find_local_zips()
        if not zips:
            console.print("[yellow]No .zip files found in the current directory.[/yellow]")
            raise typer.Exit(1)

        zip_path = questionary.select(
            "Select a zip to import:",
            choices=zips,
        ).ask()

        if zip_path is None:
            raise typer.Exit(0)

        raise typer.Exit(_run_import(zip_path))

    # Export flow
    agents = _fetch_agents()

    if not agents:
        console.print("No agents found.")
        raise typer.Exit(0)

    _print_agents_table(agents)

    name = questionary.select(
        "Select an agent to export:",
        choices=[a.get("name", "") for a in agents],
    ).ask()

    if name is None:
        raise typer.Exit(0)

    agent = next(a for a in agents if a.get("name") == name)
    kind = agent.get("agent_kind", agent.get("kind", "native")) or "native"
    out_path = os.path.join(EXPORT_DIR, f"{name}.zip")

    console.print(f"Exporting [bold]{name}[/bold] ({kind}) → {out_path}")
    raise typer.Exit(_run_export(name, kind, out_path))


if __name__ == "__main__":
    app()
