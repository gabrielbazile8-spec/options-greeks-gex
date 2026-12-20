# Grecques des options et exposition gamma des dealers

*[English version](README.md)*

Deux choses dans un petit projet Python testé :
1. **Une bibliothèque Black-Scholes** qui calcule le prix des options et leurs « grecques », y compris les grecques de second ordre **vanna** et **charm**. Chaque formule est vérifiée en la comparant à une dérivée calculée numériquement (18 tests).
2. **L'exposition gamma et vanna des dealers (GEX)**, calculée sur la vraie chaîne d'options de SPY, l'ETF qui réplique le S&P 500 : le gamma par strike, le niveau de « zero-gamma » et ce que les couvertures des dealers impliquent pour le marché.

## 1. Les grecques
![Grecques](figures/fr/greeks.png)

| Grecque | Ce qu'elle mesure | Pourquoi c'est important |
|---|---|---|
| Delta | ∂V/∂S : la variation du prix de l'option quand le sous-jacent bouge | Le ratio de couverture |
| Gamma | ∂²V/∂S² : la variation du delta | La vitesse à laquelle il faut ajuster la couverture. Il est maximal à la monnaie, près de l'échéance |
| Vega | ∂V/∂σ | L'exposition à la volatilité implicite |
| **Vanna** | ∂Δ/∂σ = ∂Vega/∂S | Si la volatilité implicite change, le delta change aussi : il faut rajuster la couverture même si le prix n'a pas bougé |
| **Charm** | −∂Δ/∂T | Le delta dérive avec le simple passage du temps, ce qui force des ajustements à l'approche de l'échéance |

Plus l'échéance approche, plus le gamma, le vanna et le charm se concentrent autour du strike. C'est pour ça que les options de très court terme pèsent autant dans les flux de couverture.

**Vérification.** Pour chaque grecque, la formule exacte est comparée à une différence finie centrée, pour les calls comme pour les puts. Les tests vérifient aussi la parité call-put, $C - P = Se^{-qT} - Ke^{-rT}$, et un exemple classique du manuel de Hull.

## 2. L'exposition gamma des dealers sur SPY
![GEX](figures/fr/gex.png)

Photographie à la clôture du **18 décembre 2026** : SPY à 727,39 $, options expirant dans les 45 jours.

| Indicateur | Valeur |
|---|---|
| GEX total des dealers | **+2,78 Md$** de delta pour un mouvement de 1 % |
| Niveau de zero-gamma | **720,4**, soit 1,0 % sous le cours |
| Strike le plus positif / le plus négatif | 750 / 700 |
| Part du GEX venant de l'échéance la plus proche (21/12) | 32 % |
| Exposition vanna des dealers | +1,78 Md$ de delta pour +1 point de volatilité |

**Lecture.** Au-dessus d'environ 720,4, le GEX est positif. Pour rester couverts, les dealers vendent quand le marché monte et achètent quand il baisse, ce qui tend à **amortir** les mouvements. Sous ce niveau, le signe s'inverse : leurs couvertures suivent le mouvement et l'**amplifient**. Environ un tiers de l'exposition (32 %) vient d'une échéance à trois jours, donc ce profil peut changer vite.

### Méthode
- GEX d'un contrat = Γ × S² × 1 % × 100 (le multiplicateur) × l'open interest (le nombre de contrats ouverts).
- **Hypothèse sur les positions** : les dealers sont acheteurs des calls et vendeurs des puts, car les clients achètent les deux. C'est la convention publique habituelle, **pas une donnée observée**. En réalité, certains fonds vendent des calls, ce qui peut inverser le signe.
- Le profil recalcule le gamma comme si le cours était à d'autres niveaux, en gardant la volatilité implicite de chaque strike fixe.
- Taux sans risque : rendement des bons du Trésor américain à 13 semaines (4,29 %, Yahoo ^IRX), utilisé comme approximation.
- Dividende : 0. SPY a détaché son dividende le 18/12/2026 (2,337 $) et le prochain (attendu en mars 2027, SPY versant un dividende chaque trimestre) tombe après toutes les échéances étudiées.

### Limites
- Les données de Yahoo Finance sont gratuites, différées et non officielles. Les volatilités implicites sont celles calculées par Yahoo (méthode non documentée).
- L'open interest n'est mis à jour qu'une fois par jour.
- Les options SPY sont « américaines » (exerçables à tout moment). Elles sont évaluées ici comme des options européennes (Black-Scholes), une approximation courante pour des échéances courtes sans dividende.
- Seules les options SPY sont prises en compte, pas les options sur l'indice SPX ni sur les futures : l'analyse ne voit qu'une partie des couvertures.

## Reproduire les résultats
```bash
uv sync
uv run pytest -q                    # 18 tests
uv run python analysis.py --lang fr # graphiques en français dans figures/fr/
```

