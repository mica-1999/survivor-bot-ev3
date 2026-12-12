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
| `simulador.py` | Corre no PC (não no EV3): joga muitos jogos com as regras do enunciado para testar o cérebro. |

## Como jogar

1. Ligar o EV3 ao PC por cabo USB e ligar pelo **EV3DEV DEVICE BROWSER** no VS Code.
2. Carregar em **F5** para enviar os ficheiros e executar o `main.py`.
3. No ecrã inicial: **sensor de toque** (ou **RIGHT**) = novo jogo, **CENTER** = sair.
4. Em cada vez dos zombies, mexer os blocos e carregar no sensor de toque (**DOWN** = o robô foi apanhado).

> Os avisos de import do `pybricks` no VS Code são normais: a biblioteca está no EV3, não no PC.

## Como o robô decide (brain.py)

Em cada turno: **perceber → decidir → agir**.

1. **Crenças sobre os zombies** — para cada zombie guarda as casas onde *pode* estar (começam em (1,6) e (6,1)).
   A volta de 360º elimina hipóteses (casas vistas sem zombie); quando os zombies se mexem, as hipóteses crescem
   (com o alarme ligado o movimento é previsível: vão direitos ao SB com prioridade ←, ↑, →, ↓).
2. **Objetivos com valor** — entregar peças na mota, apanhar peças, apanhar a bala, explorar casas desconhecidas
   e, se as peças desapareceram, ir atacar o zombie que as pode ter.
3. **Escolha do movimento** — para cada movimento possível (ficar, 1 ou 2 casas, ou L):
   `utilidade = valor do objetivo − custo do caminho (Dijkstra) − risco de ser apanhado`.
   Mantém o objetivo atual a não ser que apareça um claramente melhor (intenção).

Pesos no início do `brain.py`. Para testar sem o robô: `python simulador.py` (1000 jogos) ou `python simulador.py 1 --ver`.
