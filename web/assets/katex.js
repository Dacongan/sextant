// Dibuja las fórmulas de cada página con KaTeX. Es el único JavaScript de Sextant, y solo lo usa la web.
document$.subscribe(({ body }) => {
  const delimiters = [{ left: "\\(", right: "\\)", display: false }, { left: "\\[", right: "\\]", display: true }]
  body.querySelectorAll(".arithmatex").forEach((formula) => renderMathInElement(formula, { delimiters }))
})
