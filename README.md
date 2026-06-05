# Terraform Security Scanner

Narzędzie do automatycznego skanowania repozytoriów Terraform pod kątem błędów konfiguracji (misconfigurations) i luk w zabezpieczeniach. Projekt badawczy dla przedmiotu Cloud Safety.

## Opis

System wyszukuje repozytoria Terraform na GitHub, klonuje je lokalnie i przeprowadza analizę bezpieczeństwa używając narzędzia [Checkov](https://www.checkov.io/). Wyniki są eksportowane do formatów JSON, CSV oraz Markdown (polski raport).

### Kluczowe Funkcje

- 🔍 **Wyszukiwanie repozytoriów** na GitHub z filtrami (gwiazdki, tematy, język)
- 📥 **Automatyczne klonowanie** repozytoriów (shallow clone dla szybkości)
- 🛡️ **Skanowanie Checkov** - ponad 750 wbudowanych polityk bezpieczeństwa
- 📊 **Eksport wyników** - JSON, CSV, Markdown
- 📈 **Statystyki** - agregacja naruszeń, ranking problemów
- 🇵🇱 **Polski raport** - gotowy do wykorzystania w pracy
- 🔮 **Przygotowany na ML** - architektura umożliwiająca przyszłą integrację modeli ML

## Wymagania

- Python 3.10+
- Poetry (zarządzanie zależnościami)
- Git
- GitHub Personal Access Token

## Instalacja

### 1. Klonowanie repozytorium

```bash
git clone https://github.com/yourusername/terraform-misconfig.git
cd terraform-misconfig
```

### 2. Instalacja zależności

```bash
poetry install
```

### 3. Konfiguracja GitHub Token

Utwórz Personal Access Token na GitHub:
1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate new token
3. Zaznacz scope: `public_repo`, `read:org`
4. Skopiuj token

Ustaw zmienną środowiskową:

```bash
export GITHUB_TOKEN=your_token_here
```

Lub stwórz plik `.env`:

```bash
cp .env.example .env
# Edytuj .env i wpisz swój token
```

## Użycie

### Podstawowe Skanowanie

Wyszukaj i przeskanuj 100 repozytoriów Terraform (min. 50 gwiazdek):

```bash
poetry run terraform-scanner scan
```

### Dostosowane Parametry

```bash
poetry run terraform-scanner scan \
  --max-repos 50 \
  --min-stars 100 \
  --query "terraform aws language:HCL"
```

### Skanowanie Lokalnego Projektu

```bash
poetry run terraform-scanner scan-local ./path/to/terraform/project
```

### Informacje o Konfiguracji

```bash
poetry run terraform-scanner info
```

### Czyszczenie Sklonowanych Repozytoriów

```bash
poetry run terraform-scanner cleanup
```

## Konfiguracja

Edytuj `config.yaml` aby dostosować:

```yaml
github:
  max_repos: 100        # Liczba repozytoriów do przeskanowania
  min_stars: 50         # Minimalna liczba gwiazdek
  topics:
    - aws
    - terraform

scanning:
  frameworks:
    - terraform
  timeout_per_repo: 300  # Timeout w sekundach
  
output:
  report_language: "pl"  # "pl" lub "en"
  cleanup_repos_after_scan: true
```

## Struktura Projektu

```
terraform-misconfig/
├── src/scanner/              # Główny kod aplikacji
│   ├── github_searcher.py    # Wyszukiwanie i klonowanie repos
│   ├── checkov_runner.py     # Uruchamianie Checkov
│   └── exporter.py           # Eksport wyników
│
├── scripts/
│   └── main.py               # CLI entry point
│
├── data/
│   ├── repos/                # Sklonowane repozytoria (temp)
│   ├── results/              # Wyniki skanowania
│   │   ├── checkov_scans_*.json
│   │   ├── violations_*.csv
│   │   ├── summary_*.csv
│   │   └── raport_skanowania_*.md
│   └── reports/
│
├── config.yaml               # Konfiguracja
└── pyproject.toml           # Poetry dependencies
```

## Wyniki Skanowania

### JSON (Szczegółowe Wyniki)

```json
{
  "metadata": {
    "generated_at": "2026-06-05T20:30:00Z",
    "total_repositories": 100,
    "scanner": "Checkov"
  },
  "results": [
    {
      "repository": "hashicorp/terraform-aws-modules",
      "statistics": {
        "passed": 120,
        "failed": 15,
        "pass_rate": 0.889
      },
      "violations": [...]
    }
  ]
}
```

### CSV (Violations)

| repository | check_id | severity | resource_type | file_path |
|------------|----------|----------|---------------|-----------|
| repo1 | CKV_AWS_20 | HIGH | aws_s3_bucket | main.tf |

### Markdown (Raport w Języku Polskim)

Kompletny raport zawierający:
- Podsumowanie wykonawcze
- Statystyki ogólne
- Rozkład naruszeń według wagi
- Top 10 najczęstszych problemów
- Szczegółowe wyniki per repozytorium
- Przykładowe naruszenia z rozwiązaniami
- Wnioski i zalecenia

## Przykładowe Wyniki

### Najczęstsze Problemy Wykrywane przez Checkov

1. **CKV_AWS_20** - S3 Bucket bez blokady publicznego dostępu
2. **CKV_AWS_19** - Niezaszyfrowana baza danych
3. **CKV_AWS_21** - Security group otwiera port 22 na 0.0.0.0/0
4. **CKV_AWS_24** - Security group otwiera port 3389 (RDP)
5. **CKV_AWS_41** - IAM policy z wildcard permissions

### Przykładowa Statystyka

```
Przeskanowano: 100 repozytoriów
Pliki Terraform: 4,523
Sprawdzenia: 234,567
Zaliczone: 189,234 (80.7%)
Niezaliczone: 45,333 (19.3%)

Naruszenia według wagi:
  CRITICAL: 234
  HIGH: 1,567
  MEDIUM: 12,345
  LOW: 31,187
```

## Przyszłe Rozszerzenia (ML Integration)

Projekt jest przygotowany na integrację z modelami uczenia maszynowego:

### Planowane Funkcje

1. **Istniejące Modele:**
   - Integracja z [NarahariRaghava/Pre-Deployment-Detection](https://github.com/NarahariRaghava/Pre-Deployment-Detection-of-Terraform-Security-Misconfigurations-Using-Machine-Learning)
   - Random Forest classifier (81% accuracy)
   - 17 security indicators

2. **Porównanie Checkov vs ML:**
   - Detection overlap analysis
   - False positive comparison
   - Speed benchmarks
   - Complementary approach

3. **Architektura:**
   ```
   src/scanner/
   ├── ml_predictor.py      # ML model integration (TODO)
   └── comparator.py        # Checkov vs ML comparison (TODO)
   ```

### Aktywacja ML (Przyszłość)

```yaml
# config.yaml
ml:
  enabled: true
  model_path: "external/ml_model"
  models:
    - random_forest
    - logistic_regression
```

```bash
poetry run terraform-scanner scan --with-ml --compare
```

## Metodologia Badawcza

### Proces Skanowania

1. **Search:** GitHub API z filtrowaniem (gwiazdki, język HCL, tematy)
2. **Clone:** Shallow clone (depth=1) dla optymalizacji czasu
3. **Scan:** Checkov z frameworkiem Terraform
4. **Parse:** Przetwarzanie JSON output
5. **Aggregate:** Statystyki i ranking naruszeń
6. **Export:** JSON, CSV, Markdown

### Metryki

- **Pass Rate:** % zaliczonych sprawdzeń
- **Severity Distribution:** Rozkład wag naruszeń
- **Top Violations:** Najczęstsze problemy
- **Scan Time:** Czas skanowania per repo

## Dla Pracy Dyplomowej

### Gotowe Treści

Ten projekt dostarcza:

✅ **Rozdział 2:** Statyczna analiza kodu Terraform za pomocą Checkov  
✅ **Sekcja 2.1:** Generowanie oznakowanego zestawu danych  
✅ **Tabele:** Statystyki, ranking naruszeń  
✅ **Wykresy:** Dane w CSV do wizualizacji  
✅ **Kod źródłowy:** Dobrze udokumentowany Python  

### Przyszłe Rozdziały (z ML)

📋 **Rozdział 3:** Porównanie Checkov z modelami ML  
📋 **Sekcja 3.1:** Accuracy vs Speed analysis  
📋 **Sekcja 3.2:** False positive comparison  

## Rozwiązywanie Problemów

### GitHub Rate Limit

```
Błąd: API rate limit exceeded
```

**Rozwiązanie:** Poczekaj godzinę lub użyj tokena z większym limitem.

### Checkov Timeout

```
Błąd: Checkov scan timed out
```

**Rozwiązanie:** Zwiększ timeout w config.yaml:

```yaml
scanning:
  timeout_per_repo: 600  # 10 minut
```

### Brak Tokena GitHub

```
ERROR: GitHub token not set!
```

**Rozwiązanie:** Ustaw `GITHUB_TOKEN` w zmiennej środowiskowej.

## Licencja

MIT License - patrz LICENSE

## Autor

Konrad Springer  
Projekt: Cloud Safety - Wykrywanie błędów konfiguracji Terraform  
Uniwersytet: [Twoja Uczelnia]

## Przydatne Linki

- [Checkov Documentation](https://www.checkov.io/1.Welcome/What%20is%20Checkov.html)
- [Terraform Best Practices](https://www.terraform.io/docs/language/index.html)
- [AWS Security Best Practices](https://aws.amazon.com/architecture/security-identity-compliance/)
- [PyGithub](https://pygithub.readthedocs.io/)

## Contributing

Sugestie i pull requesty mile widziane! 

## Changelog

### v0.1.0 (2026-06-05)

- ✅ GitHub repository search
- ✅ Automatic cloning
- ✅ Checkov integration
- ✅ JSON/CSV/Markdown export
- ✅ Polish language reports
- ✅ CLI interface
- 📋 ML integration (planned)

---

**Powered by:**
- Python 3.10+
- Checkov
- Poetry
- Rich (Beautiful CLI)
