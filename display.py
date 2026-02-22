"""Rich CLI display layer — live updating panels for council transparency."""

import time
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich.rule import Rule
from rich.status import Status
from rich import box


console = Console()

# Active spinner reference — used during streaming generation
_active_status = None


def banner():
    """Show the startup banner."""
    console.print()
    console.print(
        Panel(
            "[bold cyan]🧠 COUNCIL[/bold cyan]\n"
            "[dim]Multi-Agent Evolutionary Debate System[/dim]\n"
            "[dim]Mistral 7B × 6 Agents × Natural Selection[/dim]",
            border_style="cyan",
            box=box.DOUBLE,
            padding=(1, 4),
        )
    )
    console.print()


def phase_header(phase_num, name: str, gen: int = 0, total_gens: int = 0):
    """Display a phase header."""
    gen_info = f" — Gen {gen}/{total_gens}" if gen else ""
    console.print()
    console.print(
        Rule(f"[bold yellow]PHASE {phase_num}: {name}{gen_info}[/bold yellow]"),
    )
    console.print()


def agent_generating_start(agent_name: str, emoji: str):
    """Start a spinner for the agent that's generating."""
    global _active_status
    _active_status = console.status(
        f"  {emoji} [bold]{agent_name}[/bold] is thinking...", spinner="dots"
    )
    _active_status.start()


def agent_generating_token(token: str):
    """Update spinner with token count (no new lines)."""
    pass


def agent_generating_done(agent_name: str, emoji: str, response: str):
    """Stop spinner and show the completed agent response snippet."""
    global _active_status
    if _active_status:
        _active_status.stop()
        _active_status = None
    snippet = response.replace("\n", " ")[:80]
    console.print(f"  {emoji} [bold green]✅ {agent_name}[/bold green]  [dim]{snippet}...[/dim]")


def agent_generating_stream_line(agent_name: str, emoji: str, response_so_far: str):
    """Update the spinner text with current progress (no new lines)."""
    global _active_status
    snippet = response_so_far.replace("\n", " ")
    if len(snippet) > 60:
        snippet = snippet[:60] + "..."
    if _active_status:
        _active_status.update(f"  {emoji} [bold cyan]{agent_name}[/bold cyan]  [dim]{snippet}[/dim]")


def show_all_responses(agents_responses: list[tuple[str, str, str]]):
    """
    Show a summary panel of all agent responses.
    agents_responses: list of (emoji, name, response)
    """
    console.print()
    for emoji, name, response in agents_responses:
        snippet = response.replace("\n", " ")
        if len(snippet) > 120:
            snippet = snippet[:120] + "..."
        console.print(
            Panel(
                f"[dim]{snippet}[/dim]",
                title=f"{emoji} {name}",
                border_style="blue",
                padding=(0, 1),
            )
        )


def eval_start(voter_name: str, voter_emoji: str):
    """Show that an agent is starting evaluation."""
    console.print(f"  {voter_emoji} [bold]{voter_name}[/bold] is voting...", end="")


def eval_done(voter_name: str, voter_emoji: str, scores: dict[str, float]):
    """Show completed evaluation scores from one agent."""
    score_parts = []
    for name, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        if score >= 7:
            color = "green"
        elif score >= 5:
            color = "yellow"
        else:
            color = "red"
        score_parts.append(f"[{color}]{name} {score}[/{color}]")
    scores_str = " │ ".join(score_parts)
    console.print(f"\r  {voter_emoji} [bold green]✅ {voter_name} voted:[/bold green]  {scores_str}")


def show_standings(standings: list[tuple[str, str, float]], highlight_last: bool = True):
    """
    Show the current leaderboard.
    standings: list of (emoji, name, avg_score) sorted descending.
    """
    console.print()
    table = Table(
        title="📊 STANDINGS",
        box=box.ROUNDED,
        border_style="cyan",
        show_lines=False,
        padding=(0, 1),
    )
    table.add_column("Rank", style="bold", width=5, justify="center")
    table.add_column("Agent", width=18)
    table.add_column("Avg Score", width=10, justify="center")
    table.add_column("Bar", width=30)

    medals = ["🥇", "🥈", "🥉"]

    for i, (emoji, name, score) in enumerate(standings):
        rank = medals[i] if i < 3 else f" {i+1}."
        bar_len = int(score * 2.5)  # scale to ~25 chars
        bar = "█" * bar_len + "░" * (25 - bar_len)

        if i == len(standings) - 1 and highlight_last:
            style = "bold red"
            name_display = f"{emoji} {name} ☠️"
            bar_display = f"[red]{bar}[/red]"
        elif i == 0:
            style = "bold green"
            name_display = f"{emoji} {name}"
            bar_display = f"[green]{bar}[/green]"
        else:
            style = ""
            name_display = f"{emoji} {name}"
            bar_display = f"[cyan]{bar}[/cyan]"

        table.add_row(rank, name_display, f"{score:.1f}", bar_display, style=style)

    console.print(table)
    console.print()


def show_elimination(agent_name: str, agent_emoji: str, reason: str):
    """Show the elimination of an agent."""
    console.print(
        Panel(
            f"[bold red]☠️  {agent_emoji} {agent_name} — ELIMINATED[/bold red]\n\n"
            f"[dim]{reason}[/dim]",
            border_style="red",
            box=box.HEAVY,
            padding=(1, 2),
        )
    )


def show_mutation(new_name: str, traits: str, parents: list[str]):
    """Show the birth of a new mutant agent."""
    parent_str = " + ".join(parents)
    console.print(
        Panel(
            f"[bold magenta]🧬 New Agent Born: {new_name}[/bold magenta]\n\n"
            f"[cyan]Bred from:[/cyan] {parent_str}\n"
            f"[cyan]Traits:[/cyan] {traits}",
            border_style="magenta",
            box=box.DOUBLE,
            padding=(1, 2),
        )
    )


def show_synthesis_start():
    """Show synthesis phase starting."""
    console.print()
    console.print(
        Rule("[bold green]🏁 FINAL SYNTHESIS[/bold green]")
    )
    console.print()
    console.print("  [dim]Merging top finalists' answers into the council's verdict...[/dim]")
    console.print()


def show_final_answer(answer: str, top_agent: str, runner_up: str, stats: dict):
    """Show the final synthesized answer with stats."""
    console.print(
        Panel(
            f"[bold white]{answer}[/bold white]",
            title="[bold green]🧠 COUNCIL ANSWER[/bold green]",
            subtitle=f"[dim]Finalists: {top_agent} 🥇  {runner_up} 🥈[/dim]",
            border_style="green",
            box=box.DOUBLE,
            padding=(1, 3),
        )
    )
    console.print()

    # Stats line
    gens = stats.get("generations", 0)
    calls = stats.get("total_calls", 0)
    elapsed = stats.get("elapsed", 0)
    eliminated = stats.get("eliminated", [])

    console.print(
        f"  📈 [bold]Generations:[/bold] {gens} │ "
        f"[bold]LLM calls:[/bold] {calls} │ "
        f"[bold]Time:[/bold] {elapsed:.1f}s"
    )
    if eliminated:
        elim_str = ", ".join(eliminated)
        console.print(f"  ☠️  [bold]Eliminated:[/bold] {elim_str}")
    console.print()


def show_diversity_score(score: float):
    """Show the diversity score with color coding."""
    if score >= 0.7:
        color = "green"
        label = "healthy diversity"
    elif score >= 0.4:
        color = "yellow"
        label = "moderate diversity"
    else:
        color = "red"
        label = "⚠️  low diversity — groupthink risk"
    console.print(f"  📊 [bold]Diversity Score:[/bold] [{color}]{score:.2f}[/{color}] — {label}")


def show_similarity_matrix(names: list[str], matrix: list[list[float]]):
    """Show an NxN similarity heatmap as a table."""
    table = Table(
        title="🔗 Similarity Matrix",
        box=box.SIMPLE,
        padding=(0, 1),
        show_lines=False,
    )
    table.add_column("", style="bold", width=12)
    for name in names:
        table.add_column(name[:8], width=8, justify="center")

    for i, name in enumerate(names):
        cells = []
        for j in range(len(names)):
            val = matrix[i][j]
            if i == j:
                cells.append("[dim]  —  [/dim]")
            elif val > 0.92:
                cells.append(f"[bold red]{val:.2f}[/bold red]")
            elif val > 0.8:
                cells.append(f"[yellow]{val:.2f}[/yellow]")
            else:
                cells.append(f"[green]{val:.2f}[/green]")
        table.add_row(name[:12], *cells)

    console.print()
    console.print(table)
    console.print()


def show_redundant_pairs(pairs: list[tuple[str, str, float]]):
    """Show detected redundant pairs."""
    console.print(f"  [bold red]⚠️  REDUNDANCY DETECTED:[/bold red]")
    for a, b, sim in pairs:
        console.print(f"    {a} ↔ {b}  similarity: [red]{sim:.3f}[/red]")


def show_clusters(clusters: list[list[str]]):
    """Show semantic clusters of responses."""
    console.print()
    console.print(f"  [bold]📦 Semantic Clusters:[/bold]")
    for i, cluster in enumerate(clusters):
        if len(cluster) > 1:
            members = ", ".join(cluster)
            console.print(f"    Cluster {i+1}: [{', '.join(cluster)}] [yellow]← similar answers[/yellow]")
        else:
            console.print(f"    Cluster {i+1}: {cluster[0]} [green]← unique[/green]")
    console.print()


def show_evaluator_weights(report: list[tuple[str, float, float, str]]):
    """
    Show Bayesian evaluator reliability report.
    report: list of (name, weight, std_dev, verdict)
    """
    console.print()
    table = Table(
        title="⚖️  Evaluator Reliability (Bayesian Weights)",
        box=box.ROUNDED,
        border_style="magenta",
        padding=(0, 1),
    )
    table.add_column("Evaluator", width=14)
    table.add_column("Weight", width=8, justify="center")
    table.add_column("Std Dev", width=8, justify="center")
    table.add_column("Verdict", width=16)

    for name, weight, std_dev, verdict in report:
        w_color = "green" if weight >= 0.18 else "yellow" if weight >= 0.14 else "red"
        table.add_row(
            name,
            f"[{w_color}]{weight:.3f}[/{w_color}]",
            f"{std_dev:.2f}",
            verdict,
        )

    console.print(table)
    console.print()


def show_error(message: str):
    """Show an error panel."""
    console.print(
        Panel(
            f"[bold red]{message}[/bold red]",
            title="❌ Error",
            border_style="red",
        )
    )


def show_info(message: str):
    """Show an info message."""
    console.print(f"  [cyan]ℹ️  {message}[/cyan]")


def prompt_input() -> str:
    """Get user input with a styled prompt."""
    console.print()
    return console.input("[bold cyan]🧠 Council > [/bold cyan]")
