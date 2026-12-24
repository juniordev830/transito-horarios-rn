# Distribuição local 1.0.0

Produto: comparação offline de históricos de duração por faixa horária, com
JSON e CSV e geração opcional de URL. Não é uma tabela oficial de horários de
ônibus, previsão ou serviço de monitoramento. Não há consulta externa, banco,
instalação de dependências nem cadastro. O pacote contém código-fonte e exemplos
demonstrativos, não os tempos observados por clientes.

- Python 3.10 ou superior; CI verifica versões 3.10, 3.12 e 3.13 no Linux.
- O arquivo LICENSE declara MIT para o software e a documentação deste
  repositório. O pacote incorpora a licença integral. Não inclui Python nem
  componentes de bibliotecas externas, imagens de mapas ou bases de terceiros.
  O exemplo tem nomes geográficos e números ilustrativos; não é uma fonte
  oficial de dados de tráfego. O Google Maps é apenas o destino opcional de
  uma URL gerada localmente; seu uso depende dos termos externos.
- Para compartilhar relatórios, use `--sem-links`, omita endereços e evite
  publicar até mesmo horários recorrentes sem autorização.
- Não persistimos resultados; a entrada permanece intacta. O operador controla
  arquivos próprios e redirecionamentos do terminal, inclusive backups. Um
  redirecionamento `>` pode substituir um relatório existente.

## Construção e verificação

Na raiz do código:
```bash
python -m unittest discover -v
python gerar_pacote.py transito-horarios-rn-1.0.0.zip
```

O ZIP usa uma lista explícita de fontes, ordem e metadados fixos, sem compressão,
por isso duas construções com as mesmas fontes devem gerar bytes idênticos.
O destino deve ser novo. O teste test_pacote.py constrói duas cópias, compara
SHA-256, verifica integridade e executa a CLI a partir do ZIP extraído.

Extraia o ZIP em diretório separado, entre nele e rode
`python app.py --version`, `python app.py exemplo.json --sem-links` e
`python -m unittest discover -v`. Não é necessário clonar o GitHub. Conserve
o pacote anterior para reversão; basta extrair/usar a versão anterior sem
alterar sua entrada JSON, cujo esquema permanece compatível. Nenhuma tag
ou publicação externa é criada pelo empacotador.

Para medir o custo completo (inicialização do Python, leitura, validação,
cálculo e CSV), execute `python benchmark.py`. Ele gera somente entradas
sintéticas, respeita o limite de 1 MB e informa a mediana de cinco execuções.
Resultados variam com o ambiente; não são garantias do tempo de viagem.
