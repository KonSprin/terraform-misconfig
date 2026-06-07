# Terraform Security Scanner

Narzędzie do automatycznego skanowania repozytoriów Terraform pod kątem błędów konfiguracji i problemów bezpieczeństwa. Projekt powstał w ramach przedmiotu Cloud Safety.

## O projekcie

Aplikacja wyszukuje repozytoria Terraform na GitHub, klonuje je lokalnie i analizuje przy pomocy Checkov. Wyniki zapisuje w formatach JSON, CSV oraz Markdown.

Projekt może być wykorzystany jako narzędzie badawcze, baza do pracy dyplomowej albo punkt wyjścia do dalszej rozbudowy, na przykład o modele ML.

## Najważniejsze funkcje

- wyszukiwanie repozytoriów Terraform na GitHub
- filtrowanie po liczbie gwiazdek, tematach i zapytaniu
- automatyczne klonowanie repozytoriów
- skanowanie bezpieczeństwa za pomocą Checkov
- eksport wyników do JSON, CSV i Markdown
- generowanie raportu po polsku
- agregacja statystyk i najczęstszych naruszeń

## Wymagania

- Python 3.10 lub nowszy
- Poetry
- Git
- GitHub Personal Access Token

## Instalacja

### Klonowanie repozytorium

```bash
git clone https://github.com/KonSprin/terraform-misconfig
cd terraform-misconfig
```

### Instalacja zależności

```bash
poetry install
```

### Klonowanie repozytorium z modelem ML

```bash
mkdir external
cd external
git clone https://github.com/NarahariRaghava/Pre-Deployment-Detection-of-Terraform-Security-Misconfigurations-Using-Machine-Learning.git
mv Pre-Deployment-Detection-of-Terraform-Security-Misconfigurations-Using-Machine-Learning/ ml_model
```

### Konfiguracja tokena GitHub

Utwórz Personal Access Token w ustawieniach GitHub i ustaw go jako zmienną środowiskową:

```bash
export GITHUB_TOKEN=your_token_here
```

Możesz też skopiować plik `.env.example` do `.env` i wpisać tam token.

## Użycie

### Domyślne skanowanie

```bash
poetry run terraform-scanner scan
```

### Własne parametry

```bash
poetry run terraform-scanner scan \
  --max-repos 50 \
  --min-stars 100 \
  --query "terraform aws language:HCL"
```

### Skanowanie lokalnego projektu

```bash
poetry run terraform-scanner scan-local ./path/to/project
```

### Informacje o konfiguracji

```bash
poetry run terraform-scanner info
```

### Usuwanie pobranych repozytoriów

```bash
poetry run terraform-scanner cleanup
```

## Konfiguracja

Najważniejsze ustawienia znajdują się w pliku `config.yaml`.

Przykład:

```yaml
github:
  max_repos: 100
  min_stars: 50
  topics:
    - aws
    - terraform

scanning:
  frameworks:
    - terraform
  timeout_per_repo: 300

output:
  report_language: "pl"
  cleanup_repos_after_scan: true
```

## Struktura projektu

```text
terraform-misconfig/
├── src/scanner/
│   ├── github_searcher.py
│   ├── checkov_runner.py
│   └── exporter.py
├── scripts/
│   └── main.py
├── data/
│   ├── repos/
│   ├── results/
│   └── reports/
├── config.yaml
└── pyproject.toml
```

## Wyniki

Po zakończeniu skanowania narzędzie generuje:

- JSON z pełnymi wynikami
- CSV z listą naruszeń
- CSV z podsumowaniem
- raport Markdown w języku polskim

Raport zawiera między innymi:

- podsumowanie wyników
- statystyki ogólne
- rozkład naruszeń według wagi
- najczęstsze problemy
- wyniki dla poszczególnych repozytoriów
- wnioski i zalecenia

## Przykładowe problemy wykrywane przez Checkov

- publicznie dostępne zasoby S3
- brak szyfrowania baz danych
- zbyt otwarte security group
- niebezpieczne reguły IAM
- błędne ustawienia sieci i dostępu

## Plan rozwoju

Projekt jest przygotowany do dalszej rozbudowy o modele uczenia maszynowego.

Planowane elementy:

- integracja modeli ML do wykrywania misconfigurations
- porównanie wyników Checkov i ML
- analiza false positives
- benchmark szybkości i skuteczności

## Metodologia

Proces działania wygląda następująco:

1. wyszukiwanie repozytoriów na GitHub
2. klonowanie repozytoriów lokalnie
3. skanowanie przy pomocy Checkov
4. parsowanie wyników
5. agregacja statystyk
6. eksport raportów

## Licencja

MIT License

## Autor

Konrad Springer
Miłosz Trzop

## Przydatne linki

- [Checkov Documentation](https://www.checkov.io/1.Welcome/What%20is%20Checkov.html)
- [Terraform Best Practices](https://www.terraform.io/docs/language/index.html)
- [AWS Security Best Practices](https://aws.amazon.com/architecture/security-identity-compliance/)
- [PyGithub](https://pygithub.readthedocs.io/)
