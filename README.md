![LimpaDoc](capa-limpadoc-melhor-forte.gif)

# LimpaDoc

[![tests](https://github.com/gazzire/LimpaDoc/actions/workflows/tests.yml/badge.svg)](https://github.com/gazzire/LimpaDoc/actions/workflows/tests.yml)

Removes hidden traces from a document before you send it, always in a copy. Python, no dependencies.

[Ler em Português](README.pt-BR.md)

## Word

```
python -m limpadoc proposta.docx
```

Writes `proposta-limpo.docx` without author and company names, comments and tracked changes (changes are accepted). Hidden text is reported, not removed. Metadata inside pictures is not touched. The original is never changed.

## PDF

```
python -m limpadoc proposta.pdf
```

Blanks author and program names in a copy of the same size. Comments, and names kept inside compressed parts, are reported as NOT removed. Protected PDFs are refused.
