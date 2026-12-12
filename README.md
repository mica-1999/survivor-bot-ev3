# Survivor-Bot – Produto final (branch `final`)

LEGO EV3 + Pybricks MicroPython (EV3 MicroPython v2.0)

Esta branch tem só o necessário para jogar: o jogo completo e a inteligência do robô.
Os testes de motores, cor, ultrassónico e calibração ficam na branch `main`.

## Ficheiros

| Ficheiro | Descrição |
|---|---|
| `main.py` | Hardware, movimentos no tabuleiro, sensores e o ciclo de jogo por turnos. |
| `brain.py` | O "cérebro": o que o robô sabe do tabuleiro e como decide o que fazer. |
| `config.py` | Configurações do robô: portas, medidas, velocidades, giroscópio e tabuleiro. |

## Como jogar

1. Ligar o EV3 ao PC por cabo USB e ligar pelo **EV3DEV DEVICE BROWSER** no VS Code.
2. Carregar em **F5** para enviar os ficheiros e executar o `main.py`.
3. No ecrã inicial: **sensor de toque** (ou **RIGHT**) = novo jogo, **CENTER** = sair.
4. Em cada vez dos zombies, mexer os blocos e carregar no sensor de toque (**DOWN** = o robô foi apanhado).

> Os avisos de import do `pybricks` no VS Code são normais: a biblioteca está no EV3, não no PC.
