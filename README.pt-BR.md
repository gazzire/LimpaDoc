# LimpaDoc

Tira rastros escondidos de um documento antes de enviar, sempre numa cópia. Python, sem dependências.

[Read in English](README.md)

## Word

```
python -m limpadoc proposta.docx
```

Gera `proposta-limpo.docx` sem nome de autor e empresa, comentários e alterações marcadas (as alterações são aceitas). Texto oculto é avisado, não removido. Os dados dentro das fotos não são mexidos. O original nunca muda.
