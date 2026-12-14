# Evidências / Evidence

Registros de validação técnica (13–14 de dezembro de 2026). Todos os dados financeiros são fictícios. Estes resultados antecedem a atualização de metadados da V1; a nova revisão deve passar novamente pelo pipeline antes da release.

| Evidência | Resultado observado |
|---|---|
| PostgreSQL | 17.12; migration `0001_processamento (head)` |
| Mensageria | 4/4 cenários aprovados com PostgreSQL e RabbitMQ reais |
| Credora local | 51 recebíveis; 7566376 centavos (R$ 75.663,76) |
| Pytest | 23 passed, 1 warning, 2.99s após correções Ruff |
| Ruff | All checks passed! |
| Container | `Status=running Health=healthy User=veltrix`; `/health` retornou UP |
| CI/CD | [Run 49300938856](https://github.com/gabrielppg123/veltrix/actions/runs/49300938856), commit `019de6d`, job main em 1m57s, success |
| GHCR | Etapas de publicação, download, verificação e smoke test da imagem entregues com sucesso no run acima |

## Dashboard local — integração

![Dashboard com dados fictícios da Credora](evidence/dashboard-integracao.webp)

A captura mostra a consulta à base persistida, incluindo 51 recebíveis de uma execução. O cenário de falha é compatível com o teste simulado de DLQ; a captura isolada não comprova sua causa.

## Dashboard em container — porta 8096

![Dashboard em container com cinco execuções](evidence/dashboard-container.webp)

Após nova importação pela interface no host, a imagem em container exibiu cinco execuções, quatro concluídas, nenhuma pendente e uma com falha. A leitura dos dados persistidos foi validada no container; a importação da Credora foi validada com a API no host.

## CI/CD

A execução acima foi disparada por push na main. O job de PR foi ignorado conforme a condição do workflow; sua validação continua pendente. O acesso ao run depende da visibilidade e das permissões do repositório. O CI cobre a mensageria real, e a Credora local é validada separadamente. A entrega gera uma imagem versionada; a execução no runner é temporária.
