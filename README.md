# LimpaDoc

Removes hidden traces from a document before you send it, always in a copy. Python, no dependencies.

[Ler em Português](README.pt-BR.md)

## Word

```
python -m limpadoc proposta.docx
```

Writes `proposta-limpo.docx` without author and company names, comments and tracked changes (changes are accepted). Hidden text is reported, not removed. Metadata inside pictures is not touched. The original is never changed.
