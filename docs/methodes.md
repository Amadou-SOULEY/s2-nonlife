# Méthodes

## Chain Ladder

Facteurs de développement pondérés par les volumes :

$$f_k = \frac{\sum_{i=1}^{n-k} C_{i,k+1}}{\sum_{i=1}^{n-k} C_{i,k}}$$

## Mack (1993)

Variance des facteurs individuels, extrapolation du dernier $\sigma^2$ par
$\min(\sigma_{n-2}^4/\sigma_{n-3}^2,\ \sigma_{n-3}^2,\ \sigma_{n-2}^2)$, erreur de prédiction par origine et totale.
Validation : triangle RAA, réserve 52 135 et erreur totale 26 909.

## Facteur de queue calibré

$$f_{queue} = 1 + \frac{BE^{publié}_{2016}}{C_{2016,10}}$$

## Best Estimate de sinistres

Les paiements futurs de la cellule $(i, k)$ tombent l'année calendaire $t = i + k - (n + 1)$
(rang $i$ et développement $k$ comptés à partir de 1). Flux $F_t$ majorés des frais de gestion,
actualisés en milieu d'année :

$$BE = (1 + u) \sum_{t \ge 1} F_t\, (1 + r_t)^{-(t - 0{,}5)}$$

Contrôle : la somme des BE par survenance égale le BE de l'échéancier.

## Risque de primes et de réserves (articles 115 à 117)

$$\sigma_s = \frac{\sqrt{\sigma_{p,s}^2 V_{p,s}^2 + 2 \cdot 0{,}5\, \sigma_{p,s}\sigma_{r,s} V_{p,s} V_{r,s} + \sigma_{r,s}^2 V_{r,s}^2}}{V_s}, \qquad
\sigma = \frac{1}{V}\sqrt{\sum_{s,t} \rho_{s,t}\, \sigma_s V_s\, \sigma_t V_t}, \qquad SCR = 3\, \sigma V$$

PR implicite des USP : solution de $\sqrt{PR^2 + CAT^2 + 2 \cdot 0{,}25\, PR \cdot CAT} = NL^{publié}$.

## SCR

$BSCR = \sqrt{x^\top \rho\, x}$ sur les modules marché, contrepartie, vie, santé, non-vie ;
$Op = \min(30\,\% \cdot BSCR,\ \max(Op_{primes}, Op_{provisions}))$ ;
$LAC_{DT} = -\min(\tau (BSCR + Op),\ IDP)$ ; $SCR = BSCR + Op + LAC_{DT}$.
Validation : SCR publié d'Abeille IARD & Santé (931 326 706 €) retrouvé à l'euro.

## Fonds propres éligibles (article 82)

$T2_e = \min(T2, 50\,\% \cdot SCR)$, $T3_e = \max(0, \min(T3, 15\,\% \cdot SCR, 50\,\% \cdot SCR - T2_e))$.

## Marge de risque

$$RM = CoC \sum_{t \ge 0} \lambda(t)\, \frac{SCR(t)}{(1 + r_{t+1})^{t+1}}$$

$SCR(t)$ : SCR de l'entreprise de référence (BSCR hors marché + Op) multiplié par le
reste à payer en début d'année $t$ rapporté au reste à payer initial.

Régime actuel : $CoC = 6\,\%$, $\lambda = 1$. Régime 2027 : $CoC = 4{,}75\,\%$, $\lambda(t) = \max(0{,}96^t, 0{,}5)$.
