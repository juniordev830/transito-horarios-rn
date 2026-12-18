# Horários de deslocamento na Grande Natal

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Google Maps](#google-maps) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Compare faixas horárias com base nos tempos que você observou no mesmo trajeto.

## Mapa da arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

[`app.py`](app.py) compara tempos informados pelo usuário. Não consulta tráfego ao vivo. `--sem-links` permite comparar horários sem informar endereços.

```mermaid
flowchart TD
  subgraph MAPA["Fluxo do projeto"]
    Entrada("Arquivo JSON ou stdin<br/>exemplo.json")
    CLI("Leitura e validação<br/>app.py")
    Faixas("Medianas, filtros e ordem<br/>run em app.py")
    Link("Link opcional da rota<br/>rota em app.py")
    JSON("Relatório no terminal<br/>JSON")
    CSV("Tabela para planilha<br/>relatorio_csv.py")
    Entrada -->|"alimenta"| CLI
    CLI -->|"envia observações"| Faixas
    Faixas -->|"consolida dados em"| JSON
    Faixas -->|"exporta medianas por"| CSV
    CLI -->|"monta se solicitado"| Link
    Link -->|"anexa ao"| JSON
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440
  classDef output fill:#e6f4ea,stroke:#82a993,color:#20362b
  class Entrada,CLI,Faixas,Link,JSON card
  class CSV output
  style MAPA fill:#e4e8fb,stroke:#9b8cba,color:#232642
```

## Rodar

Python 3.10 ou mais recente. Cada execução lê um JSON local e imprime outro JSON no terminal.

```bash
python app.py exemplo.json
python -m unittest -v
```

## Uso

Informe os minutos observados por faixa horária local, sempre em `HH:MM` (00:00 a 23:59). Cada horário deve aparecer uma única vez e ter pelo menos uma observação; o relatório exige ao menos uma faixa. Ele calcula medianas, número de observações e ordem do menor para o maior tempo. Abra o Google Maps para consultar sua rota antes de sair.

## Google Maps

Os links seguem a documentação de [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) e abrem o app ou site sem chave. Confira no Maps a rota oferecida, a cobertura de transporte e as condições do momento. Os valores numéricos no arquivo de exemplo são demonstrações.

## Estado do projeto

Versão inicial funcional por linha de comando, sem interface web. Usa apenas a biblioteca padrão do Python. Os testes executam os exemplos e verificam as regras do projeto.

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

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar as faixas horárias e o número de observações. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Para incluir mínimo, máximo, amplitude e suficiência da amostra na planilha, use `python app.py exemplo.json --csv-detalhado --sem-links --minimo-observacoes 3`. O CSV detalhado não exige alterar o JSON de entrada. O `--csv` continua exportando apenas as três colunas originais.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

Para evitar arquivos de entrada excessivos, a ferramenta aceita até 1440 faixas horárias e no máximo 1000 observações por faixa; os tempos continuam sendo comparados pela mediana.

Arquivos e entrada padrão JSON são limitados a 1 MB (1.000.000 bytes). Conteúdos maiores são rejeitados antes do cálculo de medianas.


## Novo recurso

Com `diagnostico: true`, cada faixa informa mínimo, máximo, amplitude e suficiência da amostra. A mediana e a escolha de faixa permanecem baseadas nas observações cadastradas.

## Código e roteiro de estudo

Como uma observação muito alta muda a média e a mediana de uma faixa? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).

## Privacidade das rotas

Use `python app.py exemplo.json --sem-links` para comparar horários sem gerar um link do Google Maps. Com essa opção, `origem` e `destino` podem ser omitidos na entrada. O cálculo de medianas, o diagnóstico da amostra e o filtro de observações continuam iguais. A opção combina com `--csv`, cujo formato não muda.

Consulte [tratamento de localização](docs/PRIVACIDADE_LOCALIZACAO.md) antes de usar endereços reais ou publicar relatórios.
