#!/usr/bin/env python3
"""Council — Multi-Agent Evolutionary Debate System.

Usage:
    python main.py

Commands:
    <question>    Ask the council a question (2 generations)
    /deep <q>     Deep mode: 3 generations
    /agents       Show current agent roster
    /history      Show genome database history
    /help         Show commands
    /quit         Exit
"""

import sys
from council import Council
from agents import get_default_agents
from genome_db import get_history_summary
import display


def show_help():
    """Display available commands."""
    display.console.print()
    display.console.print("[bold cyan]Commands:[/bold cyan]")
    display.console.print("  [bold]<question>[/bold]      Ask the council (2 generations)")
    display.console.print("  [bold]/deep <q>[/bold]       Deep mode — 3 generations, more thorough")
    display.console.print("  [bold]/agents[/bold]          Show the default agent roster")
    display.console.print("  [bold]/history[/bold]         Show genome database (past winners)")
    display.console.print("  [bold]/help[/bold]            Show this help message")
    display.console.print("  [bold]/quit[/bold]            Exit")
    display.console.print()


def show_agents():
    """Display the agent roster."""
    display.console.print()
    display.console.print("[bold cyan]🎭 Agent Roster:[/bold cyan]")
    display.console.print()
    for agent in get_default_agents():
        display.console.print(
            f"  {agent.emoji} [bold]{agent.name}[/bold]"
        )
        display.console.print(
            f"     [dim]{agent.system_prompt[:100]}...[/dim]"
        )
        display.console.print()


def show_history():
    """Display genome database history."""
    display.console.print()
    display.console.print(get_history_summary())
    display.console.print()


def main():
    """Main CLI loop."""
    display.banner()
    show_help()

    while True:
        try:
            user_input = display.prompt_input().strip()

            if not user_input:
                continue

            # Commands
            if user_input.lower() in ("/quit", "/exit", "/q"):
                display.console.print("\n  [dim]Council disbanded. 👋[/dim]\n")
                break

            if user_input.lower() == "/help":
                show_help()
                continue

            if user_input.lower() == "/agents":
                show_agents()
                continue

            if user_input.lower() == "/history":
                show_history()
                continue

            # Determine generations
            generations = 2
            question = user_input

            if user_input.lower().startswith("/deep"):
                generations = 3
                question = user_input[5:].strip()
                if not question:
                    display.console.print(
                        "  [yellow]Usage: /deep <your question>[/yellow]"
                    )
                    continue
                display.show_info(f"Deep mode: {generations} generations")

            # Run the council
            display.console.print()
            display.console.print(
                f"  [bold]Question:[/bold] {question}"
            )

            council = Council()
            council.run(question, generations=generations)

        except KeyboardInterrupt:
            display.console.print("\n\n  [dim]Interrupted. Type /quit to exit.[/dim]")
            continue

        except ConnectionError as e:
            display.show_error(str(e))
            display.console.print(
                "  [yellow]Make sure Ollama is running: ollama serve[/yellow]"
            )
            continue

        except Exception as e:
            display.show_error(f"Unexpected error: {e}")
            continue


if __name__ == "__main__":
    main()
