"""
Terraform Security Scanner - Main CLI
======================================

Main entry point for the Terraform security scanner application.
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional

import click
import yaml
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel

from scanner import GitHubSearcher, CheckovRunner, DataExporter

console = Console()


def setup_logging(verbose: bool = False):
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    
    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )


def load_config(config_path: str = "config.yaml") -> dict:
    """Load configuration from YAML file."""
    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
        
        # Replace environment variables
        if "github" in config and "token" in config["github"]:
            token_value = config["github"]["token"]
            if token_value.startswith("${") and token_value.endswith("}"):
                env_var = token_value[2:-1]
                config["github"]["token"] = os.getenv(env_var, "")
        
        return config
    
    except FileNotFoundError:
        console.print(f"[red]Config file not found: {config_path}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Failed to load config: {e}[/red]")
        sys.exit(1)


def display_banner():
    """Display application banner."""
    banner = """
[bold cyan]╔═══════════════════════════════════════════════╗
║   Terraform Security Scanner                  ║
║   Checkov-based Misconfiguration Detection    ║
║                                               ║
║   Cloud Safety Research Project               ║
╚═══════════════════════════════════════════════╝[/bold cyan]
"""
    console.print(banner)


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
@click.option("--config", "-c", default="config.yaml", help="Config file path")
@click.pass_context
def cli(ctx, verbose, config):
    """
    Terraform Security Scanner - Wykrywanie błędów konfiguracji.
    
    Narzędzie do skanowania repozytoriów Terraform pod kątem
    błędów konfiguracji (misconfigurations) używając Checkov.
    """
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["config"] = load_config(config)
    setup_logging(verbose)


@cli.command()
@click.option(
    "--max-repos",
    "-n",
    type=int,
    help="Maksymalna liczba repozytoriów do przeskanowania"
)
@click.option(
    "--min-stars",
    "-s",
    type=int,
    help="Minimalna liczba gwiazdek"
)
@click.option(
    "--query",
    "-q",
    type=str,
    help="GitHub search query"
)
@click.option(
    "--cleanup/--no-cleanup",
    default=True,
    help="Usuń sklonowane repozytoria po skanowaniu"
)
@click.pass_context
def scan(ctx, max_repos, min_stars, query, cleanup):
    """
    Wyszukaj i przeskanuj repozytoria Terraform z GitHub.
    
    Przykład:
        terraform-scanner scan --max-repos 50 --min-stars 100
    """
    display_banner()
    
    config = ctx.obj["config"]
    
    # Override config with CLI options
    github_config = config["github"]
    scanning_config = config["scanning"]
    output_config = config["output"]
    
    max_repos = max_repos or github_config.get("max_repos", 100)
    min_stars = min_stars or github_config.get("min_stars", 50)
    query = query or github_config.get("search_query", "terraform language:HCL")
    
    # Validate GitHub token
    github_token = github_config.get("token", "")
    if not github_token:
        console.print("[red]ERROR: GitHub token not set![/red]")
        console.print("Set GITHUB_TOKEN environment variable or update config.yaml")
        sys.exit(1)
    
    try:
        # Initialize components
        console.print("\n[bold]Inicjalizacja...[/bold]")
        
        searcher = GitHubSearcher(
            github_token=github_token,
            clone_dir=output_config.get("repos_dir", "data/repos"),
            max_repo_size_mb=scanning_config.get("max_repo_size_mb", 100),
        )
        
        checkov_runner = CheckovRunner(
            frameworks=scanning_config.get("frameworks", ["terraform"]),
            skip_checks=scanning_config.get("skip_checks", []),
            timeout=scanning_config.get("timeout_per_repo", 300),
        )
        
        exporter = DataExporter(
            output_dir=output_config.get("results_dir", "data/results")
        )
        
        # Step 1: Search repositories
        console.print(f"\n[bold blue]Krok 1/4: Wyszukiwanie repozytoriów[/bold blue]")
        
        repos = searcher.search_repositories(
            query=query,
            min_stars=min_stars,
            max_repos=max_repos,
            topics=github_config.get("topics", []),
        )
        
        if not repos:
            console.print("[yellow]Nie znaleziono repozytoriów[/yellow]")
            sys.exit(0)
        
        # Step 2: Clone repositories
        console.print(f"\n[bold blue]Krok 2/4: Klonowanie repozytoriów[/bold blue]")
        
        cloned_repos = searcher.clone_repositories(
            repos=repos,
            shallow=github_config.get("shallow_clone", True),
            timeout=github_config.get("clone_timeout", 300),
        )
        
        if not cloned_repos:
            console.print("[yellow]Nie udało się sklonować żadnego repozytorium[/yellow]")
            sys.exit(0)
        
        # Step 3: Scan with Checkov
        console.print(f"\n[bold blue]Krok 3/4: Skanowanie z Checkov[/bold blue]")
        
        scan_results = checkov_runner.scan_multiple_repositories(cloned_repos)
        
        if not scan_results:
            console.print("[yellow]Brak wyników skanowania[/yellow]")
            sys.exit(0)
        
        # Step 4: Export results
        console.print(f"\n[bold blue]Krok 4/4: Eksport wyników[/bold blue]")
        
        # Get top violations for report
        top_violations = checkov_runner.get_top_violations(scan_results, top_n=10)
        
        # Export all formats
        export_paths = exporter.export_all(
            scan_results=scan_results,
            top_violations=top_violations,
            language=output_config.get("report_language", "pl"),
        )
        
        # Cleanup cloned repos if requested
        if cleanup and output_config.get("cleanup_repos_after_scan", True):
            console.print("\n[yellow]Czyszczenie sklonowanych repozytoriów...[/yellow]")
            searcher.cleanup_all()
        
        # Display summary
        console.print("\n" + "="*60)
        console.print(Panel.fit(
            f"[bold green]✓ Skanowanie zakończone![/bold green]\n\n"
            f"Przeskanowano: {len(scan_results)} repozytoriów\n"
            f"Wyniki zapisane w: data/results/\n\n"
            f"Raport Markdown: {export_paths['markdown'].name}",
            title="Sukces",
            border_style="green"
        ))
        
        # Show rate limit info
        try:
            rate_info = searcher.get_rate_limit_info()
            if rate_info['core']['remaining'] != "unknown":
                console.print(
                    f"\n[dim]GitHub API rate limit: {rate_info['core']['remaining']}/{rate_info['core']['limit']}[/dim]"
                )
        except Exception:
            pass  # Ignore rate limit display errors
        
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Przerwano przez użytkownika[/yellow]")
        sys.exit(130)
    
    except Exception as e:
        console.print(f"\n[red]BŁĄD: {e}[/red]")
        if ctx.obj["verbose"]:
            console.print_exception()
        sys.exit(1)


@cli.command()
@click.argument("repo_path", type=click.Path(exists=True))
@click.option(
    "--export/--no-export",
    default=True,
    help="Eksportuj wyniki do JSON/CSV"
)
@click.pass_context
def scan_local(ctx, repo_path, export):
    """
    Przeskanuj lokalny katalog z plikami Terraform.
    
    Przykład:
        terraform-scanner scan-local ./my-terraform-project
    """
    display_banner()
    
    config = ctx.obj["config"]
    scanning_config = config["scanning"]
    output_config = config["output"]
    
    try:
        # Initialize Checkov runner
        checkov_runner = CheckovRunner(
            frameworks=scanning_config.get("frameworks", ["terraform"]),
            skip_checks=scanning_config.get("skip_checks", []),
            timeout=scanning_config.get("timeout_per_repo", 300),
        )
        
        # Scan repository
        console.print(f"\n[bold blue]Skanowanie: {repo_path}[/bold blue]")
        
        scan_result = checkov_runner.scan_repository(
            Path(repo_path),
            repo_name=Path(repo_path).name
        )
        
        if not scan_result:
            console.print("[red]Skanowanie nie powiodło się[/red]")
            sys.exit(1)
        
        # Export if requested
        if export:
            exporter = DataExporter(
                output_dir=output_config.get("results_dir", "data/results")
            )
            
            export_path = exporter.export_json(
                data=scan_result,
                filename=f"scan_{Path(repo_path).name}.json"
            )
            
            console.print(f"\n[green]✓ Wyniki zapisane: {export_path}[/green]")
        
    except Exception as e:
        console.print(f"\n[red]BŁĄD: {e}[/red]")
        if ctx.obj["verbose"]:
            console.print_exception()
        sys.exit(1)


@cli.command()
@click.pass_context
def info(ctx):
    """Wyświetl informacje o konfiguracji i środowisku."""
    display_banner()
    
    config = ctx.obj["config"]
    
    console.print("\n[bold]Konfiguracja:[/bold]")
    console.print(f"  Max repozytoriów: {config['github'].get('max_repos', 100)}")
    console.print(f"  Min gwiazdek: {config['github'].get('min_stars', 50)}")
    console.print(f"  Frameworks: {', '.join(config['scanning'].get('frameworks', []))}")
    console.print(f"  Timeout: {config['scanning'].get('timeout_per_repo', 300)}s")
    console.print(f"  Język raportu: {config['output'].get('report_language', 'pl')}")
    
    console.print("\n[bold]Katalogi:[/bold]")
    console.print(f"  Repozytoria: {config['output'].get('repos_dir', 'data/repos')}")
    console.print(f"  Wyniki: {config['output'].get('results_dir', 'data/results')}")
    console.print(f"  Raporty: {config['output'].get('reports_dir', 'data/reports')}")
    
    # Check GitHub token
    github_token = config["github"].get("token", "")
    if github_token:
        console.print("\n[bold]GitHub:[/bold]")
        console.print("  Token: [green]✓ Skonfigurowany[/green]")
        
        try:
            searcher = GitHubSearcher(github_token, "data/repos")
            rate_info = searcher.get_rate_limit_info()
            console.print(f"  Rate limit: {rate_info['core']['remaining']}/{rate_info['core']['limit']}")
        except:
            console.print("  Rate limit: [yellow]Nie można sprawdzić[/yellow]")
    else:
        console.print("\n[bold]GitHub:[/bold]")
        console.print("  Token: [red]✗ Nie skonfigurowany[/red]")
        console.print("  [dim]Ustaw GITHUB_TOKEN w zmiennej środowiskowej[/dim]")


@cli.command()
@click.pass_context
def cleanup(ctx):
    """Usuń wszystkie sklonowane repozytoria."""
    config = ctx.obj["config"]
    repos_dir = config["output"].get("repos_dir", "data/repos")
    
    if click.confirm(f"Czy na pewno usunąć wszystkie repozytoria z {repos_dir}?"):
        try:
            # Initialize searcher just for cleanup
            github_token = config["github"].get("token", "dummy_token")
            searcher = GitHubSearcher(github_token, repos_dir)
            searcher.cleanup_all()
            console.print("[green]✓ Czyszczenie zakończone[/green]")
        except Exception as e:
            console.print(f"[red]Błąd: {e}[/red]")


def main():
    """Entry point for console script."""
    cli(obj={})


if __name__ == "__main__":
    main()
