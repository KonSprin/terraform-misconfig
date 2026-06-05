"""
Terraform Security Scanner
===========================

A tool for scanning Terraform repositories for security misconfigurations
using Checkov. Built for Cloud Safety curriculum research project.

Author: Konrad Springer
"""

__version__ = "0.1.0"
__author__ = "Konrad Springer"

from .github_searcher import GitHubSearcher
from .checkov_runner import CheckovRunner
from .exporter import DataExporter

__all__ = ["GitHubSearcher", "CheckovRunner", "DataExporter"]
