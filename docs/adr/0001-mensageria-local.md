# ADR 0001 — Mensageria local (0.2.0)

Status: implementado, execução integrada pendente de validação no ambiente do usuário.

A API e o worker executam como processos Python separados; RabbitMQ via Docker Compose. Um exchange direct roteia mensagens persistentes para fila principal, retry com TTL de 3 s e DLQ. Producer usa confirms e mandatory. O consumidor usa ACK após commit, retry confirmado antes do ACK e NACK sem requeue na falha terminal. A chave de processamento e resultado são persistidos em uma transação SQLite; redelivery não recalcula um resultado concluído. O contador de duplicatas serve como evidência. O worker reconecta após erro de infraestrutura.

SQLite é uma escolha temporária para testar mensageria sem adicionar outro serviço; PostgreSQL e migrações permanecem planejados para a próxima etapa. Não há outbox transacional nesta versão: uma falha entre persistir e publicar pode deixar uma tarefa sem mensagem, e uma confirmação perdida torna o resultado da publicação incerto. Não há garantia exactly-once, alta disponibilidade ou entrega garantida durante falhas do broker. DLQ e retry usam dead-lettering padrão em um broker único. A API é local e sem autenticação; falhas simuladas são apenas para laboratório. Não expor a rede externa. Não enviar dados reais. Não apagar volumes para corrigir configuração sem antes preservar dados.
