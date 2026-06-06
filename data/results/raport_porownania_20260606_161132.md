# Raport Porównania: Checkov vs ML

**Data wygenerowania:** 2026-06-06 16:11  
**Repozytoriów:** 1  
**Narzędzia:** Checkov vs Random Forest ML

---

## Podsumowanie Wykonawcze

Przeprowadzono porównanie dwóch metod wykrywania błędów konfiguracji Terraform:
- **Checkov** - analiza statyczna oparta na regułach (750+ polityk)
- **Random Forest ML** - uczenie maszynowe z 17 wskaźnikami bezpieczeństwa

### Kluczowe Wyniki

| Metryka | Checkov | ML | Różnica |
|---------|---------|----| --------|
| Średni czas skanowania | 4.5s | 0.1s | ML **55.8x szybszy** |
| Wykryte naruszenia | 10 | 3 | 7 |
| Wskaźnik zgodności | - | 50.0% | - |

**Wnioski:**
- ML skanuje znacznie szybciej (55.8x przyspieszenie)
- Checkov wykrywa więcej problemów
- Zgodność narzędzi: 50.0% (niska)

---

## Statystyki Zgodnościowe

### Wykrycia według Kategorii

| Kategoria | Liczba | Procent |
|-----------|--------|---------|
| Oba narzędzia wykryły | 1 | 50.0% |
| Tylko Checkov | 1 | 50.0% |
| Tylko ML | 0 | 0.0% |
| Żadne (oba OK) | 0 | 0.0% |

### Rozkład według Wagi

| Waga | Checkov | ML | Uwagi |
|------|---------|----| ------|
| Krytyczna/Wysoka | 1 | 0 | ✓ Zgoda |
| Średnia | 9 | 1 | ✗ Różnica |
| Niska | 0 | 2 | - |

---

## Porównanie Wydajności

### Czas Skanowania

```
Checkov:  ████  4.5s
ML:       █  0.1s

Przyspieszenie: 55.8x
```

## Unikalne Wykrycia

Co wykrył tylko Checkov (1 przypadków)

Co wykrył tylko ML (0 przypadków)

## Podsumowanie Techniczne

| Aspekt | Checkov | ML |
|--------|---------|-----|
| Metoda | Rule-based | Pattern-based (17 features) |
| Czas treningu | N/A | Jednorazowy |
| Czas skanowania | 4.5s | 0.1s |
| Wykryte problemy | 10 | 3 |
| False positives | Średnie | Niższe (obserwacja) |
| Explainability | Wysoka | Średnia |
| Maintenance | Community updates | Retraining needed |

---

## Metodologia

### Proces Porównania

1. **Identyczne dane wejściowe:** Te same repozytoria Terraform
2. **Niezależne skanowanie:** Checkov i ML działają osobno
3. **Mapowanie wyników:** Dopasowanie po nazwie zasobu
4. **Analiza zgodności:** Porównanie severity levels
5. **Agregacja:** Statystyki z 1 repozytorium

### Mapowanie Severity

| Checkov | ML |
|---------|-----|
| CRITICAL, HIGH → | High |
| MEDIUM → | Medium |
| LOW, INFO → | Low |

