---
title: "Demo Pipeline"
slug: demo-pipeline
category: js
level: easy
desc: "Test della pipeline automatica."
tags: [demo, test]
highlight: Pipeline
icon: "Zt"
---

# Demo Pipeline

Questa è una nota di prova con **grassetto**, `codice` e un [[Wikilink|link wiki]].

> [!tip] Suggerimento
> Usa sempre i fence speciali per i widget.

```python
def hello():
    return "mondo"
```

## Primi passi

Testiamo un quiz veloce:

```quiz
{"q": "Cos'è 2+2?", "options": ["3", "4", "5"], "correct": "b", "why": "Banale ma istruttivo."}
```

Un playground JS:

```playground-js | Hello World
console.log("Ciao da Z-Tutorial!");
for (let i = 0; i < 3; i++) console.log("iter", i);
```

Un diagramma:

```mermaid
graph TD; A[Inizio] --> B{Scelta}; B -->|si| C[Fine]; B -->|no| A;
```

## Math e tabelle

```math
\int_0^1 x^2\,dx = \frac{1}{3}
```

| Colonna A | Colonna B |
|-----------|-----------|
| 1         | 2         |

## Quiz finale

```quiz-final
[
  {"q": "Quale tag HTML è semantico per la navigazione?", "options": ["<div>", "<nav>", "<span>"], "correct": 1},
  {"q": "Cosa fa defer?", "options": ["Esegue subito", "Dopo il parse HTML", "Mai"], "correct": 1}
]
```
