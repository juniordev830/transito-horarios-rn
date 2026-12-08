# Identificar o horário inválido na entrada local

Um horário ausente ou fora do formato HH:MM deve indicar a posição da
faixa na lista de entrada (a partir de 1, antes da ordenação por mediana).
Se duas faixas tiverem o mesmo horário, indicar também a posição da
primeira ocorrência. Não ecoar valores fornecidos, gerar saída parcial
ou alterar o arquivo de entrada.

Após corrigir a faixa apontada, o processamento local volta a gerar os
mesmos JSON e CSV, com as regras de horários, medianas e amostras atuais.
