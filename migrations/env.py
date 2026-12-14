from alembic import context

from app.persistencia import metadados, motor

if context.is_offline_mode():
    context.configure(dialect_name='postgresql', target_metadata=metadados, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with motor().connect() as conexao:
        context.configure(connection=conexao, target_metadata=metadados)
        with context.begin_transaction():
            context.run_migrations()
