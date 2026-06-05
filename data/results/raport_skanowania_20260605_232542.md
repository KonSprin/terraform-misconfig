# Raport Analizy Bezpieczeństwa Terraform

**Data wygenerowania:** 2026-06-05 23:25:42  
**Narzędzie:** Checkov  
**Projekt:** Wykrywanie błędów konfiguracji w plikach Terraform

---

## Podsumowanie Wykonawcze

Przeprowadzono analizę bezpieczeństwa **5 repozytoriów** Terraform pobranych z GitHub, 
zawierających łącznie **1118 plików .tf**. Użyto narzędzia Checkov do statycznej 
analizy kodu pod kątem błędów konfiguracji (misconfigurations) i luk w zabezpieczeniach.

### Statystyki Ogólne

| Metryka | Wartość |
|---------|---------|
| Przeskanowane repozytoria | 5 |
| Pliki Terraform (.tf) | 1118 |
| Łącznie sprawdzeń | 5,556 |
| Sprawdzenia zaliczone | 3,147 (56.6%) |
| Sprawdzenia niezaliczone | 2,345 (42.2%) |
| Średni wskaźnik zaliczalności | 56.6% |
| Całkowity czas skanowania | 60.2s |
| Średni czas na repozytorium | 12.0s |

---

## Wykryte Naruszenia według Wagi

Checkov klasyfikuje błędy konfiguracji według poziomu wagi (severity). Poniżej przedstawiono 
rozkład wykrytych naruszeń:

| Waga | Liczba Naruszeń | Opis |
|------|----------------|------|
| **KRYTYCZNA** | 1 | Krytyczne luki wymagające natychmiastowej naprawy |
| **WYSOKA** | 121 | Poważne problemy bezpieczeństwa |
| **ŚREDNIA** | 2223 | Umiarkowane zagrożenia |
| **NISKA** | 0 | Mniejsze problemy i najlepsze praktyki |
| **INFO** | 0 | Informacyjne ostrzeżenia |

**Suma:** 2345 naruszeń

### Wizualizacja Rozkładu

```
CRITICAL: █ (1)
HIGH:     ████████████ (121)
MEDIUM:   ██████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████ (2223)
LOW:      █ (0)
```

---

## Top 10 Najczęstszych Naruszeń

Poniższa tabela przedstawia 10 najczęściej występujących błędów konfiguracji 
wykrytych przez Checkov:

| # | Check ID | Nazwa | Waga | Wystąpienia | Repozytoria |
|---|----------|-------|------|-------------|-------------|
| 1 | `CKV_AWS_382` | Ensure no security groups allow egress from 0.0.0.0:0 to port -1 | MEDIUM | 244 | 3 |
| 2 | `CKV_AWS_79` | Ensure Instance Metadata Service Version 1 is not enabled | MEDIUM | 201 | 4 |
| 3 | `CKV_AWS_126` | Ensure that detailed monitoring is enabled for EC2 instances | MEDIUM | 199 | 4 |
| 4 | `CKV_AWS_135` | Ensure that EC2 is EBS optimized | MEDIUM | 199 | 4 |
| 5 | `CKV2_AWS_41` | Ensure an IAM role is attached to EC2 instance | MEDIUM | 199 | 4 |
| 6 | `CKV_AWS_8` | Ensure all data stored in the Launch configuration or instance Elastic Blocks Store is securely encrypted | MEDIUM | 195 | 4 |
| 7 | `CKV_AWS_260` | Ensure no security groups allow ingress from 0.0.0.0:0 to port 80 | MEDIUM | 126 | 3 |
| 8 | `CKV_AWS_24` | Ensure no security groups allow ingress from 0.0.0.0:0 to port 22 | MEDIUM | 117 | 2 |
| 9 | `CKV2_AWS_62` | Ensure S3 buckets should have event notifications enabled | MEDIUM | 56 | 3 |
| 10 | `CKV2_AWS_61` | Ensure that an S3 bucket has a lifecycle configuration | MEDIUM | 56 | 3 |

---

## Szczegółowe Wyniki według Repozytoriów

### Podsumowanie Tabelaryczne

| Repozytorium | Pliki .tf | Sprawdzenia | Zaliczone | Niezaliczone | Wskaźnik | Czas [s] |
|--------------|-----------|-------------|-----------|--------------|----------|----------|
| sidpalas/devops-directive-terraform-course | 28 | 490 | 237 | 253 | 48.4% | 7.8 |
| stacksimplify/hashicorp-certified-terraform-associate | 890 | 3922 | 2077 | 1845 | 53.0% | 13.7 |
| cattle-ops/terraform-aws-gitlab-runner | 54 | 308 | 244 | 0 | 79.2% | 19.4 |
| OP5dev/TF-via-PR | 23 | 60 | 26 | 34 | 43.3% | 9.7 |
| tensult/terraform | 123 | 776 | 563 | 213 | 72.5% | 9.6 |


---

## Przykładowe Naruszenia

### Przykład 1: Niezabezpieczona Grupa Bezpieczeństwa (Security Group)

Jednym z najczęstszych problemów jest otwarcie portów SSH (22) lub RDP (3389) 
dla całego Internetu (0.0.0.0/0):

```hcl
resource "aws_security_group" "example" {
  name = "allow_ssh"
  
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]  # ⚠️ NIEBEZPIECZNE
  }
}
```

**Rozwiązanie:** Ograniczenie dostępu do konkretnych adresów IP:

```hcl
cidr_blocks = ["10.0.0.0/8"]  # ✓ Tylko sieć wewnętrzna
```

### Przykład 2: Publiczny Bucket S3

```hcl
resource "aws_s3_bucket" "data" {
  bucket = "company-data"
  acl    = "public-read"  # ⚠️ NIEBEZPIECZNE
}
```

**Rozwiązanie:** Użycie prywatnego ACL:

```hcl
acl = "private"  # ✓ Bezpieczne
```

---

## Wnioski

### Kluczowe Obserwacje

1. **Wysoki odsetek naruszeń:** {total_failed/total_checks*100:.1f}% sprawdzeń nie zostało zaliczonych, 
   co wskazuje na znaczną potrzebę poprawy praktyk bezpieczeństwa w kodzie IaC.

2. **Najczęstsze problemy:** Błędy konfiguracji dotyczą głównie:
   - Otwartych grup bezpieczeństwa (security groups)
   - Publicznych zasobów (S3, RDS)
   - Braku szyfrowania
   - Zbyt szerokich uprawnień IAM

3. **Automatyzacja kluczowa:** Narzędzie Checkov skutecznie wykrywa błędy konfiguracji 
   przed wdrożeniem, co jest kluczowe dla podejścia DevSecOps.

### Zalecenia

1. **Integracja z CI/CD:** Włączenie Checkov do pipeline'u CI/CD zapobiegnie 
   wdrożeniu zasobów z krytycznymi lukami.

2. **Custom Policies:** Tworzenie niestandardowych polityk w Pythonie lub YAML 
   dla specyficznych wymagań organizacji.

3. **Szkolenia:** Edukacja zespołów DevOps w zakresie bezpieczeństwa IaC.

4. **Przyszłość - ML:** Integracja modeli uczenia maszynowego może poprawić 
   wykrywanie nietypowych wzorców konfiguracji.

---

## Metodologia

### Proces Skanowania

1. **Wyszukiwanie repozytoriów:** Użyto GitHub API do wyszukania repozytoriów 
   Terraform z filtrowaniem według liczby gwiazdek (min. 50 ⭐).

2. **Klonowanie:** Shallow clone (depth=1) repozytoriów w celu oszczędności czasu i przestrzeni.

3. **Skanowanie:** Uruchomienie Checkov z frameworkiem Terraform:
   ```bash
   checkov --directory <repo> --framework terraform --output json
   ```

4. **Analiza:** Przetworzenie wyników JSON i agregacja statystyk.

5. **Eksport:** Generowanie raportów w formatach JSON, CSV i Markdown.

### Narzędzia

- **Checkov** v3.2.533 - statyczna analiza kodu IaC
- **Python** 3.10+ - automatyzacja procesu
- **GitHub API** - wyszukiwanie repozytoriów
- **Git** - klonowanie repozytoriów

---

## Dane Surowe

Pełne dane w formacie JSON i CSV dostępne w katalogu `data/results/`.

### Pliki Wyjściowe

- `checkov_scans_*.json` - szczegółowe wyniki skanowania
- `violations_*.csv` - lista wszystkich naruszeń
- `summary_*.csv` - podsumowanie statystyk
- `raport_skanowania_*.md` - ten raport

---

**Koniec raportu**

*Wygenerowano automatycznie przez Terraform Security Scanner*  
*Projekt badawczy: Cloud Safety - Uniwersytet*
