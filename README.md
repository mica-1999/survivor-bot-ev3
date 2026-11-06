# Survivor-Bot – Fase 1 (Movimentos básicos no tabuleiro 6x6)

LEGO EV3 + Pybricks MicroPython (EV3 MicroPython v2.0)

## Ficheiros

| Ficheiro | Descrição |
|---|---|
| `main.py` | Programa principal com os movimentos, controlo da posição no tabuleiro e menu de testes. |
| `config.py` | Configurações do robô: portas, medidas, velocidades, giroscópio e tabuleiro. |

## Preparação

1. Instalar o VS Code e a extensão **LEGO MINDSTORMS EV3 MicroPython** (instala também a **ev3dev-browser**).
2. Ligar o EV3 com o cartão microSD (o primeiro arranque demora 1–2 min) e ligá-lo ao PC por **cabo USB**.
3. Em **EV3DEV DEVICE BROWSER** (canto inferior esquerdo) → "Click here to connect to a device" → escolher `ev3dev` (bolinha verde = ligado).
4. Carregar em **F5** para enviar os ficheiros e executar o `main.py`.
5. Escolher o teste com os botões do EV3 (ver tabela abaixo).

> Os avisos de import do `pybricks` no VS Code são normais: a biblioteca está no EV3, não no PC.

## Menu de testes

Os testes são escolhidos através dos botões do EV3.

| Botão | Teste |
|---|---|
| UP | Avança uma casa. Serve para calibrar a distância percorrida. |
| DOWN | Roda 90° para a direita 4 vezes. No fim deve ficar virado para a direção inicial. |
| LEFT | Faz um percurso em quadrado de 1 casa por lado. Deve terminar no ponto de partida. |
| RIGHT | Faz um percurso de demonstração no tabuleiro, com movimentos em linha reta e em L. Mostra a posição no ecrã. |
| CENTER | Sair do programa. |

Para interromper o programa durante um teste, usar o **botão de voltar** do EV3 (canto superior esquerdo).