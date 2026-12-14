# CI/CD — Veltrix

O workflow `.github/workflows/ci-cd.yml` executa em PRs para main e em pushes para main, além de permitir execução manual. A integração contínua bloqueia a publicação em caso de erro de lint, testes, Gitleaks, build ou smoke test. Na main, a entrega publica a própria imagem testada, com tag `sha-<commit>` no GHCR, baixa a imagem e valida novamente seu ID e funcionamento. A versão semântica da API será atualizada na release.

Os testes de unidade usam SQLite temporário e mocks. O smoke test usa PostgreSQL, Alembic e RabbitMQ reais, valida o dashboard e os quatro cenários de mensageria. O runner não acessa a Credora local: a integração com ela foi validada separadamente; o contrato é coberto por testes automatizados.

Credenciais de infraestrutura são geradas por execução, armazenadas em arquivo temporário com acesso restrito e descartadas ao final. O token de publicação é o GITHUB_TOKEN do workflow, limitado ao job de entrega. Nenhum PAT é necessário. O script de smoke test destina-se exclusivamente ao runner efêmero e remove apenas o projeto Compose isolado dessa execução.

A etapa de entrega disponibiliza a imagem versionada; a implantação permanente não faz parte deste workflow. Antes de ativar Actions em repositório privado, confira a cota e o orçamento da conta. Não há runner próprio, nem infraestrutura cloud permanente.
