# LimpaDoc

[![tests](https://github.com/gazzire/LimpaDoc/actions/workflows/tests.yml/badge.svg)](https://github.com/gazzire/LimpaDoc/actions/workflows/tests.yml)

Tira rastros escondidos de um documento antes de enviar, sempre numa cópia. Python, sem dependências.

[Read in English](README.md)

## Word

```
python -m limpadoc proposta.docx
```

Gera `proposta-limpo.docx` sem nome de autor e empresa, comentários e alterações marcadas (as alterações são aceitas). Texto oculto é avisado, não removido. Os dados dentro das fotos não são mexidos. O original nunca muda.

## PDF

```
python -m limpadoc proposta.pdf
```

Apaga nomes de autor e de programa numa cópia do mesmo tamanho. Comentários, e nomes guardados em partes comprimidas, são avisados como NÃO removidos. PDF protegido é recusado.
