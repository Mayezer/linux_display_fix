# FSD — Linux Display Fix

Especificação funcional e plano de investigação. Atualizado em **2026-12-10**,
America/Sao_Paulo. Documento de continuidade e proposta de evolução; os
requisitos futuros abaixo ainda não representam um MVP implementado ou aceito.

## 1. Começar uma nova sessão

1. Ler este documento e o [checkpoint atual](docs/research/2026-12-10-session-checkpoint.md).
2. Consultar o relatório específico da etapa que será retomada. Relatórios e
   JSONs são a autoridade das medições; este FSD organiza decisões e trabalho.
3. Para trabalho offline, continuar sem abrir o jogo. Para teste ao vivo,
   verificar a autorização vigente e executar a admissão da seção 5.
4. Atualizar o resultado da etapa, sua limitação e o próximo teste discriminante.
   Publicar somente arquivos revisados; preservar evidências privadas.

**Próxima ação técnica:** verificar se a sessão X11 voltou a informar dimensões
positivas. Se sim, preparar a captura do seletor; se não, trabalhar offline e
registrar a indisponibilidade. O último teste do seletor foi inconclusivo.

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

As séries de workaround, intervenções diagnósticas, startups naturais e tentativa
com tela zero devem continuar separadas. Preservar controles saudáveis e casos
inconclusivos; não recalcular prevalência com essas amostras exploratórias.

### O que ainda não sabemos

- Se o seletor reflete o descritor efetivo ou um descritor pendente em uma
  abertura real classificada; sua associação não estabelece a direção causal.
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

No último teste, o jogo foi finalizado após SIGTERM não encerrar; os bytes foram
restaurados e o vídeo voltou ao hash completo conhecido. Esse resultado não
dispensa uma nova cópia pré-lançamento. As opções diagnósticas temporárias com
`-insecure` foram preservadas; conferir/restaurar opções normais antes de jogar.

## 6. Plano de execução e critérios de saída

| Etapa | Trabalho concreto | Critério para encerrar |
| --- | --- | --- |
| P0 — Ambiente | Executar preflight e congelar configuração pré-lançamento | Tela positiva, snapshot privado, identidades verificadas; caso contrário, teste recusado documentado. |
| P1 — Fonte do seletor | Observar retorno pendente/atual, descritor escolhido, desktop e seleção em uma mesma invocação | Linha temporal ligada a thread/frame/painel e dados reais; não basta comparar valores finais. |
| P2 — Comparação dos resultados | Retomar P1 numa abertura do outro resultado, preservando versões/configuração ou anotando diferenças | Casos classificados com fontes/branches comparáveis; controles e inconclusivos preservados. |
| P3 — Origem e timing | Correlacionar dimensões nativas, eventos, consultas WSI, pedido/efetivo e recriação natural | Identificar a primeira divergência e o evento/caller executado que recupera ou retém o estado. |
| P4 — Atribuição / intervenção | Testar uma hipótese causal com controle e previsão explícita | Evidência de mecanismo e limites; recuperação natural e intervenção identificadas separadamente. |
| P5 — Solução e produto | Escolher correção upstream ou mitigação suportada; fechar requisitos e aceitação | Escopo acordado, critérios satisfeitos e regressões verificadas; então declarar MVP. |
| P6 — Relato upstream | Montar reprodução, versões, evidência comparativa, fontes e limitações | Pacote revisável; envio somente com autorização explícita. |

P1 é o próximo teste. Preparação disponível:

```sh
python3 experiments/sdl_trace/selector_preflight.py
python3 experiments/sdl_trace/selector_check.py
```

O primeiro comando apenas verifica a tela; o segundo testa a sonda em fixture
própria. Nenhum lança Dota. Configuração e execução da captura estão no
[README das sondas](experiments/sdl_trace/README.md) e no relatório ao vivo.
As duas calibrações, normal e deadline, passaram. O código preparado após a
última tentativa ainda não capturou uma seleção real.

### Decisão após P1

| Resultado medido | Próximo passo discriminante |
| --- | --- |
| Pendente inativo; getter atual retorna efetivo 1403; desktop 1440; rádio custom | Nesse caso o painel reflete a divergência existente. Avançar para a origem de 1403 em P3. |
| Pendente ativo e escolhido | Rastrear quem ativou/escreveu esse descritor e quando, antes de atribuir a causa à UI. |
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

Fontes principais: [checkpoint](docs/research/2026-12-10-session-checkpoint.md),
[mapa do seletor](docs/research/2026-12-10-resolution-selector-static.md),
[última tentativa](docs/research/2026-12-10-resolution-selector-live.md),
[arquitetura atual](docs/public/ARCHITECTURE.md) e
[roadmap](docs/public/ROADMAP.md). As medições detalhadas ficam nesses documentos,
evitando uma segunda cópia de todos os offsets e contadores neste FSD.

Backups anteriores verificados no GitHub: `4dda97f08f0e94d2e26904af9217bd441d1fbe71`
(antes do teste) e `00bd181ec9489a298e6540ff7b8d320bfb2f331a` (tentativa e limpeza).
O diretório de trabalho tem `.git` inutilizável; a publicação anterior usou
clone isolado, SSH e push normal. O conector leu o repositório, mas retornou
403 para escrita. Revalidar o head remoto e os blobs após qualquer publicação.

`AGENTS.md` é ignorado e apenas aponta para o contexto. Após novo clone,
recriá-lo com ponteiros para este FSD/checkpoint e as regras de observação.
Rastros brutos, screenshots, snapshots, recursos do fornecedor e binários
compilados permanecem em `experiments/sdl_trace/.local/`, fora do GitHub.

### Trabalho possível sem o usuário ou sem tela disponível

- Revisar offline origens de escrita do descritor pendente e callers de rebuild.
- Conferir cobertura/identidade da sonda e os limites de calibração.
- Preparar extração das linhas temporais existentes e registrar lacunas.
- Organizar evidência/relato upstream como rascunho, sem enviar mensagens.

Esses trabalhos não substituem P1: confirmação da fonte real do seletor exige
uma invocação observada do painel em uma sessão gráfica utilizável.
