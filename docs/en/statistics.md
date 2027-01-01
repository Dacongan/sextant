# Statistics

Distributions (normal, t, χ² and F and their inverses; binomial, Poisson and exponential), descriptive statistics, confidence intervals, hypothesis tests and least-squares fits. Intervals and tests accept the data or only its summary (mean, s, n).

!!! formula "In formulas"

    $$\bar x = \frac{1}{n}\sum x_i \qquad s = \sqrt{\frac{\sum (x_i - \bar x)^2}{n - 1}} \qquad \mu = \bar x \pm t_{\,1-\alpha/2,\;n-1}\,\frac{s}{\sqrt n}$$

    The least-squares line $y = m\,x + b$:

    $$m = \frac{\sum (x_i - \bar x)(y_i - \bar y)}{\sum (x_i - \bar x)^2} \qquad b = \bar y - m\,\bar x \qquad r^2 = 1 - \frac{\sum (y_i - m x_i - b)^2}{\sum (y_i - \bar y)^2}$$

    The discrete distributions and the exponential one:

    $$\underbrace{\binom{n}{k}p^k(1-p)^{n-k}}_{\text{binomial}} \qquad \underbrace{\frac{\lambda^k e^{-\lambda}}{k!}}_{\text{Poisson}} \qquad \underbrace{P(X > x) = e^{-\lambda x}}_{\text{exponential}}$$

| Type | Result |
|---|---|
| `normal(1.96)` | `P(Z ≤ 1.96) = 0.975`, the right tail, two tails and the density (`mu=`, `sigma=` for another normal) |
| `zq(0.975)`, `tq(0.975, 10)` | `1.96`, `2.2281`: the value with P(X ≤ q) = p (also `chi2q` and `fq`) |
| `t_dist(2, 5)`, `chi2(3, 4)`, `f_dist(2, 3, 4)` | probabilities of t, χ² and F |
| `binomial(2, 5, 0.3)` | `P(X = 2) = 0.3087`, P(X ≤ 2) term by term, the tails, the mean and the variance (k, n, p) |
| `poisson(3, 2.5)` | the same with a Poisson of mean 2.5 |
| `exponential(1.5, 2)` | P(X > 1.5), P(X ≤ 1.5) and the density with rate λ = 2 (mean 0.5) |
| `mean(R)`, `stdev(R)` | the mean and the sample standard deviation (n − 1) of a column, with its unit and its ± |
| `describe([4.1, 3.9, 4.3, 4.0])` | n, mean, s, s², standard error, quartiles, minimum and maximum |
| `ci_mean(data)` or `ci_mean(mean=4.1, s=0.2, n=10)` | confidence interval of the mean (z if you give `sigma=`, otherwise t); also `ci_proportion` and `ci_variance` |
| `test_mean(data, mu0=4, alt='>')` | statistic, p-value, critical region and whether H₀ is rejected (`alpha=0.05`) |
| `test_proportion`, `test_variance`, `test_two_means`, `test_two_variances` | the other tests (`equal_var=False` for Welch) |
| `anova([5.1, 4.9, 5.3], [5.6, 5.8, 5.5], [5.0, 5.2, 4.8])` | one-way ANOVA: means, sums of squares, F, p-value and whether the hypothesis that all the means are equal is rejected (`alpha=0.05`) |
| `fit_linear([1 2.1; 2 3.9; 3 6.2; 4 7.8])` | `y = 1.94*x + 0.15`, m and b ± standard error, intervals, r and r² |
| `fit_poly(x, y, degree=2)` | least-squares polynomial |
| `fit_exp(x, y)`, `fit_power(x, y)` | y = a·e^(b·x) and y = a·x^b, linearizing ln y |
| `fit('a*exp(-b*x) + c', x, y, p0=[4, 1, 1])` | any model, with `curve_fit` |
| `fit_linear(I, V, weighted=True)` | weights with 1/u², with the uncertainty of each y reading (works in every fit) |
| `f.m`, `f.se_m` | the slope of `f = fit_linear(I, V)` and its standard error, with their unit (`f.b`, `f.a0`…) |
| `fit_plot(f, file='fit.pdf')` | points with their bars and curve of the fit; `Ctrl+G` opens it in the viewer |
| `data_table(V, I, R)` | the table of the data, with units and ± (`digits=2` to show 2 digits) |
| `d = columns('data.csv')` | reads the columns of a CSV: `d.t`, `d.T`… from the header, or `d.c0`, `d.c1`… |

- Data go as a list (`[1, 2, 3]`), a row (`[1 2 3]`) or a column (`[1; 2; 3]`). In the fits you can paste a two-column matrix, x and y.
- **Columns with a unit** (`[1.02, 2.05] [V]`) work in the fits, and each parameter comes out with its own. See [Columns of data](sheet.md#columns-of-data).
- **The standard error comes from the scatter** of the points around the curve, also when weighting. What comes from propagating the ± of the data is something else, and goes apart, in the column “± from the bars”.
- **The ± of `f.m` is the larger of the two**, and a warning says which one and how much the other is. They are not added, because the scatter already includes the error of each reading. If the scatter wins, it counts as one more input, “f (scatter)”, in everything you calculate afterwards, and it moves all the parameters of the fit together: in `f.m*x + f.b` their errors compensate as they should. If the data have no ±, `f.m` carries the standard error.
- **With as many points as parameters** (a line with two) there is no standard error: `f.m` carries the one from the bars. Without ±, that fit gives an error.
- **Without `weighted=True`, the error bars do not change the fit.** Weighting uses only the uncertainty of each y reading: not that of x, nor `common(...)`. The result always says which one was used. With weights, s is replaced by χ²/ν, which should be close to 1 if the uncertainties are realistic.
- `alt` is `'two-sided' (or `'≠'`), `'<'` or `'>'`; `conf=0.99` changes the confidence level.
- `anova` assumes normal, independent data with the same variance in every group: Sextant does not check it.
- The steps of `binomial`, `poisson`, `exponential` and `anova` are also exported to LaTeX.
- `columns` accepts `,`, `;` or tab as separator; with `;` or tab, also the decimal comma.
- If a column has missing cells in the middle, it says which rows they are and shows "—" in their place, so that each value stays in its row. Row-by-row calculations keep the gap there, and `mean` or `stdev` say which rows are missing instead of giving a partial number. The fits and their plots use only the complete rows, and say how many are left out. A column may be shorter at the end.
