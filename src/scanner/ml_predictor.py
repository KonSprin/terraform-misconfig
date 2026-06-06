"""
ML-based Terraform Misconfiguration Predictor
==============================================

Integrates Random Forest model for detecting security misconfigurations.
Uses NarahariRaghava's pre-trained model and feature extraction.
"""

import sys
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import joblib

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

# Add external ML model to path
EXTERNAL_ML_PATH = Path(__file__).parent.parent.parent / "external" / "ml_model"
if str(EXTERNAL_ML_PATH) not in sys.path:
    sys.path.insert(0, str(EXTERNAL_ML_PATH))

try:
    # Import from external ML model
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "feature_extractor",
        EXTERNAL_ML_PATH / "src" / "feature_extractor.py"
    )
    feature_extractor_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(feature_extractor_module)
    
    extract_resource_blocks = feature_extractor_module.extract_resource_blocks
    extract_features = feature_extractor_module.extract_features
    explain_features = feature_extractor_module.explain_features
    
except Exception as e:
    logging.error(f"Failed to import external ML modules: {e}")
    logging.error(f"Make sure external/ml_model is cloned correctly")
    raise

logger = logging.getLogger(__name__)
console = Console()


class MLPredictor:
    """ML-based security misconfiguration predictor."""

    # Risk level mapping
    RISK_LEVELS = ["Low", "Medium", "High"]
    
    # Severity mapping to match Checkov
    SEVERITY_MAP = {
        "High": "HIGH",
        "Medium": "MEDIUM",
        "Low": "LOW"
    }

    def __init__(self, model_path: str = "external/ml_model", model_type: str = "random_forest"):
        """
        Initialize ML predictor.

        Args:
            model_path: Path to external ML model directory
            model_type: Model to use (random_forest, logistic_regression, decision_tree)
        """
        self.model_path = Path(model_path)
        self.model_type = model_type
        
        # Model file mapping
        model_files = {
            "random_forest": "randomforest.joblib",
            "logistic_regression": "logisticregression.joblib",
            "decision_tree": "decisiontree.joblib"
        }
        
        if model_type not in model_files:
            raise ValueError(f"Unknown model type: {model_type}. Choose from {list(model_files.keys())}")
        
        # Load model
        model_file = self.model_path / "outputs" / "models" / model_files[model_type]
        
        if not model_file.exists():
            raise FileNotFoundError(
                f"Model file not found: {model_file}\n"
                f"Make sure external/ml_model is cloned and contains trained models."
            )
        
        try:
            self.model_data = joblib.load(model_file)
            self.model = self.model_data["model"]
            self.label_encoder = self.model_data["label_encoder"]
            
            logger.info(f"Loaded ML model: {model_type}")
            console.print(f"[green]✓[/green] ML model loaded: {model_type}")
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise

    def extract_tf_resources(self, tf_content: str) -> List[Dict]:
        """
        Extract resource blocks from Terraform content.

        Args:
            tf_content: Raw Terraform file content

        Returns:
            List of resource blocks with metadata
        """
        try:
            resources = extract_resource_blocks(tf_content)
            return resources
        except Exception as e:
            logger.error(f"Failed to extract resources: {e}")
            return []

    def predict_single(self, resource_snippet: str) -> Dict:
        """
        Predict risk for a single resource.

        Args:
            resource_snippet: Terraform resource code snippet

        Returns:
            Prediction result dictionary
        """
        try:
            # Extract features (17 binary indicators)
            features = extract_features(resource_snippet)
            
            # Convert to feature vector
            feature_vector = [[features[f] for f in sorted(features.keys())]]
            
            # Predict
            prediction = self.model.predict(feature_vector)[0]
            probabilities = self.model.predict_proba(feature_vector)[0]
            
            # Map to risk levels
            risk_level = self.label_encoder.inverse_transform([prediction])[0]
            
            # Build probability dict
            prob_dict = {}
            for idx, prob in enumerate(probabilities):
                level = self.label_encoder.inverse_transform([idx])[0]
                prob_dict[level] = round(float(prob), 4)
            
            # Get explanation
            reason = explain_features(features)
            
            # Get fired features
            features_fired = [k for k, v in features.items() if v == 1]
            
            return {
                "risk_level": risk_level,
                "severity": self.SEVERITY_MAP[risk_level],
                "confidence": round(float(max(probabilities)), 4),
                "probabilities": prob_dict,
                "features": features,
                "features_fired": features_fired,
                "reason": reason if reason else "No high-risk indicators detected."
            }
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return {
                "risk_level": "Unknown",
                "severity": "UNKNOWN",
                "confidence": 0.0,
                "probabilities": {},
                "features": {},
                "features_fired": [],
                "reason": f"Prediction error: {str(e)}"
            }

    def scan_file(self, file_path: Path) -> List[Dict]:
        """
        Scan a single Terraform file.

        Args:
            file_path: Path to .tf file

        Returns:
            List of predictions per resource
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                tf_content = f.read()
            
            # Extract resources
            resources = self.extract_tf_resources(tf_content)
            
            predictions = []
            for resource in resources:
                prediction = self.predict_single(resource["snippet"])
                
                predictions.append({
                    "file": file_path.name,
                    "file_path": str(file_path),
                    "resource_type": resource["resource_type"],
                    "resource_name": resource["resource_name"],
                    "full_resource_name": f"{resource['resource_type']}.{resource['resource_name']}",
                    **prediction
                })
            
            return predictions
            
        except Exception as e:
            logger.error(f"Failed to scan file {file_path}: {e}")
            return []

    def scan_repository(self, repo_path: Path, repo_name: str = None) -> Dict:
        """
        Scan entire repository with ML model.

        Args:
            repo_path: Path to repository
            repo_name: Repository name (for reporting)

        Returns:
            Scan results dictionary
        """
        if not repo_name:
            repo_name = repo_path.name
        
        console.print(f"\n[cyan]Scanning {repo_name} with ML ({self.model_type})...[/cyan]")
        start_time = datetime.now()
        
        # Find all .tf files
        tf_files = list(repo_path.rglob("*.tf"))
        # Exclude .terraform directory
        tf_files = [f for f in tf_files if ".terraform" not in str(f)]
        
        if not tf_files:
            console.print(f"[yellow]⚠[/yellow] No Terraform files found in {repo_path}")
            return self._empty_result(repo_name, start_time)
        
        all_predictions = []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        ) as progress:
            task = progress.add_task(
                f"[cyan]ML scanning {len(tf_files)} files...", 
                total=len(tf_files)
            )
            
            for tf_file in tf_files:
                predictions = self.scan_file(tf_file)
                all_predictions.extend(predictions)
                progress.update(task, advance=1)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Calculate statistics
        scan_result = self._build_result(
            repo_name, all_predictions, len(tf_files), duration
        )
        
        # Display summary
        self._display_summary(scan_result)
        
        console.print(f"[green]✓[/green] ML scan completed in {duration:.1f}s")
        
        return scan_result

    def _empty_result(self, repo_name: str, start_time: datetime) -> Dict:
        """Generate empty result for repos with no TF files."""
        duration = (datetime.now() - start_time).total_seconds()
        return {
            "repository": repo_name,
            "model": self.model_type,
            "scan_date": datetime.now().isoformat(),
            "duration_seconds": round(duration, 2),
            "terraform_files_scanned": 0,
            "predictions": [],
            "statistics": {
                "total_resources": 0,
                "high_risk": 0,
                "medium_risk": 0,
                "low_risk": 0,
            }
        }

    def _build_result(
        self, 
        repo_name: str, 
        predictions: List[Dict], 
        tf_file_count: int,
        duration: float
    ) -> Dict:
        """Build scan result dictionary."""
        
        # Count by risk level
        high_count = sum(1 for p in predictions if p["risk_level"] == "High")
        medium_count = sum(1 for p in predictions if p["risk_level"] == "Medium")
        low_count = sum(1 for p in predictions if p["risk_level"] == "Low")
        
        return {
            "repository": repo_name,
            "model": self.model_type,
            "scan_date": datetime.now().isoformat(),
            "duration_seconds": round(duration, 2),
            "terraform_files_scanned": tf_file_count,
            "predictions": predictions,
            "statistics": {
                "total_resources": len(predictions),
                "high_risk": high_count,
                "medium_risk": medium_count,
                "low_risk": low_count,
            }
        }

    def _display_summary(self, scan_result: Dict):
        """Display scan summary in console."""
        from rich.table import Table
        
        stats = scan_result["statistics"]
        
        table = Table(title=f"ML Scan Summary: {scan_result['repository']}")
        table.add_column("Metric", style="cyan", no_wrap=True)
        table.add_column("Value", style="magenta")
        
        table.add_row("Model", self.model_type)
        table.add_row("Terraform files", str(scan_result["terraform_files_scanned"]))
        table.add_row("Total resources", str(stats["total_resources"]))
        table.add_row("High risk", f"[red]{stats['high_risk']}[/red]")
        table.add_row("Medium risk", f"[yellow]{stats['medium_risk']}[/yellow]")
        table.add_row("Low risk", f"[green]{stats['low_risk']}[/green]")
        table.add_row("Duration", f"{scan_result['duration_seconds']}s")
        
        console.print(table)
        
        # Show risk breakdown
        if stats["high_risk"] > 0 or stats["medium_risk"] > 0:
            console.print("\n[bold]Risk Breakdown:[/bold]")
            if stats["high_risk"] > 0:
                console.print(f"  [red]HIGH:[/red] {stats['high_risk']}")
            if stats["medium_risk"] > 0:
                console.print(f"  [yellow]MEDIUM:[/yellow] {stats['medium_risk']}")
            if stats["low_risk"] > 0:
                console.print(f"  [green]LOW:[/green] {stats['low_risk']}")
