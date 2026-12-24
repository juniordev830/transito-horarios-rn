# Horários de deslocamento na Grande Natal

**Navegação** · [Distribuição 1.0.0](docs/DISTRIBUICAO.md) · [Rodar](#rodar) · [Uso](#uso) · [Google Maps](#google-maps) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Compare faixas horárias com base nos tempos que você observou no mesmo trajeto. A ferramenta ajuda a comparar históricos, não mede trânsito em tempo real nem prevê o tempo de uma viagem futura.

## Mapa da arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

[`app.py`](app.py) compara tempos informados pelo usuário. Não consulta tráfego ao vivo. `--sem-links` permite comparar horários sem informar endereços.

```mermaid
flowchart TD
  subgraph MAPA["Fluxo do projeto"]
    subgraph input["Entrada"]
      Entrada("Arquivo JSON ou stdin<br/>exemplo.json")
      CLI("Leitura, validação e ordem<br/>main em app.py")
      Entrada -->|"alimenta"| CLI
    end
    subgraph domain["Comparação"]
      Faixas("Medianas, filtros e recomendação<br/>run em app.py")
      Link("Link opcional da rota<br/>rota em app.py")
      Faixas -.->|"gera se solicitado"| Link
    end
    subgraph output["Relatórios locais"]
      JSON("Relatório no terminal<br/>JSON")
      CSV("Tabela para planilha<br/>relatorio_csv.py")
    end
    CLI -->|"analisa dados"| Faixas
    Faixas -->|"devolve resultado"| CLI
    CLI -->|"imprime"| JSON
    CLI -->|"exporta"| CSV
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440
  classDef result fill:#e6f4ea,stroke:#82a993,color:#20362b
  class Entrada,CLI,Faixas,Link card
  class JSON,CSV result
  style input fill:#eef3ff,stroke:#8b80ad,color:#222440,rx:12px,ry:12px
  style domain fill:#e9f4ef,stroke:#82a993,color:#20362b,rx:12px,ry:12px
  style output fill:#fff6eb,stroke:#95664c,color:#17243b,rx:12px,ry:12px
  style MAPA fill:#e4e8fb,stroke:#9b8cba,color:#232642,rx:14px,ry:14px
  linkStyle default stroke:#51466e,stroke-width:2px
```

Use `python app.py exemplo.json --sem-links --ordem-horario` para
exibir as faixas em ordem civil (00:00 a 23:59), inclusive com CSV detalhado
e filtros. A recomendação continua baseada na mediana e no tamanho da amostra.

A [lógica de análise](app.py) calcula medianas e recomendações; o [exportador CSV](relatorio_csv.py) formata os resultados sem alterar os dados de origem.

## Rodar

Python 3.10 ou mais recente. Cada execução lê um JSON local e imprime outro JSON no terminal.

```bash
python app.py exemplo.json
python -m unittest -v
```

## Uso

Informe os minutos observados por faixa horária local, sempre em `HH:MM` (00:00 a 23:59). Cada horário deve aparecer uma única vez e ter pelo menos uma observação; o relatório exige ao menos uma faixa. Ele calcula medianas, número de observações e ordem do menor para o maior tempo. Abra o Google Maps para consultar sua rota antes de sair.

## Google Maps

Os links seguem a documentação de [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) e abrem o app ou site sem chave. Confira no Maps a rota oferecida, a cobertura de transporte e as condições do momento. Os valores numéricos no arquivo de exemplo são fictícios, não observações reais.

## Estado do projeto

Versão 1.0.0 local de comparação histórica por linha de comando, sem interface web. Usa apenas a biblioteca padrão do Python. Os testes executam os exemplos e verificam as regras do projeto.

### Comparar horários com mais histórico

Com `python app.py exemplo.json --minimo-observacoes 3`, só entram na escolha
de `melhor_faixa` os horários com pelo menos três viagens registradas. A lista
`faixas` continua mostrando todos os horários com suas medianas e contagens.
Se nenhum horário atingir o mínimo, `melhor_faixa` vale `null`. O padrão é uma
observação.

### Selecionar um intervalo de horários

Use `python app.py exemplo.json --entre 17:00 20:00` para comparar somente
faixas entre os dois horários locais, incluindo os limites. Se o início for
posterior ao fim (por exemplo, `--entre 22:00 01:00`), o intervalo atravessa a
meia-noite. Limites iguais selecionam só aquele minuto. A recomendação usa
somente as faixas selecionadas e ainda respeita `--minimo-observacoes`.
Sem faixas na janela, o JSON retorna uma lista vazia e recomendação `null`;
o CSV conserva o cabeçalho. Todas as faixas continuam sendo validadas.

### Filtrar pelo tempo de viagem desejado

Use `python app.py exemplo.json --sem-links --ate-mediana 40` para listar
apenas faixas com mediana de até 40 minutos, incluindo o limite. A opção aceita
decimais com ponto e pode ser combinada com `--entre` e
`--minimo-observacoes`: o mínimo continua valendo para a recomendação.
O filtro vale também no CSV e usa observações históricas, não uma previsão
do tempo de viagem. A entrada continua sendo validada por inteiro.

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar as faixas horárias e o número de observações. O redirecionamento do terminal pode substituir um arquivo existente. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Para incluir mínimo, máximo, amplitude e suficiência da amostra na planilha, use `python app.py exemplo.json --csv-detalhado --sem-links --minimo-observacoes 3`. O CSV detalhado não exige alterar o JSON de entrada. O `--csv` continua exportando apenas as três colunas originais.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

Para evitar arquivos de entrada excessivos, a ferramenta aceita até 1440 faixas horárias e no máximo 1000 observações por faixa; os tempos continuam sendo comparados pela mediana.

Arquivos e entrada padrão JSON são limitados a 1 MB (1.000.000 bytes). O caminho deve apontar para um arquivo regular; pastas e pipes nomeados são recusados. Para uma entrada por fluxo, use explicitamente `-`. Conteúdos maiores são rejeitados antes do cálculo de medianas. Erros de abertura e campos JSON duplicados não reproduzem caminhos ou nomes de campos. Endereços com caracteres Unicode incompletos são recusados ao gerar links. Argumentos inválidos e erros de codificação também são diagnosticados sem repetir seus valores.


## Diagnóstico da amostra

Com `diagnostico: true`, cada faixa informa mínimo, máximo, amplitude e suficiência da amostra. A mediana e a escolha de faixa permanecem baseadas nas observações cadastradas.

## Distribuição reproduzível e desempenho

Use `python app.py --version` e siga o [guia de distribuição](docs/DISTRIBUICAO.md) para construir e verificar um ZIP independente de fontes com licença MIT e testes. A reversão usa o pacote anterior em outro diretório, mantendo a entrada intacta.

`python benchmark.py` mede a CLI completa com dados sintéticos. Medianas numa máquina Linux x86_64, Python 3.12.16, cinco execuções por cenário, incluindo inicialização e CSV detalhado: 10 × 10 observações: 28,14 ms; 100 × 100: 29,78 ms; 1.000 × 100: 57,11 ms; 1.440 × 100: 72,31 ms. O último JSON tem 472.332 bytes. Tempos dependem do equipamento e não são previsões de viagem.

## Licença

Consulte [LICENSE](LICENSE) para as condições de uso.

## Código e roteiro de estudo

Como uma observação muito alta muda a média e a mediana de uma faixa? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).

## Privacidade das rotas

Use `python app.py exemplo.json --sem-links` para comparar horários sem gerar um link do Google Maps. Com essa opção, `origem` e `destino` podem ser omitidos na entrada. O cálculo de medianas, o diagnóstico da amostra e o filtro de observações continuam iguais. A opção combina com `--csv`, cujo formato não muda. A ferramenta monta o link localmente, e abrir esse link no serviço de mapas é uma ação posterior do usuário. Mesmo sem endereços, horários e tempos podem revelar hábitos.

Consulte [tratamento de localização](docs/PRIVACIDADE_LOCALIZACAO.md) antes de usar endereços reais ou publicar relatórios.
