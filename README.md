# Survivor-Bot — EV3, cores e distância

Projeto para LEGO EV3 com Pybricks MicroPython 2.0. Mantém a organização original:

| Ficheiro | Função |
|---|---|
| main.py | Motores, sensores, menu, testes no robô e demonstração. |
| config.py | Portas, medidas, velocidades e parâmetros dos sensores. |
| game.py | Regras, peças, bala, zombies, inventário, alarme e resultado. |
| README.md | Montagem e instruções de utilização. |
| .vscode/launch.json | Enviar/executar o projeto com F5. |
| .gitignore | Exclusões para o repositório. |

A deteção de cores está agora dentro do main.py. Não é necessário color_detection.py, nem instalar bibliotecas Python adicionais no EV3 para estes sensores.

## Instalar no projeto e preparar o push

1. Extrair o ZIP e copiar o conteúdo da pasta survivor-bot-ev3-main para o vosso projeto, substituindo os ficheiros correspondentes. Guardar uma cópia da versão anterior.
2. Manter a pasta .git e o remoto GitHub do vosso repositório. Este pacote contém apenas os ficheiros do projeto, não altera o histórico Git nem faz o push.
3. Se tiverem copiado a versão anterior de cores, o antigo color_detection.py pode ser removido: deixou de ser importado.
4. Abrir a pasta no VS Code, ligar o EV3 e carregar em F5. Confirmar que main.py, config.py e game.py são todos enviados.
5. Depois dos testes físicos, fazer o commit e push pelo vosso fluxo habitual.

## Portas e montagem

| Componente | Porta |
|---|---|
| Motor esquerdo | B |
| Motor direito | C |
| Motor da navalha | D |
| Sensor de cor, virado para baixo | S1 |
| Sensor ultrassónico, virado para a frente | S3 |
| Giroscópio | S4 |

B é uma saída de motor. O sensor de distância deve ser ligado à entrada numerada 3, indicada no código por Port.S3. Esta versão usa o sensor ultrassónico EV3; o infravermelho exige outra classe e fornece distância relativa, não milímetros.

O ultrassónico deve ficar voltado para os obstáculos, sem peças do robô a tapar a sua frente. Deteta superfícies físicas, como uma caixa ou bloco; não se deve esperar que detete uma fita plana no chão. A distância é medida a partir da face do sensor. Considerar a posição da navalha e outras partes salientes ao escolher o limiar de paragem.

O sensor de cor lê apenas a superfície diretamente por baixo dele. Usem marcas coloridas no chão, próximas do sensor sem lhe tocar. Cada casa tem 25 cm e o afastamento entre eixo das rodas e sensor de cor está configurado como 9,5 cm. Uma marca pequena só no centro pode ficar fora da zona lida. Comecem com marcas largas no interior das casas e verifiquem as quatro orientações. COLOR_SENSOR_OFFSET é usado no alinhamento por linhas; não movimenta o robô para procurar uma marca.

## Menu do EV3

| Botão no menu principal | Ação |
|---|---|
| UP | Avançar cinco casas (aproximadamente 1,25 m), com monitorização de distância. |
| DOWN | Quatro viragens à direita, com os ajustes existentes. |
| LEFT | Três movimentos da navalha, sem avanço das rodas. |
| RIGHT | Demonstração do jogo. |
| CENTER | Submenu dos sensores. |

| Botão no submenu | Ação |
|---|---|
| UP | Teste de cores, parado. |
| RIGHT | Teste de distância, parado. |
| DOWN | Sair do programa. |
| CENTER | Voltar ao menu principal. |

Se faltarem motores/giroscópio, o ecrã de falta de hardware também permite UP para cores e RIGHT para distância. O botão de voltar do EV3 interrompe a execução do programa.

## Testar as cores

No menu principal: CENTER, depois UP. Apresentar uma marca diretamente por baixo do sensor:

| Cor | Resultado |
|---|---|
| Azul | AZUL / ENGRENAGEM |
| Vermelho | VERMELHO / BALA |
| Verde | VERDE / ZOMBIE |
| Branco ou preto | SEM OBJETO |

Cinco amostras são recolhidas, com 40 ms de intervalo. A cor tem de surgir em pelo menos quatro para ser aceite. Uma leitura instável, erro ou sensor ausente é mostrado separadamente. CENTER sai do teste. O teste não move rodas ou navalha.

## Testar a distância

1. Ligar o ultrassónico à S3 e iniciar o programa.
2. No menu principal: CENTER, depois RIGHT.
3. Apresentar uma caixa ou a mão à frente do sensor. O ecrã mostra centímetros e o terminal acompanha as mudanças.
4. Variar a distância e comparar com uma régua, medida a partir da face do sensor.
5. A 12 cm ou menos aparece OBSTACULO PROXIMO e é emitido um som quando passa a esse estado.
6. Afastar o objeto: o valor deve aumentar. CENTER sai do teste.

O teste permanece parado. Usa a mediana de três leituras em milímetros, separadas por 30 ms, e converte para centímetros no ecrã. Valores no limite configurado (250 cm) ou acima são apresentados como FORA ALCANCE/SEM ECO; não são uma medição precisa. Falta de sensor, erro de comunicação e dados inválidos são distinguidos.

## Distância durante o movimento

Com USE_DISTANCE_SENSOR e DISTANCE_GUARD ativados, os avanços usam um ciclo de movimento que continua a ler o sensor. Não é apenas uma leitura antes de arrancar. A velocidade máxima desse avanço está configurada para 80 mm/s e abranda perto do destino.

- Distância até DISTANCE_STOP_MM, inclusive: interrompe o movimento.
- Erro, sensor ausente ou leitura inválida: interrompe o movimento.
- Odometria sem progresso suficiente: termina por tempo limite, em vez de ficar num ciclo indefinido.
- Fora de alcance/sem eco: permite continuar. Isso não garante a ausência de um obstáculo; superfícies inclinadas ou pouco refletoras podem não produzir uma leitura útil.
- A paragem pode acontecer entre casas. O código não confirma a chegada ao destino incompleto e não prossegue com recolhas, ataques ou zombies nessa execução.
- Após interrupção, aparece uma mensagem para recolocar o robô em (1,1), virado para SOUTH, antes de iniciar outra demonstração. Não há recuo automático.

A monitorização aplica-se aos avanços por casas, ao avanço do ataque e ao percurso de alinhamento por linhas, se este for ativado. Não observa os lados durante viragens, nem o espaço atrás durante marcha atrás. A navalha só é acionada no ataque depois de completar o avanço. O limiar de 12 cm é um ponto inicial ajustável, não uma garantia de distância física exata de paragem. A mediana, a montagem, a velocidade e a inércia influenciam a reação.

Para testar movimento, começar com espaço livre e depois usar uma caixa suficientemente grande à frente. Confirmar que pára e que o ecrã pede reposicionamento. Ajustar o limiar tendo em conta as partes salientes do robô.

## Demonstração do jogo

1. Robô em (1,1), virado para SOUTH.
2. RIGHT cria o jogo e mostra o tabuleiro, com peças e bala sorteadas.
3. Colocar marcas azuis para peças, vermelha para bala e verdes para zombies, nas casas indicadas.
4. CENTER inicia; DOWN cancela nas pausas de preparação.
5. Ao terminar um movimento, a cor confirma o objeto antes da recolha. Se não corresponder ao mapa, CENTER repete a leitura e DOWN cancela a demonstração.
6. Entre turnos, reposicionar os zombies conforme o tabuleiro, retirar marcas recolhidas e confirmar com CENTER. C:OK no ecrã significa que aguarda essa confirmação.

Azul e vermelho só recolhem objetos que ainda existam naquela casa. Marcas antigas não duplicam inventário. Verde inesperado pede para verificar o tabuleiro; não cria ou reposiciona zombies. A leitura de distância também não identifica zombies nem atribui objetos a coordenadas.

A demonstração ainda conhece as posições do modelo. Os zombies adjacentes são atacados com base nesse modelo; o sensor de cor para baixo não os reconhece à distância. A bala ou peça conhecida numa casa intermédia faz terminar o movimento nessa casa, para ler a marca. Os binóculos e o cheiro do enunciado continuam por implementar.

A recolha/transporte são operações do jogo, sem mecanismo físico de agarrar. Os zombies são movidos manualmente. Quando um zombie apanha uma peça, retirar a marca azul e acompanhar a posse no estado do jogo. Quando é eliminado, retirar a marca verde. O jogo termina por vitória, derrota ou limite de 30 turnos.

## Configurações principais

| Opção | Valor inicial | Finalidade |
|---|---|---|
| USE_COLOR_OBJECTS | True | Confirmar recolhas através de cor. |
| USE_COLOR_ALIGN | False | Alinhamento por linhas continua desligado. |
| COLOR_WAIT_FOR_BOARD | True | Confirmar tabuleiro entre turnos. |
| USE_DISTANCE_SENSOR | True | Usar o ultrassónico. |
| DISTANCE_PORT | Port.S3 | Entrada do ultrassónico. |
| DISTANCE_GUARD | True | Monitorizar os avanços. |
| DISTANCE_STOP_MM | 120 | Limiar frontal de paragem. |
| DISTANCE_DRIVE_SPEED | 80 | Máximo de velocidade com monitorização, mm/s. |
| RANDOM_ITEMS | True | Sortear peças e bala no início. |

Para repetir um cenário, usar RANDOM_ITEMS = False e ajustar FIXED_PARTS/FIXED_BULLET. Para desativar apenas a monitorização de obstáculos, usar DISTANCE_GUARD = False; o teste parado de distância continua disponível. USE_COLOR_OBJECTS = False dispensa confirmação de cor na demonstração. Não ativar alinhamento por linhas sem o calibrar para as áreas coloridas do tabuleiro.

## Validação

Foram realizados testes de software no computador, com hardware simulado, para leituras, recolhas, falhas de sensor, paragem durante movimento e preservação das coordenadas. Esses ensaios não substituem a calibração de rodas, cores e sensores no EV3. Os scripts de teste não são necessários para executar o projeto e não foram acrescentados à estrutura original deste pacote.

Referências oficiais: [dispositivos EV3](https://docs.pybricks.com/en/v2.0/ev3devices.html), [DriveBase](https://docs.pybricks.com/en/v2.0/robotics.html), [portas](https://docs.pybricks.com/en/v2.0/parameters.html).
