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


@cli.command()
@click.argument("repo_path", type=click.Path(exists=True))
@click.option("--with-charts/--no-charts", default=True, help="Generate comparison charts")
@click.pass_context
def scan_compare(ctx, repo_path, with_charts):
    """
    Scan with both Checkov and ML, then compare results.
    
    Przykład:
        terraform-scanner scan-compare ./terraform-project
        terraform-scanner scan-compare data/sample_terraform --with-charts
    """
    display_banner()
    
    config = ctx.obj["config"]
    scanning_config = config["scanning"]
    output_config = config["output"]
    ml_config = config.get("ml", {})
    
    if not ml_config.get("enabled", False):
        console.print("[yellow]⚠ ML is disabled in config.yaml[/yellow]")
        console.print("Enable it by setting ml.enabled = true")
        sys.exit(1)
    
    try:
        from scanner import MLPredictor, ScanComparator, ComparisonVisualizer
        
        # Initialize components
        console.print("\n[bold]Inicjalizacja narzędzi...[/bold]")
        
        checkov_runner = CheckovRunner(
            frameworks=scanning_config.get("frameworks", ["terraform"]),
            skip_checks=scanning_config.get("skip_checks", []),
            timeout=scanning_config.get("timeout_per_repo", 300),
        )
        
        ml_predictor = MLPredictor(
            model_path=ml_config.get("model_path", "external/ml_model"),
            model_type=ml_config.get("default_model", "random_forest")
        )
        
        comparator = ScanComparator()
        exporter = DataExporter(output_dir=output_config.get("results_dir", "data/results"))
        
        repo_path = Path(repo_path)
        repo_name = repo_path.name
        
        # Step 1: Checkov scan
        console.print(f"\n[bold blue]Krok 1/4: Skanowanie Checkov[/bold blue]")
        checkov_result = checkov_runner.scan_repository(repo_path, repo_name)
        
        if not checkov_result:
            console.print("[red]Skanowanie Checkov nie powiodło się[/red]")
            sys.exit(1)
        
        # Step 2: ML scan
        console.print(f"\n[bold blue]Krok 2/4: Skanowanie ML[/bold blue]")
        ml_result = ml_predictor.scan_repository(repo_path, repo_name)
        
        if not ml_result:
            console.print("[red]Skanowanie ML nie powiodło się[/red]")
            sys.exit(1)
        
        # Step 3: Compare
        console.print(f"\n[bold blue]Krok 3/4: Porównanie wyników[/bold blue]")
        comparison = comparator.compare_results(checkov_result, ml_result)
        
        # Step 4: Export
        console.print(f"\n[bold blue]Krok 4/4: Eksport wyników[/bold blue]")
        
        # Export ML results
        ml_path = exporter.export_ml_results(ml_result)
        
        # Export comparison
        comp_json_path = exporter.export_comparison_json(comparison)
        comp_csv_path = exporter.export_comparison_csv(comparison)
        comp_report_path = exporter.export_comparison_report(
            comparison,
            language=output_config.get("report_language", "pl")
        )
        
        # Generate charts if requested
        chart_paths = {}
        if with_charts:
            visualizer = ComparisonVisualizer(output_dir="data/charts")
            chart_paths = visualizer.generate_all_charts(comparison)
        
        # Display summary
        console.print("\n" + "="*60)
        console.print(Panel.fit(
            f"[bold green]✓ Porównanie zakończone![/bold green]\n\n"
            f"Checkov: {checkov_result['statistics']['failed']} naruszeń ({checkov_result['duration_seconds']:.1f}s)\n"
            f"ML: {ml_result['statistics']['high_risk'] + ml_result['statistics']['medium_risk']} high/medium ({ml_result['duration_seconds']:.1f}s)\n"
            f"Zgodność: {comparison['agreement']['agreement_rate']*100:.1f}%\n"
            f"Przyspieszenie ML: {comparison['speed']['speedup_factor']:.1f}x\n\n"
            f"Raport: {comp_report_path.name}\n"
            f"{'Wykresy: data/charts/' if with_charts else ''}",
            title="Sukces",
            border_style="green"
        ))
        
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
@click.option("--model", type=click.Choice(["random_forest", "logistic_regression", "decision_tree"]), default="random_forest")
@click.pass_context
def scan_ml(ctx, repo_path, model):
    """
    Scan only with ML model (fast).
    
    Przykład:
        terraform-scanner scan-ml ./terraform-project
        terraform-scanner scan-ml data/sample_terraform --model logistic_regression
    """
    display_banner()
    
    config = ctx.obj["config"]
    ml_config = config.get("ml", {})
    output_config = config["output"]
    
    if not ml_config.get("enabled", False):
        console.print("[yellow]⚠ ML is disabled in config.yaml[/yellow]")
        sys.exit(1)
    
    try:
        from scanner import MLPredictor
        
        console.print("\n[bold]Skanowanie z ML...[/bold]")
        
        ml_predictor = MLPredictor(
            model_path=ml_config.get("model_path", "external/ml_model"),
            model_type=model
        )
        
        repo_path = Path(repo_path)
        ml_result = ml_predictor.scan_repository(repo_path, repo_path.name)
        
        if ml_result:
            # Export
            exporter = DataExporter(output_dir=output_config.get("results_dir", "data/results"))
            export_path = exporter.export_ml_results(ml_result)
            
            console.print(f"\n[green]✓ Wyniki zapisane: {export_path}[/green]")
        
    except Exception as e:
        console.print(f"\n[red]BŁĄD: {e}[/red]")
        if ctx.obj["verbose"]:
            console.print_exception()
        sys.exit(1)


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
    "--with-charts/--no-charts",
    default=True,
    help="Generate comparison charts"
)
@click.option(
    "--cleanup/--no-cleanup",
    default=True,
    help="Usuń sklonowane repozytoria po skanowaniu"
)
@click.pass_context
def scan_compare_github(ctx, max_repos, min_stars, query, with_charts, cleanup):
    """
    Search GitHub, clone repos, and compare Checkov vs ML on multiple repos.
    
    This combines the GitHub search from 'scan' with comparison analysis.
    
    Przykład:
        terraform-scanner scan-compare-github --max-repos 50 --min-stars 100
        terraform-scanner scan-compare-github -n 10 -s 50 --with-charts
    """
    display_banner()
    
    config = ctx.obj["config"]
    
    # Override config with CLI options
    github_config = config["github"]
    scanning_config = config["scanning"]
    output_config = config["output"]
    ml_config = config.get("ml", {})
    
    max_repos = max_repos or github_config.get("max_repos", 100)
    min_stars = min_stars or github_config.get("min_stars", 50)
    query = query or github_config.get("search_query", "terraform language:HCL")
    
    # Validate ML is enabled
    if not ml_config.get("enabled", False):
        console.print("[yellow]⚠ ML is disabled in config.yaml[/yellow]")
        console.print("Enable it by setting ml.enabled = true")
        sys.exit(1)
    
    # Validate GitHub token
    github_token = github_config.get("token", "")
    if not github_token:
        console.print("[red]ERROR: GitHub token not set![/red]")
        console.print("Set GITHUB_TOKEN environment variable or update config.yaml")
        sys.exit(1)
    
    try:
        from scanner import MLPredictor, ScanComparator, ComparisonVisualizer
        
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
        
        ml_predictor = MLPredictor(
            model_path=ml_config.get("model_path", "external/ml_model"),
            model_type=ml_config.get("default_model", "random_forest")
        )
        
        comparator = ScanComparator()
        exporter = DataExporter(output_dir=output_config.get("results_dir", "data/results"))
        
        if with_charts:
            visualizer = ComparisonVisualizer(output_dir="data/charts")
        
        # Step 1: Search repositories
        console.print(f"\n[bold blue]Krok 1/6: Wyszukiwanie repozytoriów[/bold blue]")
        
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
        console.print(f"\n[bold blue]Krok 2/6: Klonowanie repozytoriów[/bold blue]")
        
        cloned_repos = searcher.clone_repositories(
            repos=repos,
            shallow=github_config.get("shallow_clone", True),
            timeout=github_config.get("clone_timeout", 300),
        )
        
        if not cloned_repos:
            console.print("[yellow]Nie udało się sklonować żadnego repozytorium[/yellow]")
            sys.exit(0)
        
        # Step 3: Scan with Checkov
        console.print(f"\n[bold blue]Krok 3/6: Skanowanie z Checkov[/bold blue]")
        
        checkov_results = checkov_runner.scan_multiple_repositories(cloned_repos)
        
        if not checkov_results:
            console.print("[yellow]Brak wyników Checkov[/yellow]")
            sys.exit(0)
        
        # Step 4: Scan with ML
        console.print(f"\n[bold blue]Krok 4/6: Skanowanie z ML[/bold blue]")
        
        ml_results = []
        from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task(
                f"ML scanning {len(cloned_repos)} repositories...",
                total=len(cloned_repos)
            )
            
            for repo_info in cloned_repos:
                try:
                    if not repo_info.get("local_path"):
                        logging.warning(f"No local path for {repo_info['full_name']}")
                        progress.advance(task)
                        continue
                    
                    repo_path = Path(repo_info["local_path"])
                    ml_result = ml_predictor.scan_repository(
                        repo_path,
                        repo_info["full_name"]
                    )
                    if ml_result:
                        ml_results.append(ml_result)
                except Exception as e:
                    logging.warning(f"ML scan failed for {repo_info.get('full_name', 'unknown')}: {e}")
                
                progress.advance(task)
        
        console.print(f"[green]✓ ML scan completed: {len(ml_results)}/{len(cloned_repos)} repos[/green]")
        
        if not ml_results:
            console.print("[yellow]Brak wyników ML[/yellow]")
            sys.exit(0)
        
        # Step 5: Compare results
        console.print(f"\n[bold blue]Krok 5/6: Porównanie wyników[/bold blue]")
        
        comparisons = []
        aggregate_stats = {
            "total_repos": len(ml_results),
            "total_resources": 0,
            "total_both_flagged": 0,
            "total_checkov_only": 0,
            "total_ml_only": 0,
            "total_neither": 0,
            "total_checkov_violations": 0,
            "total_ml_violations": 0,
            "avg_agreement_rate": 0,
            "avg_checkov_time": 0,
            "avg_ml_time": 0,
            "avg_speedup": 0,
        }
        
        for ml_result in ml_results:
            repo_name = ml_result["repository"]
            
            # Find matching Checkov result
            checkov_result = next(
                (r for r in checkov_results if r["repository"] == repo_name),
                None
            )
            
            if checkov_result:
                try:
                    comparison = comparator.compare_results(checkov_result, ml_result)
                    comparisons.append(comparison)
                    
                    # Aggregate stats
                    aggregate_stats["total_resources"] += comparison["agreement"]["total_resources"]
                    aggregate_stats["total_both_flagged"] += comparison["agreement"]["both_flagged"]
                    aggregate_stats["total_checkov_only"] += comparison["agreement"]["checkov_only"]
                    aggregate_stats["total_ml_only"] += comparison["agreement"]["ml_only"]
                    aggregate_stats["total_neither"] += comparison["agreement"]["neither_flagged"]
                    aggregate_stats["total_checkov_violations"] += checkov_result["statistics"]["failed"]
                    aggregate_stats["total_ml_violations"] += ml_result["statistics"]["high_risk"] + ml_result["statistics"]["medium_risk"]
                    aggregate_stats["avg_agreement_rate"] += comparison["agreement"]["agreement_rate"]
                    aggregate_stats["avg_checkov_time"] += comparison["speed"]["checkov_seconds"]
                    aggregate_stats["avg_ml_time"] += comparison["speed"]["ml_seconds"]
                    aggregate_stats["avg_speedup"] += comparison["speed"]["speedup_factor"]
                    
                except Exception as e:
                    logging.warning(f"Comparison failed for {repo_name}: {e}")
        
        if not comparisons:
            console.print("[yellow]Nie udało się porównać żadnych wyników[/yellow]")
            sys.exit(0)
        
        # Calculate averages
        n = len(comparisons)
        aggregate_stats["avg_agreement_rate"] /= n
        aggregate_stats["avg_checkov_time"] /= n
        aggregate_stats["avg_ml_time"] /= n
        aggregate_stats["avg_speedup"] /= n
        
        console.print(f"[green]✓ Compared {len(comparisons)} repositories[/green]")
        
        # Display aggregate summary
        from rich.table import Table
        
        table = Table(title="Aggregate Comparison Summary", show_header=True)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")
        
        table.add_row("Total repositories", str(aggregate_stats["total_repos"]))
        table.add_row("Total resources", str(aggregate_stats["total_resources"]))
        table.add_row("Both flagged", str(aggregate_stats["total_both_flagged"]))
        table.add_row("Checkov only", str(aggregate_stats["total_checkov_only"]))
        table.add_row("ML only", str(aggregate_stats["total_ml_only"]))
        table.add_row("Agreement rate", f"{aggregate_stats['avg_agreement_rate']*100:.1f}%")
        table.add_row("Avg Checkov time", f"{aggregate_stats['avg_checkov_time']:.2f}s")
        table.add_row("Avg ML time", f"{aggregate_stats['avg_ml_time']:.2f}s")
        table.add_row("Avg speedup", f"{aggregate_stats['avg_speedup']:.1f}x")
        
        console.print(table)
        
        # Step 6: Export results
        console.print(f"\n[bold blue]Krok 6/6: Eksport wyników[/bold blue]")
        
        # Export individual comparisons
        for comparison in comparisons:
            repo_name = comparison.get("metadata", {}).get("repository", "unknown")
            
            # Export comparison files
            exporter.export_comparison_json(comparison)
            exporter.export_comparison_csv(comparison)
            exporter.export_comparison_report(
                comparison,
                language=output_config.get("report_language", "pl")
            )
        
        # Export aggregate statistics
        import json
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        aggregate_path = Path(output_config.get("results_dir", "data/results")) / f"aggregate_comparison_{timestamp}.json"
        
        with open(aggregate_path, "w", encoding="utf-8") as f:
            json.dump({
                "timestamp": timestamp,
                "statistics": aggregate_stats,
                "repositories": [c.get("metadata", {}).get("repository", "unknown") for c in comparisons]
            }, f, indent=2, ensure_ascii=False)
        
        console.print(f"[green]✓ Exported aggregate: {aggregate_path.name}[/green]")
        
        # Generate aggregate charts
        if with_charts:
            console.print("\n[bold]Generating aggregate charts...[/bold]")
            
            # Use the first comparison for chart structure, but with aggregate data
            aggregate_comparison = comparisons[0].copy()
            aggregate_comparison["agreement"]["total_resources"] = aggregate_stats["total_resources"]
            aggregate_comparison["agreement"]["both_flagged"] = aggregate_stats["total_both_flagged"]
            aggregate_comparison["agreement"]["checkov_only"] = aggregate_stats["total_checkov_only"]
            aggregate_comparison["agreement"]["ml_only"] = aggregate_stats["total_ml_only"]
            aggregate_comparison["agreement"]["neither_flagged"] = aggregate_stats["total_neither"]
            aggregate_comparison["agreement"]["agreement_rate"] = aggregate_stats["avg_agreement_rate"]
            aggregate_comparison["speed"]["checkov_seconds"] = aggregate_stats["avg_checkov_time"]
            aggregate_comparison["speed"]["ml_seconds"] = aggregate_stats["avg_ml_time"]
            aggregate_comparison["speed"]["speedup_factor"] = aggregate_stats["avg_speedup"]
            
            chart_paths = visualizer.generate_all_charts(aggregate_comparison)
            console.print(f"[green]✓ Charts saved to data/charts/[/green]")
        
        # Cleanup cloned repos if requested
        if cleanup and output_config.get("cleanup_repos_after_scan", True):
            console.print("\n[yellow]Czyszczenie sklonowanych repozytoriów...[/yellow]")
            searcher.cleanup_all()
        
        # Display final summary
        console.print("\n" + "="*60)
        console.print(Panel.fit(
            f"[bold green]✓ Porównanie zakończone![/bold green]\n\n"
            f"Przeskanowano: {len(comparisons)} repozytoriów\n"
            f"Zasoby: {aggregate_stats['total_resources']}\n"
            f"Zgodność: {aggregate_stats['avg_agreement_rate']*100:.1f}%\n"
            f"Przyspieszenie ML: {aggregate_stats['avg_speedup']:.1f}x\n\n"
            f"Wyniki: data/results/\n"
            f"Raporty porównania: raport_porownania_*.md\n"
            f"Agregat: {aggregate_path.name}\n"
            f"{'Wykresy: data/charts/' if with_charts else ''}",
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


def main():
    """Entry point for console script."""
    cli(obj={})


if __name__ == "__main__":
    main()
