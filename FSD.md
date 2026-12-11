# FSD — Linux Display Fix

Especificação funcional e plano de investigação. Atualizado em **2026-12-11**,
America/Sao_Paulo. Documento de continuidade e proposta de evolução; os
requisitos futuros abaixo ainda não representam um MVP implementado ou aceito.

## 1. Começar uma nova sessão

1. Ler este documento e o [checkpoint atual](docs/research/2026-12-11-session-checkpoint.md).
2. Consultar o relatório específico da etapa que será retomada. Relatórios e
   JSONs são a autoridade das medições; este FSD organiza decisões e trabalho.
3. Para trabalho offline, continuar sem abrir o jogo. Para teste ao vivo,
   verificar a autorização vigente e executar a admissão da seção 5.
4. Atualizar o resultado da etapa, sua limitação e o próximo teste discriminante.
   Publicar somente arquivos revisados; preservar evidências privadas.

**Par P3-D/E observado com sondas atuais; P3 permanece parcial.**
O [controle P3-E sem faixa](docs/research/2026-12-11-native-control-pair.md) foi
obtido na primeira nova abertura. D e E começaram com WSI/cadeia 1403 e tomaram
o mesmo ramo pós-startup de flags 2 sem update. E teve apresentação/aquisição
OUT_OF_DATE e substituição ligada por 1440 antes do debugger; D reteve 1403.
Logo, 1403 inicial e esse ramo, isoladamente, não classificam a faixa.
Próxima ação: preparar/calibrar a observação do caller executado da recuperação
e do resultado de aquisição no main TID, sem confundir o protocolo antigo com
gate com uma recuperação natural. A origem dos diferentes resultados WSI
e da transição nativa continua aberta.

No [novo caso P3-D com faixa](docs/research/2026-12-11-native-decision-live.md),
uma consulta nativa de 1403 terminou 0,180 ms antes do primeiro WSI. Após congelar
o startup, a rotina leu nativo/pedido 1440 e efetivo 1403; AL=2, ZF=false e a
chegada ao epílogo comprovaram o desvio local sem update naquela invocação.
O debugger desanexou, 240 bytes de código foram conferidos e o efetivo continuou
1403. A origem da transição nativa e a atribuição final continuam abertas.
O controle equivalente com as mesmas sondas foi concluído em P3-E; a recuperação
WSI foi medida, mas seu caller interno ainda não foi diretamente capturado.

O [par P3-B/C já catalogado](docs/research/2026-12-11-p3-native-timing.md) tem controle
sem faixa com WSI/efetivo 1440 e caso com faixa retendo 1403; a primeira tentativa
fica separada por foco não controlado. Houve transição nativa por 1403 nos dois
casos comparáveis. A leitura nativa do antigo P3-C sobrepõe a consulta WSI;
o instante exato e o caller que reteve o estado continuam abertos.
Identidade estrita e intervalos individuais da sonda foram
[corrigidos/calibrados em fixtures](docs/research/2026-12-11-native-query-calibration.md),
sem nova abertura. A sonda v2 declara as lacunas de descoberta/WM restantes;
as capturas históricas não ganham retroativamente essa cobertura.
O [perfil interno de decisão foi preparado e calibrado em fixtures](docs/research/2026-12-11-native-decision-preparation.md):
uma invocação nativa, condição de flags/epílogo e callers de atualização ou
inicialização. Foi executado no jogo em P3-D/E somente após congelar cada startup,
separando o efeito do debugger. Outros callers do novo perfil continuam sem
observação de jogo nesta rodada.
A [revisão sem o usuário](docs/research/2026-12-11-p3-unattended.md) registra a
fixture que aceita tipo incorreto em `_NET_WM_PID` e as demais lacunas de cobertura.
[P1 e a comparação P2 foram observados](docs/research/2026-12-11-selector-p1-pair.md)
num par com navegação manual: caminho B, flags 2, pendente inativo, descritor
efetivo 1440 → rádio nativo; efetivo 1403 versus desktop 1440 → rádio custom.
O usuário confirmou a aparência final nos dois casos. A origem de 1403 e a
atribuição final continuam abertas. Toda nova abertura exige nova admissão.

### Registro explícito de conclusão — 2026-12-11

Consolidado completo: [trabalho concluído e evidências](docs/research/2026-12-11-progress-summary.md).

- [x] Revalidar/remapear o client atualizado e registrar a tentativa de navegação inconclusiva.
- [x] P1: observar a fonte/branch do seletor no caminho B, flags 2, pendente inativo.
- [x] P2: comparar o par manual e registrar a aparência final confirmada pelo usuário.
- [x] Recuperar/catalogar P3-A/B/C e preservar a tentativa com foco não controlado.
- [x] Executar/documentar os testes sem o usuário e a falha de tipo da propriedade PID.
- [x] Corrigir/calibrar identidade estrita e consultas individuais na sonda nativa v2.
- [x] Preparar/calibrar o perfil interno curto e preservar o perfil de handoff anterior.
- [x] Executar P3-D: fase nativa 1403 antes do WSI e ramo local de retenção no jogo.
- [x] Executar P3-E: controle sem faixa, recuperação 1403→1440 e mesmo ramo pós-startup.
- [x] Verificar detach/código, encerramento dos diagnósticos e preservação de vídeo/opções.
- [x] Consolidar relatórios, medições selecionadas, fontes, limitações e checkpoint.
- [x] Publicar/verificar o pacote remoto e registrar o [recibo da publicação](docs/research/2026-12-11-publication.md): pacote `055829b`, 37 arquivos revisados e 100 blobs remotos conferidos.
- [ ] Capturar o caller executado da recuperação e o caminho interno da aquisição com falha no main TID.
- [ ] Fechar a origem da transição nativa e dos resultados WSI diferentes; P3 continua parcial.
- [ ] P4 causal, atribuição final, requisitos/MVP e envio upstream.

## 2. Problema, objetivo e escopo

O Dota 2 nativo no Linux pode iniciar com uma faixa preta inferior e cliques
desalinhados. O projeto busca explicar a divergência entre dimensões nativas,
renderer/apresentação e coordenadas; produzir evidência reproduzível; e definir
uma solução ou mitigação verificável, com material útil para um relato à Valve.

O produto disponível é um **workaround temporário**: um ciclo externo de saída
e retorno ao fullscreen no startup. A causa final, a correção permanente,
requisitos completos e MVP continuam em aberto.

Ambiente histórico: Fedora, GNOME/Mutter, sessão Wayland com janela Dota
X11/XWayland, NVIDIA, monitor 3440×1440. A captura de tela enviada pelo usuário
mostra 160 Hz. Versões exatas devem vir dos relatórios e ser recapturadas em
novos testes; outras combinações de ambiente permanecem sem validação.

### Observações do usuário que devem ser preservadas

| Condição relatada | Associação estabelecida pelo usuário |
| --- | --- |
| Faixa preta presente | Também há cliques desalinhados. |
| Inicialização com faixa | Em Vídeo > Exibição > Resolução, seleciona **Usar configurações avançadas**. |
| Inicialização sem faixa | No mesmo grupo, seleciona **Usar resolução atual do meu monitor**. |

Essas associações já foram repetidamente confirmadas; carregá-las com atribuição
ao usuário. Pedir nova medição apenas para uma informação diferente, como o
deslocamento numérico dos cliques. Não há um deslocamento de 37 pixels
estabelecido. Ausência da faixa, isoladamente, não mede a precisão dos cliques.

## 3. Estado da evidência

| Evidência | Conclusão permitida | Limite / referência |
| --- | --- | --- |
| Série histórica de 41 aberturas: 31 com ciclo saudáveis; sem ciclo, 4 saudáveis e 6 defeituosas | Sustenta o workaround naquele ambiente | Não estima eficácia universal; [resultados](docs/public/RESULTS.md). |
| Eventos SDL finais de 3440×1440 chegaram ao aplicativo nos dois resultados | Entrega desses eventos não basta para corrigir o estado retido | [Entrega SDL](docs/research/2026-12-09-sdl-event-delivery.md). |
| Pedido atual 1440 coexistiu com descritor efetivo/coordenadas 1403 | Há divergência interna mensurável | [Pedido e estado efetivo](docs/research/2026-12-09-vulkan-request-effective-size.md). |
| Defeitos retiveram apresentação SUBOPTIMAL e aquisição bem-sucedida | O estado pode persistir sem falha de aquisição | SUBOPTIMAL também ocorreu sem defeito; [resultados de frame](docs/research/2026-12-09-vulkan-frame-outcomes.md). |
| Ciclo controlado: OUT_OF_DATE, store 0 no worker, leitura do mesmo byte no main e recriação | Caminho de transferência/rebuild executado nesse caso | Não generalizar a toda recriação; [handoff](docs/research/2026-12-10-source2-thread-handoff.md). |
| Startup leve: 1403→1440 em cerca de 8,055 s, após OUT_OF_DATE, sem ação de exibição | Existe recuperação natural medida | Aquisição falhou no main TID; seu caminho interno não foi capturado; [startup natural](docs/research/2026-12-10-vulkan-natural-startup.md). |
| Análise offline de duas implementações do painel | Consulta descritor pendente; na ausência dele, descritor efetivo. Para flags 2, igualdade com desktop seleciona resolução nativa | Predição estática, não execução do painel; [mapa](docs/research/2026-12-10-resolution-selector-static.md). |
| Tentativa ao vivo do seletor: tela X11 0×0, swapchain 1×1, descritores 0×0, pendente inativo | Ambiente não permitiu observar o painel | Nenhum site de UI executou em 120 s; [tentativa inconclusiva](docs/research/2026-12-10-resolution-selector-live.md). |
| Retomada 2026-12-11: X11 3440×1440, client novo remapeado, swapchain inicial 1440 e pendente inativo no attach | Admissão gráfica e contexto da sonda verificados; painel não observado | Navegação falhou, zero sites de UI em 120 s; [nova tentativa](docs/research/2026-12-11-selector-retry.md). |
| Revisão offline do setter: quatro callers conferidos, incluindo VSync; normalização de DWORD do descritor | Pendente ativo não identifica sozinho uma mudança no rádio de resolução | Execução, origem temporal e limpeza posterior ainda abertas; [writers e rebuild](docs/research/2026-12-11-pending-descriptor-offline.md). |
| Par manual P1/P2: getter pendente retornou null, getter atual forneceu o efetivo; desktop e chamada de seleção capturados no mesmo caminho B | Na invocação com faixa, o painel refletiu a divergência 1403/1440 já presente; no controle 1440/1440, selecionou nativo | Flags 2, uma invocação por caso; aparência final confirmada pelo usuário, chamada observada antes de SetSelected. [Par medido](docs/research/2026-12-11-selector-p1-pair.md). |
| P3 classificado: sem faixa, WSI/efetivo 1440; com faixa, WSI/efetivo 1403; foco mantido nos dois, segundo o usuário | Transição nativa 1440→1403→1440 ocorreu nos dois; a faixa acompanha retenção no par observado | Grupo nativo 1403 do caso com faixa sobrepõe o WSI inicial; instante exato e caller não capturados. [Classificação e limites](docs/research/2026-12-11-p3-native-timing.md). |
| Calibrações P3 e testes sem o usuário | Fixtures e 51 testes passaram nos escopos registrados; uma fixture adicional revelou aceitação de `_NET_WM_PID` WINDOW/32 | Identidade estrita, consultas individuais e cobertura precisam ser corrigidas/calibradas antes de nova abertura. [Revisão](docs/research/2026-12-11-p3-unattended.md). |
| Sonda nativa v2: identidade estrita e consultas individuais | Regressão WINDOW/32 corrigida/calibrada; observação de jogo em P3-D com 152 grupos e 2.739 consultas sem erro/drop | Descoberta/WM e supervisão externa continuam limitadas. [Calibração](docs/research/2026-12-11-native-query-calibration.md), [execução](docs/research/2026-12-11-native-decision-live.md). |
| Perfil interno `native_decision` | Fixtures passaram; no P3-D, nativo/pedido 1440, efetivo 1403, flags 2, condição real e epílogo sem update na mesma invocação | Uma invocação pós-startup; não generalizar a outros callers nem à origem de 1403. [Execução e limites](docs/research/2026-12-11-native-decision-live.md). |
| P3-D: geometria nativa 1403 medida antes do primeiro WSI 1403 | `XGetGeometry` terminou 0,179809 ms antes do dispatch; restauração nativa 1440 ocorreu no intervalo ampliado da criação | Não é snapshot atômico nem identificação do ator do resize. [Tempos individuais](docs/research/2026-12-11-native-decision-live.md). |
| Par D/E com sondas/configuração capturadas iguais | E começou em 1403 e substituiu por 1440 cerca de 8,484 s depois, após OUT_OF_DATE; o mesmo ramo de flags 2 executou com efetivo 1403 em D e 1440 em E | Contraprova de classificador isolado; não identifica o caller da recuperação nem a causa de OUT_OF_DATE versus SUBOPTIMAL. [Controle e limites](docs/research/2026-12-11-native-control-pair.md). |

As séries de workaround, intervenções diagnósticas, startups naturais e tentativa
com tela zero devem continuar separadas. Preservar controles saudáveis e casos
inconclusivos; não recalcular prevalência com essas amostras exploratórias.

### O que ainda não sabemos

- A fonte do seletor em outros modos, no caminho A ou com pendente ativo.
  O par medido usou o efetivo no caminho B com flags 2; não reconstrói toda
  a ordem causal do startup nem exclui influências anteriores.
- Qual sequência nativa produz a consulta inicial 1403 e por que algumas
  aberturas recebem OUT_OF_DATE enquanto outras continuam SUBOPTIMAL.
- A responsabilidade final entre comportamento do jogo, SDL, WSI/driver e WM.
- Se uma correção em um ponto elimina simultaneamente a faixa e a divergência
  de coordenadas sem regressões.

`setting.useadvanced` pertence aos caminhos mapeados de qualidade de renderização.
O nome não representa o rádio avançado de **resolução**. Usar os IDs
`UseNativeResolution` / `UseCustomResolution` e a fonte real do descritor.

## 4. Abordagem escolhida para a continuação

**Prioridade: medições discriminantes**, com uma variável/intervenção identificada
por vez. O coletor leve preserva a observação do startup; o debugger fica para
fronteiras internas específicas, com o efeito sobre timing registrado.

Alternativas a manter em seus lugares:

- Repetir ciclos de fullscreen serve para estudar a intervenção ou validar o
  workaround; sozinho não identifica a causa do startup natural.
- Forçar uma opção de resolução pode ser um experimento posterior, após congelar
  a linha de base; Apply altera vários estados e não isola a causa por si só.
- Alterar a política de rebuild ou injetar retornos antes da atribuição criaria
  outra intervenção. Qualquer experimento desse tipo exige escopo próprio e
  não substitui a captura do caminho natural.

## 5. Admissão e encerramento de qualquer teste ao vivo

Antes de lançar:

1. Executar `python3 experiments/sdl_trace/selector_preflight.py` na sessão
   gráfica real. Exigir dimensões X11 positivas; recusa/0×0 encerra a admissão.
2. Identificar processos existentes. Preservar um jogo do usuário já aberto;
   só um processo criado e identificado como diagnóstico pertence à limpeza.
3. Copiar privadamente o `video.txt` completo imediatamente antes da abertura,
   com hash, metadados e chaves selecionadas. Registrar opções reais da Steam,
   resolução/modo/monitor e ambiente relevante. Um hash antigo não substitui
   essa fronteira temporal.
4. Revalidar hashes/build IDs instalados, bytes mapeados e layouts. Usar os
   relatórios como referência; PIDs e endereços absolutos antigos são evidência.
5. Calibrar qualquer sonda modificada. Declarar janela de captura, condição de
   parada e intervenção planejada antes do lançamento.

Durante: manter home fora de fila/partida. Baseline sem Apply, troca de rádio ou
ciclo. Registrar abertura das configurações, foco e navegação separadamente do
startup. Sondas GDB têm prazo, limite de leituras e log privado; sem chamadas de
funções do inferior, substituição de retornos ou escrita intencional em dados.
Breakpoints de software alteram código temporariamente e podem perturbar timing.

Ao terminar: congelar evidência antes de intervir; remover probes, destacar,
verificar `TracerPid=0` e bytes originais; remover token armado; fechar somente o
processo diagnóstico identificado. Preservar configurações divergentes e
restaurar apenas o conteúdo previamente capturado/validado, com verificação de
mudança concorrente. Registrar se foi necessário encerramento forçado.

Na tentativa de 2026-12-10, o jogo foi finalizado após SIGTERM não encerrar; os bytes foram
restaurados e o vídeo voltou ao hash completo conhecido. Esse resultado não
dispensa uma nova cópia pré-lançamento. As opções diagnósticas temporárias com
`-insecure` foram preservadas; conferir/restaurar opções normais antes de jogar.

Na retomada de 2026-12-11, SIGTERM encerrou o diagnóstico, os 192 bytes dos
breakpoints estavam restaurados e o vídeo permaneceu idêntico ao snapshot
imediatamente anterior, sem restauração de configuração. Não havia jogo,
debugger ou token armado no check final. As opções Steam foram preservadas.
O par manual posterior teve a mesma limpeza verificada nas duas aberturas,
com 192 bytes restaurados por processo e vídeo completo idêntico antes/depois.
Nas três capturas P3-A/B/C não houve debugger, gate nem ação de exibição pelo agente.
O controle sem faixa saiu com SIGTERM; as outras duas já estavam ausentes na
limpeza, sem sinal enviado ou causa de saída estabelecida. O check final não
encontrou jogo, debugger, observador/controlador ou token armado; vídeo completo
idêntico aos snapshots pré-lançamento e opções Steam preservadas.

No P3-D, o startup foi congelado antes do debugger. A observação curta posterior
desanexou com TracerPid=0 e 240 bytes de código conferidos como originais.
Depois de congelar os dados, somente esse processo diagnóstico saiu com SIGTERM.
Vídeo/opções Steam permaneceram idênticos, sem restauração de configuração;
check final sem jogo, debugger, observador/controlador ou token armado.

No P3-E, a série parou na primeira abertura, confirmada sem faixa. O debugger
posterior desanexou e 240 bytes foram conferidos; só o diagnóstico foi fechado
com SIGTERM. Vídeo completo e opções Steam coincidiram com o pré-lançamento,
sem restauração; auditoria final sem jogo/debugger/observador ou token armado.

## 6. Plano de execução e critérios de saída

| Etapa | Trabalho concreto | Critério para encerrar |
| --- | --- | --- |
| P0 — Ambiente | Executar preflight e congelar configuração pré-lançamento | Tela positiva, snapshot privado, identidades verificadas; caso contrário, teste recusado documentado. |
| P1 — Fonte do seletor: verificada no par atual | Observar retorno pendente/atual, descritor escolhido, desktop e seleção em uma mesma invocação | Linha temporal ligada a thread/frame/painel e dados reais; observado no caminho B, flags 2, sem generalização a todos os modos/fontes. |
| P2 — Comparação dos resultados: par observado | Retomar P1 numa abertura do outro resultado, preservando versões/configuração ou anotando diferenças | Duas fontes/branches comparáveis com classificação de imagem e rádio pelo usuário; precisão dos cliques no controle não foi medida. |
| P3 — Origem e timing: parcial, par D/E medido | Observar caller da recuperação/aquisição no main TID e distinguir a origem dos resultados WSI, preservando os controles leves | Identificar a primeira divergência e o evento/caller executado que recupera ou retém o estado. |
| P4 — Atribuição / intervenção | Testar uma hipótese causal com controle e previsão explícita | Evidência de mecanismo e limites; recuperação natural e intervenção identificadas separadamente. |
| P5 — Solução e produto | Escolher correção upstream ou mitigação suportada; fechar requisitos e aceitação | Escopo acordado, critérios satisfeitos e regressões verificadas; então declarar MVP. |
| P6 — Relato upstream | Montar reprodução, versões, evidência comparativa, fontes e limitações | Pacote revisável; envio somente com autorização explícita. |

P1/P2 estão registrados no [par manual](docs/research/2026-12-11-selector-p1-pair.md).
P3 está parcial; a [classificação final das três capturas](docs/research/2026-12-11-p3-native-timing.md)
incorpora a confirmação visual/foco da última abertura, sem novo lançamento.
O antigo P3-C tem grupo nativo 1403 em −17,915…+0,482 ms, sobreposto ao WSI
inicial de 0…+0,259 ms; não afirmar geometria exata naquele instante. No P3-B,
o primeiro grupo 1403 registrado é posterior ao WSI inicial. A sonda nova tem
[validação estrita e consultas individuais calibradas](docs/research/2026-12-11-native-query-calibration.md),
sem reinterpretação das capturas antigas. No [novo P3-D](docs/research/2026-12-11-native-decision-live.md),
a consulta individual de 1403 precedeu o WSI e o perfil interno curto observou
retenção no jogo. O [controle P3-E](docs/research/2026-12-11-native-control-pair.md)
teve o mesmo ramo depois da recuperação 1403→1440, já concluída antes do debugger.
Priorizar agora o caller dessa recuperação e a diferença de resultados WSI;
qualquer observação intrusiva de startup deve ficar separada dos controles leves.
A [análise sem o usuário](docs/research/2026-12-11-p3-unattended.md)
preserva os testes adicionais e seus limites. Não repetir aberturas para obter
a classificação já recebida.
As ferramentas de admissão/calibração do seletor continuam disponíveis:

```sh
python3 experiments/sdl_trace/selector_preflight.py
python3 experiments/sdl_trace/selector_check.py
```

O primeiro comando apenas verifica a tela; o segundo testa a sonda em fixture
própria. Nenhum lança Dota. Configuração e execução da captura estão no
[README das sondas](experiments/sdl_trace/README.md) e no relatório ao vivo.
As duas calibrações, normal e deadline, passaram. O mesmo código depois
capturou getter, desktop e seleção nos dois casos do par manual.

O client mudou para SHA-256 `703ef35d9aa2b977d8c70d7d561000fe2d1c68c207b698e902665d74a0ef1e16`
(Steam build 27304778). A sonda agora usa os 12 sites e o global remapeados;
normal/deadline passaram novamente. Na primeira tentativa, os guards de contexto
passaram, mas nenhum site de UI foi atingido. No par manual posterior, os quatro
sites do caminho B executaram em cada caso, totalizando 878 bytes lidos por
captura; a seleção visível foi confirmada separadamente após o detach.
Na navegação automática anterior, retorno positivo do XTest não comprovou movimento do ponteiro;
uma repetição com consulta imediata recusou o botão por coordenadas divergentes.
Não repetir cliques sem essa verificação nem atribuir isso ao defeito do jogo.

### Decisão após P1

O par atual satisfez as linhas de controle nativo e divergência custom abaixo.
Avançar para P3; as demais condições permanecem decisões para futuras capturas.

| Resultado medido | Próximo passo discriminante |
| --- | --- |
| Pendente inativo; getter atual retorna efetivo 1403; desktop 1440; rádio custom | Nesse caso o painel reflete a divergência existente. Avançar para a origem de 1403 em P3. |
| Pendente ativo e escolhido | Rastrear quem ativou/escreveu esse descritor e quando; incluir o callback de VSync mapeado, sem presumir origem no rádio de resolução. |
| Efetivo/desktop 1440 e rádio nativo | Controle saudável; obter o caso divergente sob condições documentadas. |
| Fonte/branch ou valores contrariam a previsão estática | Preservar o evento; revisar implementação ativa, modo e layouts antes de mudar configuração. |
| Nenhum site executado, tela indisponível ou classificação ausente | Resultado inconclusivo; corrigir a observabilidade/admissão, sem concluir causa. |

Guardar o ponteiro no retorno do getter por thread/frame/painel: `r12` é
reutilizado antes da chamada de seleção. Uma parada antes de SetSelected prova
o caminho/argumento prestes a ser chamado, não o retorno nem a aparência final.

### Hipóteses para P3/P4, ainda não confirmadas

| Hipótese | Previsão discriminante |
| --- | --- |
| O tamanho inicial reflete uma transição de geometria/decorations nativas | A divergência aparece na linha temporal nativa antes da consulta WSI que retorna 1403; controlar a transição deve mudar esse ponto. |
| A diferença de resultados WSI permite reter ou substituir o estado | Uma recuperação natural deve ter resultado e caminho de rebuild executados, ligados à cadeia substituída. |
| Um estado pendente/manual influencia a configuração inicial | Ativação/escrita do descritor deve anteceder a divergência, com origem identificável. |
| Há outra condição de atualização além do caminho já observado | Recriação natural com aquisições bem-sucedidas deve revelar outro caller/condição, não ser atribuída ao worker por analogia. |

A moldura superior de 37 pixels é uma pista temporal/geométrica, não prova da
causa nem da posição dos cliques. Não trocar compositor, driver, modo e opção
de resolução simultaneamente: isso impediria distinguir as previsões.

## 7. Requisitos candidatos do produto

Esta seção orienta P5. **São propostas**, sujeitas ao escopo de suporte e à
evidência; não descrever o protótipo como se já satisfizesse todos os itens.

| ID | Requisito candidato | Verificação de aceitação |
| --- | --- | --- |
| RF-01 | Preservar comando, argumentos e status do jogo na integração Steam | Testes do launcher e processo real documentados. |
| RF-02 | Vincular a ação ao PID/start/window corretos e atuar uma vez por abertura elegível | Recusar alvos ambíguos/preexistentes; verificar isolamento e duplicação. |
| RF-03 | Corrigir os dois sintomas dentro do ambiente suportado | Verificação visual e de entrada, separada do sucesso técnico da operação. |
| RF-04 | Restaurar atributos previstos e expor falhas de recuperação | Comparação antes/depois e cenários de interrupção/falha. |
| RF-05 | Permitir desativação e diagnóstico sem correção | Remover prefixo sem perder argumentos; modo diagnóstico não envia ciclo. |
| RNF-01 | Ter prazo global verificável e liberar recursos | Exercitar bloqueio de Xlib, perda de display, timeout e término; supervisor global ainda é lacuna do protótipo. |
| RNF-02 | Manter diagnóstico privado por padrão e fora do caminho normal de renderização | Sem exportação automática; medição de overhead/FPS/latência ainda pendente. |
| RNF-03 | Declarar compatibilidade por combinação realmente testada | Matriz de distro/sessão/WM/GPU/driver/Steam/modo/resolução com evidência. |
| RNF-04 | Separar detector de defeito, prontidão e operação de correção | Não tratar fullscreen estável, SUBOPTIMAL ou rádio custom como detector validado. |

Exclusões atuais: garantia universal, detector automático validado da faixa,
suporte presumido a Proton/Flatpak/Wayland nativo, patches em binários do jogo,
serviço permanente e envio automático à Valve. A necessidade de cada expansão
deve vir dos requisitos e evidências, não da disponibilidade de uma ferramenta.

## 8. Registro, publicação e retomada

Cada rodada deve guardar: objetivo/previsão, versões e identidades, configuração
prévia, tempos monotônicos/TIDs, ações, cadeia de swapchains, fonte do descritor,
classificação observada, cobertura, falhas, cleanup e próximo teste. Usar valores
selecionados normalizados em `docs/research/`; apontar hashes dos dados privados.

Fontes principais: [checkpoint](docs/research/2026-12-11-session-checkpoint.md),
[par P3-D/E com sondas atuais](docs/research/2026-12-11-native-control-pair.md),
[P3-D e retenção nativa executada](docs/research/2026-12-11-native-decision-live.md),
[perfil interno de decisão preparado](docs/research/2026-12-11-native-decision-preparation.md),
[sonda nativa v2 e calibração](docs/research/2026-12-11-native-query-calibration.md),
[classificação P3](docs/research/2026-12-11-p3-native-timing.md),
[P3 recuperado e testes sem o usuário](docs/research/2026-12-11-p3-unattended.md),
[mapa do seletor](docs/research/2026-12-10-resolution-selector-static.md),
[tentativa com navegação automática indisponível](docs/research/2026-12-11-selector-retry.md),
[par manual P1/P2](docs/research/2026-12-11-selector-p1-pair.md),
[writers do pendente](docs/research/2026-12-11-pending-descriptor-offline.md),
[arquitetura atual](docs/public/ARCHITECTURE.md) e
[roadmap](docs/public/ROADMAP.md). As medições detalhadas ficam nesses documentos,
evitando uma segunda cópia de todos os offsets e contadores neste FSD.

Backups anteriores verificados no GitHub: `4dda97f08f0e94d2e26904af9217bd441d1fbe71`
(antes do teste) e `00bd181ec9489a298e6540ff7b8d320bfb2f331a` (tentativa e limpeza).
O diretório de trabalho tem `.git` inutilizável; a publicação anterior usou
clone isolado, SSH e push normal. O conector leu o repositório, mas retornou
403 para escrita. Revalidar o head remoto e os blobs após qualquer publicação.
Os resultados de 2026-12-11, incluindo os pares P1/P2 e P3-D/E, a classificação
P3 e as sondas, foram publicados em `main` no commit
`055829b656dcc7d46159b69062b33135237335ce`, árvore
`7cae7a122dec38b68332f5c9f0e1ff3602df9cb7`. Os 37 arquivos revisados e todos
os 100 blobs desse commit conferiram com o GitHub; o
[recibo](docs/research/2026-12-11-publication.md) registra validação e limites.
O recibo e esta marcação são acrescentados em um commit documental posterior.
Nenhuma mensagem upstream foi enviada.

`AGENTS.md` é ignorado e apenas aponta para o contexto. Após novo clone,
recriá-lo com ponteiros para este FSD/checkpoint e as regras de observação.
Rastros brutos, screenshots, snapshots, recursos do fornecedor e binários
compilados permanecem em `experiments/sdl_trace/.local/`, fora do GitHub.

### Trabalho possível sem o usuário ou sem tela disponível

- Revisar offline origens de escrita do descritor pendente e callers de rebuild.
- Conferir cobertura/identidade da sonda e os limites de calibração.
- Preparar extração das linhas temporais existentes e registrar lacunas.
- Organizar evidência/relato upstream como rascunho, sem enviar mensagens.

Esses trabalhos não substituem capturas ao vivo. P1/P2 já têm um par observado;
P3 ainda exige correlacionar a primeira divergência nativa/WSI e seus callers.
