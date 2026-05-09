"""
REPL command: list-edges

Lists token relationships — which tokens commonly follow or precede a given token.

Examples:
  > list-edges add
  Tokens that usually follow 'add':
    multiply (weight: 15)
    divide (weight: 8)
    subtract (weight: 3)

  > list-edges incoming multiply
  Tokens that usually precede 'multiply':
    add (weight: 15)
    number (weight: 7)
"""

from rich.console import Console
from rich.table import Table
from src.cinnamonint_logging.token_edges import (
    get_edges_for_token,
    get_incoming_edges_for_token,
    get_top_edges,
)

console = Console()


def list_edges(args: list) -> None:
    """Show token edges (relationships).

    Args:
        args: ['<token>'] or ['incoming', '<token>'] or ['top']

    Examples:
        list-edges add           # Show tokens that follow 'add'
        list-edges incoming add  # Show tokens that precede 'add'
        list-edges top           # Show 20 most common sequences
    """
    if not args:
        console.print("[yellow]Usage:[/] list-edges <token> | list-edges incoming <token> | list-edges top")
        return

    if args[0] == "top":
        show_top_edges()
    elif args[0] == "incoming" and len(args) > 1:
        show_incoming_edges(args[1])
    elif len(args) == 1:
        show_outgoing_edges(args[0])
    else:
        console.print("[red]Invalid arguments[/]")


def show_outgoing_edges(token: str) -> None:
    """Show tokens that commonly follow the given token."""
    edges = get_edges_for_token(token)

    if not edges:
        console.print(f"[yellow]No outgoing edges for token '{token}'[/]")
        return

    table = Table(title=f"Tokens that follow '{token}'")
    table.add_column("Token", style="cyan")
    table.add_column("Weight", justify="right", style="magenta")
    table.add_column("Last Seen", style="green")

    for edge in edges:
        table.add_row(
            edge["to_token"],
            str(edge["weight"]),
            edge["last_seen"][:19] if edge["last_seen"] else "—",
        )

    console.print(table)


def show_incoming_edges(token: str) -> None:
    """Show tokens that commonly precede the given token."""
    edges = get_incoming_edges_for_token(token)

    if not edges:
        console.print(f"[yellow]No incoming edges for token '{token}'[/]")
        return

    table = Table(title=f"Tokens that precede '{token}'")
    table.add_column("Token", style="cyan")
    table.add_column("Weight", justify="right", style="magenta")
    table.add_column("Last Seen", style="green")

    for edge in edges:
        table.add_row(
            edge["from_token"],
            str(edge["weight"]),
            edge["last_seen"][:19] if edge["last_seen"] else "—",
        )

    console.print(table)


def show_top_edges() -> None:
    """Show 20 most common token sequences."""
    edges = get_top_edges(limit=20)

    if not edges:
        console.print("[yellow]No token edges recorded yet[/]")
        return

    table = Table(title="Most common token sequences")
    table.add_column("From Token", style="cyan")
    table.add_column("To Token", style="cyan")
    table.add_column("Weight", justify="right", style="magenta")
    table.add_column("Last Seen", style="green")

    for edge in edges:
        table.add_row(
            edge["from_token"],
            edge["to_token"],
            str(edge["weight"]),
            edge["last_seen"][:19] if edge["last_seen"] else "—",
        )

    console.print(table)
